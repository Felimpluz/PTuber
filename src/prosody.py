"""Acoustic acting states. Relative features, not emotion or pose recognition."""
from dataclasses import dataclass
from collections import deque
import math
import numpy as np
from src.audio import Voice


@dataclass(frozen=True)
class ExpressionState:
    name: str = "silence"
    dbfs: float = -80.0
    relative_db: float = -80.0
    age: float = 0.0
    pitch_rel: float = 0.0
    low_fraction: float = 0.0
    calibrated: bool = False

    @property
    def label(self):
        return {"silence":"SILENCIO", "normal":"VOZ NORMAL",
                "whisper":"SUSURRO PROBABLE", "strong":"VOZ FUERTE",
                "sustained":"NOTA SOSTENIDA"}[self.name]


class Prosody:
    """Hysteretic, time-aware classifier with user-specific normal voice reference."""
    def __init__(self, normal_rms=.065):
        self.normal_rms = normal_rms
        self.normal_pitch = 180.0
        self.calibrated = False
        self.whisper_ref = None
        self.t = 0.0
        self.current = "silence"
        self.age = 0.0
        self.candidate = "silence"
        self.candidate_age = 0.0
        self.history = deque()
        self.voiced_since = None

    @staticmethod
    def db_ratio(a, b):
        return max(-80.0, min(35.0, 20*math.log10(max(a,1e-4)/max(b,1e-4))))

    def calibrate(self, readings, gate):
        # Ignore silence and unvoiced bursts; no audio retained.
        active=[v for v in readings if v.rms>gate*1.15 and v.voiced]
        if len(active)<10:
            return False
        self.normal_rms=float(np.clip(np.median([v.rms for v in active]), gate*1.4, .65))
        self.normal_pitch=float(np.clip(np.median([v.pitch for v in active]),65,450))
        self.calibrated=True
        self.history.clear()
        self.voiced_since=None
        return True

    def calibrate_whisper(self, readings, noise_floor):
        # Feature-only calibration, no saved audio. Let the user whisper for a
        # few seconds; reject silence rather than treating background as speech.
        floor=max(.0015,noise_floor*1.12)
        valid=[v for v in readings if v.rms>floor and
               (not v.voiced or v.confidence<.52) and
               v.brightness>.045 and v.low_fraction<.9]
        if len(valid)<10:
            return False
        self.whisper_ref=float(np.median([v.rms for v in valid]))
        return True

    def update(self, f: Voice, dt, gate, noise_floor=None):
        dt=min(max(dt,0.0),.12)
        self.t+=dt
        rel=self.db_ratio(f.rms,self.normal_rms)
        noise_floor=gate/3 if noise_floor is None else noise_floor
        weak_floor=max(.0018,noise_floor*1.28)
        if self.whisper_ref is not None:
            weak_floor=max(.0015,noise_floor*1.12,self.whisper_ref*.40)
        active=f.rms>gate*1.05
        weak_active=f.rms>weak_floor
        pitched=(active or weak_active) and f.voiced and f.confidence>=.48 and f.pitch>0
        pitch_rel=0.0
        if pitched:
            pitch_rel=float(np.clip(math.log2(f.pitch/self.normal_pitch),-1,1))
            if self.voiced_since is None:self.voiced_since=self.t
            self.history.append((self.t,math.log2(f.pitch),rel))
        else:
            self.history.clear()
            self.voiced_since=None
        while self.history and self.t-self.history[0][0]>.85:
            self.history.popleft()
        sustained=False
        if self.voiced_since is not None and len(self.history)>=10:
            duration=self.history[-1][0]-self.history[0][0]
            pitches=[p for _,p,_ in self.history]
            volumes=[v for _,_,v in self.history]
            # Approx. 1 semitone total variation; level cannot swing wildly.
            sustained=(duration>=.65 and max(pitches)-min(pitches)<.09 and
                       max(volumes)-min(volumes)<5.5)
        is_strong=rel>=(5.0 if self.current=="strong" else 8.0)
        # A whisper is probable only when actively audible, unpitched for a
        # while, relatively soft and breathy. Environmental noise can imitate
        # these signals; require calibration and a consistent interval.
        # An actual whisper can fall BELOW the normal gate or be leveled
        # by a microphone's AGC. We compare speech-like broadband features
        # against the calibrated noise floor, not just the normal voice RMS.
        rel_cap=4.0 if self.current=="whisper" or self.whisper_ref is not None else 2.0
        whisper=(not pitched and weak_active and rel<=rel_cap
                 and f.brightness>=.075 and f.low_fraction<.85)
        if whisper:
            target="whisper"
        elif not active:
            target="silence"
        elif sustained:
            target="sustained"
        elif is_strong:
            target="strong"
        else:
            target="normal"
        if target!=self.candidate:
            self.candidate=target
            self.candidate_age=dt
        else:self.candidate_age+=dt
        threshold={"silence":.14,"normal":.14,"whisper":.28,"strong":.15,"sustained":.08}[target]
        if target!=self.current and self.candidate_age>=threshold:
            self.current=target
            self.age=0
        else:self.age+=dt
        return ExpressionState(self.current,f.dbfs,rel,self.age,pitch_rel,f.low_fraction,self.calibrated)


def expression_demo(t, rate=24000):
    """Deterministic, silent synthetic signal routed through the real analyzer."""
    phase=t%11.5
    x=np.arange(int(rate*.085),dtype=np.float32)/rate
    if phase<.8 or phase>=10.5:
        return np.zeros_like(x), rate
    if phase<3.0:
        freq=165+35*math.sin(t*5.0)
        volume=.095*(.9+.12*math.sin(t*7))
        return volume*(np.sin(2*np.pi*freq*x)+.13*np.sin(2*np.pi*freq*3*x)),rate
    if phase<5.2:
        # Breath-like low-level noise: not a real recorded whisper.
        rng=np.random.default_rng(int(t*30)+114)
        noise=rng.normal(0,.036,len(x)).astype(np.float32)
        return noise,rate
    if phase<7.5:
        freq=200+45*math.sin(t*9)
        volume=.31*(.92+.10*math.sin(t*3))
        return volume*(np.sin(2*np.pi*freq*x)+.20*np.sin(2*np.pi*freq*2*x)),rate
    return .105*(np.sin(2*np.pi*196*x)+.15*np.sin(2*np.pi*392*x)),rate
