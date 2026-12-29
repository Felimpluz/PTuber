import unittest
from src.physics import BodyMotion,Pose
from src.audio import Voice
from src.prosody import ExpressionState
from src.gestures import Gesture,overlay

class CaricatureTests(unittest.TestCase):
    def test_cadence_amplitude(self):
        a=BodyMotion(style=1,expressive_eyes=True,seed=17)
        b=BodyMotion(style=3,expressive_eyes=True,seed=17)
        y1=[];y2=[]
        for i in range(300):
            active=i%13<6
            v=Voice(.17,.8,220,.9,.4,True,.6) if active else Voice()
            s=ExpressionState(name="normal" if active else "silence",relative_db=4 if active else -60,pitch_rel=.6 if active else 0)
            p1=a.update(v,s,1/60);p2=b.update(v,s,1/60)
            y1.append(p1.y);y2.append(p2.y)
            self.assertEqual(p1.mouth_open,p2.mouth_open)
            self.assertTrue(.96<=p2.body_sy<=1.055)
        self.assertLess(min(y2),min(y1)-4)
    def test_rest_not_constant_jump(self):
        m=BodyMotion(style=3,expressive_eyes=True,seed=17)
        seq=[m.update(Voice(),ExpressionState(),1/30) for _ in range(300)]
        self.assertEqual(m.rhythm,0)
        self.assertLess(max(abs(p.y) for p in seq),13)
    def test_bonis_tilt_increases_without_changing_lips(self):
        g=Gesture("bonis","tilt",1,0,1,1,1)
        p=Pose(mouth_open=.6)
        self.assertGreater(overlay(p,g,.5,1.75).tilt,overlay(p,g,.5).tilt*1.5)
        self.assertEqual(overlay(p,g,.5,1.75).mouth_open,p.mouth_open)
if __name__=="__main__":unittest.main()
