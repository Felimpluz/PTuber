"""Time-based damped procedural rig controller."""
import math
from dataclasses import dataclass, replace


def approach(value, target, dt, speed):
    return value + (target-value)*(1-math.exp(-speed*max(0, dt)))


@dataclass
class Pose:
    x: float = 0
    y: float = 0
    head_sx: float = 1
    head_sy: float = 1
    body_sx: float = 1
    body_sy: float = 1
    mouth_open: float = 0
    mouth_wide: float = 0.5
    brows: float = 0
    eye_open: float = 1
    hair_lag: float = 0
    voice: float = 0
    gaze_x: float = 0
    tilt: float = 0
    smile: float = 0
    sparkle: float = 0
    brow_left: float = 0
    brow_right: float = 0


class Motion:
    def __init__(self):
        self.pose = Pose()
        self.t = 0
        self.next_blink = 3.0
        self.blink_end = -1.0
        self.blink_count = 0
        self.pitch_center = 180

    def update(self, features, dt):
        dt = min(max(dt, 0), 0.1)
        self.t += dt
        p = self.pose
        p.voice = approach(p.voice, features.energy, dt, 22 if features.energy > p.voice else 8)
        if features.voiced:
            self.pitch_center = approach(self.pitch_center, features.pitch, dt, 0.22)
            pitch_shift = max(-1, min(1, (features.pitch-self.pitch_center)/100))
        else:
            pitch_shift = 0.0
        p.mouth_open = approach(p.mouth_open, p.voice, dt, 25 if p.voice > p.mouth_open else 13)
        p.mouth_wide = approach(p.mouth_wide, 0.34 + (0.58*features.brightness), dt, 10)
        p.brows = approach(p.brows, -4*p.voice - 4*pitch_shift, dt, 10)
        breath = math.sin(self.t*2.1)
        p.x = approach(p.x, math.sin(self.t*1.35)*2.4 + pitch_shift*2.0, dt, 7)
        p.y = approach(p.y, -1.8*breath - p.voice*7, dt, 9)
        p.head_sx = 1 + 0.022*p.voice - 0.004*breath
        p.head_sy = 1 - 0.025*p.voice + 0.006*breath
        p.body_sx = 1 + 0.025*breath + 0.012*p.voice
        p.body_sy = 1 - 0.018*breath + 0.065*p.voice
        p.hair_lag = approach(p.hair_lag, p.x, dt, 4)
        if self.t >= self.next_blink:
            self.blink_end = self.t + 0.17
            self.blink_count += 1
            self.next_blink = self.t + (3.0, 4.3, 2.5, 3.7)[self.blink_count % 4]
        if self.t < self.blink_end:
            phase = (self.blink_end-self.t)/0.17
            p.eye_open = max(0.08, abs(2*phase-1))
        else:
            p.eye_open = 1
        return p


def mouth_only_pose(pose):
    """Isolated lip test: preserve mouth parameters, freeze every other part."""
    return Pose(mouth_open=pose.mouth_open, mouth_wide=pose.mouth_wide)


class ExpressionMotion:
    """Stage 2: acoustic acting of eyes/head only; the mouth uses V1 unchanged."""
    def __init__(self):
        self.base=Motion()
        self.pose=Pose()
        self.previous="silence"
        self.held=None
        self.gaze_direction=-1

    def update(self, features, state, dt):
        dt=min(max(dt,0),.1)
        # For stage 2 only, the verified mouth gets a subtle opening on
        # a detected weak whisper below the ordinary speaking threshold.
        if state.name=="whisper" and features.rms>0:
            energy=min(.22,max(features.energy, .04+features.rms*2))
            motion_features=replace(features,energy=energy)
        else:
            motion_features=features
        base=self.base.update(motion_features,dt)
        p=self.pose
        p.mouth_open=base.mouth_open
        p.mouth_wide=base.mouth_wide
        p.voice=base.voice
        t=self.base.t
        # Do not move the independent torso in this validation stage; it follows
        # the neck anchor geometrically so cannot separate when the head moves.
        p.body_sx=p.body_sy=1
        targets={
            "silence":(0,0,1,0,1,1),
            "normal":(state.pitch_rel*8,-1.5*base.voice,1,-2*base.voice,1,1),
            "whisper":(-4,4,.38,2.8,1.01,1.005),
            "strong":(2,-8,1.13,-7,1.018,1.022),
            "sustained":(0,-2,1,-1,1,1)
        }
        if state.name=="sustained":
            if self.previous!="sustained":
                self.held=(p.x,p.y,max(.86,p.eye_open),p.brows,p.head_sx,p.head_sy)
                self.gaze_direction*=-1
            tx,ty,eyes,brows,sx,sy=self.held
            gaze_target=10.5*self.gaze_direction
        else:
            gaze_target=0.0
            self.held=None
            tx,ty,eyes,brows,sx,sy=targets[state.name]
            if state.name=="normal":
                # A tiny pitch-led change, no metronomic sway or body jitter.
                ty-=min(2.5,max(-1.5,state.pitch_rel*4))
            if state.name!="strong":
                eyes*=base.eye_open
        p.x=approach(p.x,tx,dt,8)
        p.y=approach(p.y,ty,dt,10)
        p.eye_open=approach(p.eye_open,eyes,dt,18)
        p.brows=approach(p.brows,brows,dt,10)
        p.head_sx=approach(p.head_sx,sx,dt,9)
        p.head_sy=approach(p.head_sy,sy,dt,9)
        p.hair_lag=approach(p.hair_lag,p.x,dt,5)
        p.gaze_x=approach(p.gaze_x,gaze_target,dt,13)
        self.previous=state.name
        return p
