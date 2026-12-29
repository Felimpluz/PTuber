import unittest
from src.physics import BodyMotion
from src.audio import Voice
from src.prosody import ExpressionState

class CadenceTests(unittest.TestCase):
    def drive(self,period):
        m=BodyMotion(style=1,expressive_eyes=True,seed=7);peak=0.;ys=[]
        for i in range(300):
            active=i%period<period//2
            f=Voice(.17,.78,215,.9,.5,True,.5) if active else Voice(.006,0)
            state=ExpressionState(name="normal" if active else "silence",relative_db=4 if active else -55)
            p=m.update(f,state,1/60)
            peak=max(peak,m.rhythm);ys.append(p.y)
        return m,peak,ys
    def test_rapid_beats_raise_cadence(self):
        fast,peak,_=self.drive(13)
        slow,slowpeak,_=self.drive(70)
        self.assertGreater(peak,.55)
        self.assertLess(slowpeak,.28)
        for _ in range(120):fast.update(Voice(),ExpressionState(),1/60)
        self.assertLess(fast.rhythm,.05)
    def test_constant_tone_does_not_accumulate(self):
        m=BodyMotion(style=1,expressive_eyes=True,seed=7)
        for _ in range(150):
            m.update(Voice(.17,.8,215,.9,.5,True,.5),ExpressionState(name="sustained",relative_db=4),1/60)
        self.assertEqual(m.rhythm,0)
    def test_noisy_silence_stays_calm(self):
        m=BodyMotion(style=1,expressive_eyes=True)
        for i in range(120):
            m.update(Voice(.002+(i%2)*.003,0),ExpressionState(name="silence",relative_db=-30),1/30)
        self.assertEqual(m.rhythm,0)

if __name__=="__main__":unittest.main()
