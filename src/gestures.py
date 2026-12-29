"""Weighted language cues and short additive procedural performances."""
from dataclasses import dataclass, replace
from pathlib import Path
import json, math, random
from src.words import WordEvent

DURATION={"none":0.0,"smile":.95,"nod":.8,"raise_brow":.8,
          "look_side":1.1,"tilt":.95,"squint":.9,"sweet_smile":1.15,
          "happy_eyes":1.0,"sparkle":1.35,"surprised":.95,"shy_bow":1.22,"joy_bounce":1.0,"farewell":1.15,"wink":1.05}
LABELS={"none":"sin gesto especial","smile":"sonrisa","nod":"asentir",
        "raise_brow":"ceja levantada","look_side":"mirada lateral","tilt":"inclinación",
        "squint":"ojos entrecerrados","sweet_smile":"sonrisa tierna",
        "happy_eyes":"ojos felices","sparkle":"destello especial","surprised":"sorpresa",
        "shy_bow":"mirada tímida","joy_bounce":"rebote alegre","farewell":"despedida","wink":"guiño"}

@dataclass(frozen=True)
class Gesture:
    phrase:str
    name:str
    confidence:float
    start:float
    duration:float
    intensity:float
    side:int

class GesturePolicy:
    def __init__(self,config_path,seed=None):
        self.config=json.loads(Path(config_path).read_text(encoding="utf8"))
        self.phrases={p["phrase"]:p["choices"] for p in self.config["phrases"]}
        self.random=random.Random(seed)
        self.global_cooldown=float(self.config["global_cooldown"])
        self.phrase_cooldown=float(self.config["phrase_cooldown"])
        self.confidence=float(self.config["confidence_minimum"])
        self.last_t=-999;self.last_phrases={};self.last_nonempty=None
        self.active=None;self.recent=None
        for phrase,choices in self.phrases.items():
            if not choices or any(x["gesture"] not in DURATION or x["weight"]<=0 for x in choices):
                raise ValueError(f"Invalid gesture config: {phrase}")
    def react(self,event:WordEvent,t,energy):
        if event.confidence<self.confidence or event.phrase not in self.phrases:return None
        if t-self.last_t<self.global_cooldown or t-self.last_phrases.get(event.phrase,-999)<self.phrase_cooldown:return None
        if self.active and t<self.active.start+self.active.duration:return None
        choices=self.phrases[event.phrase]
        pool=[c for c in choices if c["gesture"]!=self.last_nonempty] or choices
        choice=self.random.choices(pool,weights=[c["weight"] for c in pool],k=1)[0]["gesture"]
        if choice!="none":self.last_nonempty=choice
        self.last_phrases[event.phrase]=self.last_t=t
        g=Gesture(event.phrase,choice,event.confidence,t,DURATION[choice],
                  max(.6,min(1.15,.72+.45*energy)),self.random.choice((-1,1)))
        self.recent=g;self.active=g if g.duration>0 else None
        return g
    def current(self,t):
        if self.active and t>=self.active.start+self.active.duration:self.active=None
        return self.active

def overlay(base,g,t,style_factor=1.):
    p=replace(base)
    if not g:return p
    progress=max(0,min(1,(t-g.start)/g.duration))
    e=math.sin(math.pi*progress)*g.intensity*max(1,min(1.75,style_factor))
    name=g.name;side=g.side
    if g.phrase in ('bonis','qué lindo','me encanta','perdón') or name in ('sweet_smile','shy_bow','wink'):
        p.blush=max(p.blush,min(.95,e*.9))
    if name=="smile":
        p.smile=max(p.smile,e);p.eye_open=min(p.eye_open,1-.22*e)
    elif name=="nod":
        p.y+=7*e*math.sin(math.tau*progress)
    elif name=="raise_brow":
        if side<0:p.brow_left-=8*e
        else:p.brow_right-=8*e
    elif name=="look_side":
        p.gaze_x=max(-11,min(11,11*e*side));p.x+=3*e*side
    elif name=="tilt":
        p.tilt+=7*e*side;p.x+=3*e*side
    elif name=="squint":
        p.eye_open=min(p.eye_open,max(.14,1-.68*e))
    elif name=="sweet_smile":
        p.smile=max(p.smile,e);p.eye_open=min(p.eye_open,max(.18,1-.55*e));p.tilt+=3*e*side
    elif name=="happy_eyes":
        p.eye_open=min(p.eye_open,max(.08,1-.95*e));p.smile=max(p.smile,.8*e)
    elif name=="sparkle":
        p.sparkle=min(1,e);p.eye_open=min(p.eye_open,max(.09,1-.88*e));p.smile=max(p.smile,e)
        p.y-=9*e;p.tilt+=5*side*e
    elif name=="surprised":
        p.eye_open=max(p.eye_open,min(1.18,1+.16*e))
        p.brows-=5*e;p.y-=6*e;p.x-=3*e*side
        p.head_sx*=1-.025*e;p.head_sy*=1+.028*e
    elif name=="shy_bow":
        p.y+=6*e;p.tilt+=5*e*side;p.gaze_x=side*7*e
        p.eye_open=min(p.eye_open,max(.18,1-.45*e));p.brows+=2*e
    elif name=="joy_bounce":
        p.y-=8*e*(.6+.4*math.sin(math.tau*progress))
        p.scarf_sy*=1+.10*e;p.scarf_sx*=1-.07*e
        p.smile=max(p.smile,.85*e)
    elif name=="wink":
        f=max(.035,1-1.15*e)
        if side<0:
            p.eye_left_open=min(p.eye_left_open,f);p.brow_left-=3*e
        else:
            p.eye_right_open=min(p.eye_right_open,f);p.brow_right-=3*e
        p.smile=max(p.smile,.85*e);p.tilt+=4*side*e
    elif name=="farewell":
        p.tilt+=6*e*math.sin(math.tau*progress)
        p.eye_open=min(p.eye_open,max(.25,1-.4*e));p.smile=max(p.smile,.7*e)
    # Secondary layers should never detach when a word offsets the head.
    p.hair_lag=p.x+max(-4,min(4,p.hair_lag-p.x))
    p.hair_sway=max(-20,min(20,p.hair_sway-(p.tilt-base.tilt)*.85))
    limit=13+5*max(0,min(1,(style_factor-1)/.75))
    p.tilt=max(-limit,min(limit,p.tilt))
    p.gaze_x=max(-11,min(11,p.gaze_x))
    p.body_sy=max(.96,min(1.055,p.body_sy))
    p.scarf_sy=max(.81,min(1.27,p.scarf_sy))
    return p
