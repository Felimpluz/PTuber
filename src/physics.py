"""Time-based damped procedural rig controller."""
import math, random
from dataclasses import dataclass, replace
from collections import deque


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
    body_tilt: float = 0
    scarf_tilt: float = 0
    hair_bob: float = 0
    hair_sway: float = 0
    hair_spread: float = 0
    hair_lift: float = 0
    mouth_width_scale: float = 1
    mouth_height_scale: float = 1
    scarf_sx: float = 1
    scarf_sy: float = 1
    eye_left_open: float = 1
    eye_right_open: float = 1
    gaze_y: float = 0
    blush: float = 0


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
    def __init__(self,enable_blink=True):
        self.enable_blink=enable_blink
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
            if self.enable_blink and state.name!="strong":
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

class Spring:
    """Bounded, damped second-order response, substepped for slow frames."""
    def __init__(self, value=0.0):
        self.value=value
        self.velocity=0.0
    def update(self, target, dt, frequency, damping=.78):
        remaining=min(max(dt,0),.12)
        w=2*math.pi*frequency
        while remaining>1e-8:
            step=min(remaining,1/120)
            self.velocity+=(w*w*(target-self.value)-2*damping*w*self.velocity)*step
            self.value+=self.velocity*step
            remaining-=step
        return self.value


class EyeActing:
    """Procedural visual attention, not inference of actual user emotion."""
    def __init__(self,seed=None):
        self.rng=random.Random(seed)
        self.t=0.
        self.next_glance=1.6;self.glance_end=0.;self.target_x=0.;self.target_y=0.
        self.x=0.;self.y=0.;self.lid=1.;self.brow_l=0.;self.brow_r=0.;self.pitch=0.
        self.next_blink=2.1;self.blink_start=-10.;self.blink_duration=.18
        self.double=False
    def update(self,p,features,state,dt):
        self.t+=dt;t=self.t
        held=state.name=="sustained"
        active=state.name in ("normal","strong")
        if t>=self.next_glance:
            self.target_x=self.rng.choice((-1,1))*self.rng.uniform(4.0,6.2)
            self.target_y=self.rng.choice((-3.,-1.,1.5,0.))
            self.glance_end=t+self.rng.uniform(.45,1.15)
            self.next_glance=t+self.rng.uniform(1.65,3.6)
        gx=self.target_x if t<self.glance_end else 0.
        gy=self.target_y if t<self.glance_end else 0.
        self.pitch=approach(self.pitch,state.pitch_rel if active else 0.,dt,6.5)
        pitch=self.pitch
        if active:
            gx=gx*.38+pitch*3.2
            gy=gy*.25-pitch*3
        if held:gx=gy=0.
        self.x=approach(self.x,gx,dt,14)
        self.y=approach(self.y,gy,dt,11)
        if not held:
            p.gaze_x=max(-10.5,min(10.5,p.gaze_x+self.x))
            p.gaze_y=max(-3.5,min(3.5,self.y))
        # Rising/falling pitch changes eyelid and brows; stronger speech
        # opens eyes while soft phrases soften the upper eyelids.
        if state.name=="normal":
            lid_target=max(.77,min(1.13,.96+.13*pitch+.12*features.energy))
        elif state.name=="strong":lid_target=1.06
        else:lid_target=1.
        self.lid=approach(self.lid,lid_target,dt,10)
        p.eye_open=max(.10,min(1.18,p.eye_open*self.lid))
        asym=(1.9*math.sin(t*.74)+4.2*pitch) if active else .85*math.sin(t*.75)
        self.brow_l=approach(self.brow_l,-asym-2*max(0,pitch),dt,8)
        self.brow_r=approach(self.brow_r,asym-2*max(0,pitch),dt,8)
        p.brow_left+=self.brow_l;p.brow_right+=self.brow_r
        if t>=self.next_blink:
            self.blink_start=t;self.blink_duration=self.rng.uniform(.15,.21)
            if self.double:
                self.double=False;self.next_blink=t+self.rng.uniform(2.6,4.5)
            elif self.rng.random()<.19:
                self.double=True;self.next_blink=t+.32
            else:self.next_blink=t+self.rng.uniform(2.4,4.6)
        phase=(t-self.blink_start)/self.blink_duration
        if 0<=phase<=1:
            closure=math.sin(math.pi*phase)**.68
            p.eye_left_open=min(p.eye_left_open,max(.03,1-1.08*closure))
            p.eye_right_open=min(p.eye_right_open,max(.03,1-1.08*closure))
        return p


class BodyMotion:
    """Stage 4. Preserve the approved expression rig; add lived-in motion."""
    STYLES=((0.0,"Suave"),(.9,"Vivo"),(1.35,"Expresivo"),(1.35,"Caricatura"))
    def __init__(self,style=0,expressive_eyes=False,seed=None):
        self.expression=ExpressionMotion(enable_blink=not expressive_eyes)
        self.eye_acting=EyeActing(seed) if expressive_eyes else None
        self.t=0.0
        self.energy=0.0
        self.accent=Spring()
        self.head_side=Spring()
        self.head_lift=Spring()
        self.torso=Spring()
        self.hair=Spring()
        self.hair_tips=Spring()
        self.hair_fan=Spring()
        self.hair_end=Spring()
        self.scarf=Spring()
        self.turn=Spring()
        self.style_index=max(0,min(len(self.STYLES)-1,int(style)))
        self.style_strength=self.STYLES[self.style_index][0]
        self.gesture_energy=0.0
        self.pulse=Spring()
        self.release=Spring()
        self.posture=Spring()
        self.bounce=Spring()
        self.body_twist=Spring()
        self.body_energy=0.
        self.filtered_pitch=0.
        self.pos_x=0.;self.pos_y=0.;self.rot=0.
        self.stabilize=expressive_eyes
        self.rhythm_env=0.;self.rhythm_floor=0.;self.rhythm_peaks=deque()
        self.rhythm=0.;self.rhythm_ready=True;self.rhythm_side=1
        self.rhythm_impulse=Spring();self.rhythm_lean=Spring();self.rhythm_jump=0.
        self.toon_strength=1.0 if self.style_index==3 else 0.
    @property
    def style_name(self):
        return self.STYLES[self.style_index][1]
    @property
    def gesture_scale(self):
        return 1.+.75*self.toon_strength
    def cycle_style(self):
        self.style_index=(self.style_index+1)%len(self.STYLES)
        return self.style_name
    def update(self, features, state, dt):
        dt=min(max(dt,0),.1)
        self.t+=dt
        self.filtered_pitch=approach(self.filtered_pitch,state.pitch_rel,dt,6)
        expression_state=replace(state,pitch_rel=self.filtered_pitch) if self.stabilize else state
        p=replace(self.expression.update(features,expression_state,dt))
        t=self.t
        raw_energy=max(0,min(1,features.energy))
        self.body_energy=approach(self.body_energy,raw_energy,dt,11 if raw_energy>self.body_energy else 7)
        e=self.body_energy if self.stabilize else raw_energy
        # The derivative creates a quick impulse on stressed syllables, rather
        # than a metronomic bounce. Continuous notes settle into held posture.
        onset=max(0,e-self.energy-(.028 if self.stabilize else 0))
        self.energy=approach(self.energy,e,dt,15 if e>self.energy else 6)
        a=self.accent.update(min(1,onset*2.7),dt,2.6 if self.stabilize else 3.1,.85 if self.stabilize else .68)
        activity=self.energy
        breath=math.sin(t*1.95+.16*math.sin(t*.48))
        sway=math.sin(t*1.22+.25*math.sin(t*.67))
        pitch=(self.filtered_pitch if self.stabilize else state.pitch_rel) if state.name in ("normal","strong") else 0
        # A held gaze stays directed; the torso still breathes underneath.
        held=state.name=="sustained"
        lateral=self.head_side.update(6.8*sway*(1-.45*activity)+4.5*pitch,dt,1.45)
        lift=self.head_lift.update(-4.5*breath-6.5*activity-11.5*a,dt,2.4,.73)
        lean=self.turn.update(3.7*sway*(1-.35*activity)+3.5*pitch,dt,1.5)
        chest=self.torso.update(.032*breath+.045*activity+.065*a,dt,2.2)
        p.x+=lateral*(.36 if held else 1)
        p.y+=lift*(.52 if held else 1)
        p.tilt+=lean*(.38 if held else 1)
        p.body_tilt=-.48*lean+1.4*math.sin(t*.84)
        p.body_sy=max(.93,min(1.12,1+chest))
        p.body_sx=max(.92,min(1.10,1-.55*chest+.019*breath))
        p.head_sx*=1+.010*activity+.021*a
        p.head_sy*=1-.013*activity-.022*a
        # Fast talking mode: count prominent acoustic-envelope rises, not
        # words, raw pitch jitter or maximum gain. At most one beat per 110 ms.
        # Silence/steady sustained vowels cannot accumulate cadence.
        if self.stabilize:
            relative=max(0,min(1,(state.relative_db+19)/27))
            amp=max(relative,.45*raw_energy) if raw_energy>.012 or state.name in ("normal","strong","sustained") else 0.
            self.rhythm_env=approach(self.rhythm_env,amp,dt,24 if amp>self.rhythm_env else 17)
            self.rhythm_floor=approach(self.rhythm_floor,amp,dt,5.2)
            rise=self.rhythm_env-self.rhythm_floor
            if rise<.065:self.rhythm_ready=True
            beat=(self.rhythm_ready and rise>.145 and amp>.22 and
                  (not self.rhythm_peaks or t-self.rhythm_peaks[-1]>.11)
                  and not held)
            if beat:
                self.rhythm_peaks.append(t);self.rhythm_ready=False
                self.rhythm_side*=-1;self.rhythm_jump=1.
            while self.rhythm_peaks and t-self.rhythm_peaks[0]>.93:self.rhythm_peaks.popleft()
            target=max(0,min(1,(len(self.rhythm_peaks)-1)/2.8)) if not held else 0.
            self.rhythm=approach(self.rhythm,target,dt,6 if target>self.rhythm else 3.4)
            self.rhythm_jump*=math.exp(-dt*8)
            accent_rhythm=self.rhythm_impulse.update(self.rhythm_jump,dt,3.1,.82)
            lean_rhythm=self.rhythm_lean.update(self.rhythm_side*self.rhythm,dt,1.8,.85)
        else:
            accent_rhythm=lean_rhythm=0.
        # Expressive pass: independent torso counterweight, faster syllable
        # accents, release squash and an irregular idle weight shift.
        self.style_strength=approach(self.style_strength,self.STYLES[self.style_index][0],dt,4.5)
        strength=self.style_strength
        self.toon_strength=approach(self.toon_strength,1. if self.style_index==3 else 0.,dt,5)
        toon=self.toon_strength
        voiced=state.name in ("normal","strong","sustained")
        loud=max(e,max(0,min(1,(state.relative_db+17)/25))) if voiced else e*.35
        delta=loud-self.gesture_energy
        self.gesture_energy=approach(self.gesture_energy,loud,dt,13 if delta>0 else 7)
        punch=self.pulse.update(min(1,max(0,delta-(.04 if self.stabilize else 0))*3.1)*(.23 if held else 1),dt,2.65 if self.stabilize else 3.3,.88 if self.stabilize else .63)
        settle=self.release.update(min(1,max(0,-delta)*2.5),dt,2.3 if self.stabilize else 2.65,.87 if self.stabilize else .68)
        weight_shift=math.sin(t*.78+.48*math.sin(t*.31))
        posture=self.posture.update(5.5*weight_shift+5.8*pitch,dt,1.25,.73)
        extra_bob=self.bounce.update(-3.5*breath-5.8*self.gesture_energy-9.5*punch+4.5*settle,dt,2.5,.65)
        lower_lean=self.body_twist.update(-5.6*weight_shift+3.7*pitch-4.0*punch*math.sin(t*2.0),dt,1.9,.69)
        p.x+=strength*posture*(.35 if held else 1)
        p.y+=strength*extra_bob*(.55 if held else 1)
        # Cadence adds cartoon energy only after multiple real syllable
        # peaks. The torso remains rigid; neck/scarf and head do the acting.
        p.y-=self.rhythm*accent_rhythm*(10+4*strength)
        p.x+=lean_rhythm*(3.9+strength)
        p.tilt+=strength*(1.8*weight_shift+1.8*pitch)*(.38 if held else 1)+2.6*lean_rhythm
        # The optional cartoon profile exaggerates deliberate acoustic beats,
        # not the quiet idle. Leave held notes, lip sync and torso geometry alone.
        if not held:
            animated=self.gesture_energy if voiced or self.gesture_energy>.08 else 0.
            p.y-=toon*(5.5*animated+20*self.rhythm*accent_rhythm+11*punch)
            p.x+=toon*(7.5*lean_rhythm+4.2*pitch*animated)
            p.tilt+=toon*(4.4*lean_rhythm+4.7*pitch*animated)
            p.head_sy*=1+.037*toon*punch
            p.head_sx*=1-.023*toon*punch
        p.body_tilt=max(-12,min(12,p.body_tilt+strength*lower_lean))
        # The torso is a stable garment: transfer the elastic secondary
        # acting to the scarf, whose top attachment is fixed to the neck.
        scarf_motion=strength*(.054*breath+.057*self.gesture_energy+.093*punch-.065*settle)+.035*breath+.055*a+.12*self.rhythm*accent_rhythm+.11*toon*self.rhythm*accent_rhythm
        p.scarf_sy=max(.81,min(1.25,1+scarf_motion))
        p.scarf_sx=max(.82,min(1.20,1-.65*scarf_motion+.045*settle))
        p.body_sy=max(.96,min(1.055,1+.47*chest+.012*strength*breath))
        p.body_sx=max(.96,min(1.045,1-.28*chest+.012*breath))
        if self.stabilize:
            # Filter the final positional signal independently from fast lip
            # sync and word gestures. Small pitch/energy fluctuations cannot
            # turn the entire avatar into a vibrating sprite.
            self.pos_x=approach(self.pos_x,p.x,dt,7.5)
            self.pos_y=approach(self.pos_y,p.y,dt,8.0)
            self.rot=approach(self.rot,p.tilt,dt,7.0)
            p.x=self.pos_x;p.y=self.pos_y;p.tilt=self.rot
        # Hair follows, never translates away from the face registration.
        delayed=self.hair.update(p.x,dt,1.15,.72)
        p.hair_lag=p.x+max(-4.0,min(4.0,delayed-p.x))
        p.hair_bob=max(-2.5,min(2.5,-self.head_lift.velocity*.045))
        # Long locks bend farther than their roots. Slow idle drift and
        # delayed speech impulses create independent tip motion.
        tip_drive=9.5*math.sin(t*1.25-.6)-.30*self.head_side.velocity-1.1*lean
        fan_drive=3.0*math.sin(t*1.95-.45)+7*activity+9*a
        end_drive=2.0*math.sin(t*1.95-.6)-.18*self.head_lift.velocity+6*a
        p.hair_sway=max(-20,min(20,self.hair_tips.update(tip_drive,dt,1.35,.62)))
        p.hair_spread=max(-6,min(13,self.hair_fan.update(fan_drive,dt,1.9,.72)))
        p.hair_lift=max(-8,min(10,self.hair_end.update(end_drive,dt,1.6,.67)))
        p.scarf_tilt=max(-11-2*toon,min(11+2*toon,self.scarf.update(-.92*p.body_tilt-.16*self.head_side.velocity-.16*strength*self.body_twist.velocity,dt,1.75,.66)))
        if self.eye_acting:p=self.eye_acting.update(p,features,state,dt)
        if toon and voiced and not held:
            p.eye_open=max(.12,min(1.21,p.eye_open+.10*toon*punch+.05*toon*self.rhythm))
            p.brow_left-=3.5*toon*punch;p.brow_right-=3.5*toon*punch
        return p
