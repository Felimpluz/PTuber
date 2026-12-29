import math,unittest
from src.physics import BodyMotion,ExpressionMotion,Spring
from src.audio import Voice
from src.prosody import ExpressionState

class BodyTests(unittest.TestCase):
    def test_silent_motion_not_static(self):
        m=BodyMotion()
        frames=[m.update(Voice(),ExpressionState(),1/30) for _ in range(300)]
        self.assertGreater(max(p.x for p in frames)-min(p.x for p in frames),9)
        self.assertGreater(max(p.y for p in frames)-min(p.y for p in frames),5)
        self.assertGreater(max(p.body_sy for p in frames)-min(p.body_sy for p in frames),.021)
        self.assertTrue(all(p.mouth_open==0 for p in frames))
    def test_accent_and_settle(self):
        m=BodyMotion()
        state=ExpressionState(name="normal")
        voice=Voice(.3,.9,200,.9,.4,True,.5)
        for _ in range(20):m.update(Voice(),ExpressionState(),1/30)
        active=[m.update(voice,state,1/60) for _ in range(90)]
        self.assertLess(min(p.y for p in active),-7)
        self.assertGreater(max(p.mouth_open for p in active),.7)
        for _ in range(180):p=m.update(Voice(),ExpressionState(),1/60)
        self.assertLess(p.mouth_open,.01)
        self.assertLess(abs(p.y),6)
    def test_mouth_exactly_matches_expression(self):
        m=BodyMotion(); baseline=ExpressionMotion()
        for i in range(180):
            f=Voice(.1,.45,220,.8,.4,True,.5) if i%23<12 else Voice()
            state=ExpressionState(name="normal" if f.energy else "silence",pitch_rel=.4)
            p=m.update(f,state,1/30); q=baseline.update(f,state,1/30)
            self.assertEqual((p.mouth_open,p.mouth_wide,p.eye_open,p.gaze_x),(q.mouth_open,q.mouth_wide,q.eye_open,q.gaze_x))
    def test_held_look_preserved_and_body_keeps_moving(self):
        m=BodyMotion(); f=Voice(.15,.6,200,.9,.4,True,.5)
        frames=[m.update(f,ExpressionState(name="sustained"),1/30) for _ in range(150)]
        self.assertTrue(all(p.gaze_x>9 for p in frames[15:]))
        self.assertGreater(max(p.body_sy for p in frames)-min(p.body_sy for p in frames),.02)
    def test_bounds_irregular_frames(self):
        m=BodyMotion()
        for i in range(800):
            f=Voice(.5,1,400,.99,.8,True,.6) if i%7<3 else Voice()
            p=m.update(f,ExpressionState(name="strong" if f.energy else "silence",pitch_rel=.8),[.016,.033,.10,.004][i%4])
            self.assertTrue(all(math.isfinite(x) for x in vars(p).values()))
            self.assertLessEqual(abs(p.hair_lag-p.x),4.001)
            self.assertLessEqual(abs(p.scarf_tilt),11)
            self.assertTrue(.96<=p.body_sy<=1.055)
    def test_spring_settles(self):
        s=Spring()
        for _ in range(120):p=s.update(1,.016,2.2)
        self.assertAlmostEqual(p,1,places=3)

if __name__=="__main__":unittest.main()
