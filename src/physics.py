"""Time-based damped procedural rig controller."""
import math
from dataclasses import dataclass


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
