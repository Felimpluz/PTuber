"""Lightweight acoustic visemes. Real-time mouth shapes, not phonetic transcription."""
from dataclasses import replace
import math
import numpy as np
from src.physics import approach

# Approximate Spanish vowel formant centers in Hz; calibration can personalize.
DEFAULT_CENTERS={"A":(750,1450),"E":(500,2050),"I":(300,2400),"O":(500,950),"U":(300,700)}
# Mouth width and height multipliers relative to the validated cat mouth.
SHAPES={"A":(1.02,1.10),"E":(1.26,.66),"I":(1.34,.38),
        "O":(.68,.91),"U":(.48,.58),"M/P/B":(.97,.055),"F":(1.02,.27),
        "neutral":(1.,1.),"silence":(1.,1.)}

def formants(samples,rate):
    """First two resonances estimated by a 12th-order LPC envelope."""
    if rate<8000:return None
    y=np.asarray(samples,dtype=np.float64).reshape(-1)
    if len(y)<rate*.025:return None
    y=np.nan_to_num(y[-int(rate*.050):],nan=0,posinf=0,neginf=0)
    y-=y.mean()
    if float(np.mean(y*y))<1e-7:return None
    target=10000 if rate>=10000 else rate
    step=rate/target
    if step>1:
        # Short anti-alias filter before decimation.
        width=max(1,int(step))
        y=np.convolve(y,np.ones(width)/width,mode="same")
        y=np.interp(np.arange(0,len(y)-1,step),np.arange(len(y)),y)
    y=np.r_[y[0],y[1:]-.94*y[:-1]]*np.hamming(len(y))
    order=12 if target>=10000 else 10
    cor=np.correlate(y,y,"full")[len(y)-1:len(y)+order]
    if cor[0]<1e-8:return None
    cor[0]*=1.001
    coeff=np.zeros(order+1);coeff[0]=1
    err=cor[0]
    for k in range(1,order+1):
        if err<1e-10:return None
        reflection=-float(np.dot(coeff[:k],cor[k:0:-1]))/err
        reflection=max(-.99,min(.99,reflection))
        coeff[1:k]+=reflection*coeff[k-1:0:-1].copy()
        coeff[k]=reflection
        err*=1-reflection*reflection
    poles=np.roots(coeff)
    fr=[]
    for pole in poles:
        if pole.imag<=0:continue
        hz=math.atan2(pole.imag,pole.real)*target/(2*math.pi)
        bw=-target/math.pi*math.log(max(1e-8,abs(pole)))
        if 160<hz<3450 and 0<bw<550:fr.append(hz)
    fr.sort()
    if len(fr)<2:return None
    first,second=fr[:2]
    if not 180<=first<=1150 or not first+180<=second<=3400:return None
    return float(first),float(second)

def vowel_label(pair,centers=DEFAULT_CENTERS):
    if pair is None:return "neutral"
    f1,f2=pair
    def distance(center):
        return ((math.log(f1/center[0])/.34)**2+(math.log(f2/center[1])/.31)**2)
    label=min(centers,key=lambda v:distance(centers[v]))
    return label if distance(centers[label])<8 else "neutral"

class VisemeMotion:
    def __init__(self):
        self.centers=dict(DEFAULT_CENTERS)
        self.label="silence";self.candidate="silence";self.age=0.
        self.width=1.;self.height=1.;self.f1f2=None
        self.previous_energy=0.;self.nasal_age=0.
    def calibrate(self,label,observations):
        valid=[pair for pair in observations if pair is not None]
        if label not in DEFAULT_CENTERS or len(valid)<8:return False
        self.centers[label]=tuple(map(float,np.median(valid,axis=0)))
        return True
    def update(self,pose,features,samples,rate,dt,gate=.012):
        dt=min(max(dt,0),.1)
        active=features.rms>gate*1.05
        self.f1f2=formants(samples,rate) if active and features.voiced else None
        label="silence"
        if active:
            if features.voiced:
                # A low, predominantly nasal hum may be closed-lip /m/.
                nasal=features.low_fraction>.95 and features.brightness<.055 and (
                    self.f1f2 is None)
                self.nasal_age=self.nasal_age+dt if nasal else 0.
                label="M/P/B" if self.nasal_age>=.075 else vowel_label(self.f1f2,self.centers)
            else:
                self.nasal_age=0.
                # Weak broadband friction approximates F; it can be confused
                # with other fricatives. Sharp quiet closures approximate P/B.
                if features.brightness>.22 and features.low_fraction<.52:
                    label="F"
                else:
                    label="neutral"
        else:
            self.nasal_age=0.
            if self.previous_energy>.14 and pose.mouth_open>.12:
                label="M/P/B"
        self.previous_energy=features.energy
        if label!=self.candidate:
            self.candidate=label;self.age=0.
        else:self.age+=dt
        # About 33–65 ms of stability, enough to avoid visual chatter.
        if self.age>=.028 or label=="silence":self.label=label
        w,h=SHAPES[self.label]
        self.width=approach(self.width,w,dt,25)
        self.height=approach(self.height,h,dt,27)
        # Never change approved head or body pose. Geometry stays in face bounds.
        return replace(pose, mouth_width_scale=self.width,mouth_height_scale=self.height,
                       mouth_teeth=1.0 if self.label=="F" else 0.0)


def demo_vowel(label,rate=24000,duration=.085,pitch=155):
    """Original synthetic resonant voice for visual QA, no recorded speech."""
    t=np.arange(int(rate*duration))/rate
    if label=="silence":return np.zeros(len(t)),rate
    if label=="F":return np.random.default_rng(9).normal(0,.045,len(t)),rate
    if label=="M/P/B":return .12*np.sin(2*np.pi*pitch*t),rate
    f1,f2=DEFAULT_CENTERS[label]
    # Impulse-train harmonic model with four broad vocal resonances.
    y=np.zeros_like(t)
    for freq in np.arange(pitch,5000,pitch):
        gain=1.
        for center,bw in ((f1,95),(f2,135),(2800,180),(3750,250)):
            gain*=center**2/(abs(center**2-freq**2+1j*freq*bw))
        y+=gain/freq*np.sin(2*np.pi*freq*t)
    y*=.16/max(1e-8,float(np.max(np.abs(y))))
    return y,rate

def demo_viseme(t):
    labels=("silence","A","E","I","O","U","M/P/B","F","silence")
    return demo_vowel(labels[int(t/1.4)%len(labels)])
