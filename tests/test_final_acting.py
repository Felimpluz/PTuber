import unittest
from src.physics import BodyMotion,EyeActing,Pose
from src.audio import Voice
from src.prosody import ExpressionState
from src.gestures import Gesture,overlay
class FinalActingTests(unittest.TestCase):
    def test_idle_glances_and_full_blinks(self):
        m=BodyMotion(style=1,expressive_eyes=True,seed=17)
        seq=[m.update(Voice(),ExpressionState(),1/60) for _ in range(600)]
        self.assertGreater(max(p.gaze_x for p in seq)-min(p.gaze_x for p in seq),3)
        self.assertLess(min(p.eye_left_open for p in seq),.15)
        self.assertGreater(max(p.eye_left_open for p in seq),.95)
    def test_wink_one_eye_only(self):
        g=Gesture("bonis","wink",1,0,1,1,-1)
        p=overlay(Pose(),g,.5)
        self.assertLess(p.eye_left_open,.1)
        self.assertEqual(p.eye_right_open,1)
    def test_pitch_affects_brows_and_lids(self):
        f=Voice(.1,.4,190,.9,.4,True,.4)
        low=EyeActing(17);high=EyeActing(17)
        for _ in range(20):
            a=low.update(Pose(),f,ExpressionState(name="normal",pitch_rel=-.8),1/30)
            b=high.update(Pose(),f,ExpressionState(name="normal",pitch_rel=.8),1/30)
        self.assertGreater(b.eye_open,a.eye_open)
        self.assertNotEqual(a.brow_left,b.brow_left)
        self.assertLess(b.gaze_y,a.gaze_y)
    def test_torso_stable_scarf_stretches(self):
        m=BodyMotion(style=2,expressive_eyes=True,seed=4);frames=[]
        for i in range(240):
            v=Voice(.22,.8,200,.9,.4,True,.5) if i%18<9 else Voice()
            s=ExpressionState(name="normal" if v.energy else "silence",relative_db=6 if v.energy else -60)
            frames.append(m.update(v,s,1/30))
        self.assertTrue(all(.96<=p.body_sy<=1.055 for p in frames))
        self.assertGreater(max(p.scarf_sy for p in frames)-min(p.scarf_sy for p in frames),.13)
    def test_held_eyes_and_mouth(self):
        m=BodyMotion(style=1,expressive_eyes=True,seed=3)
        x=Voice(.18,.65,185,.9,.4,True,.6)
        seq=[m.update(x,ExpressionState(name="sustained"),1/30) for _ in range(120)]
        self.assertTrue(all(p.gaze_x>9 for p in seq[25:]))
        self.assertGreater(seq[-1].mouth_open,.5)
if __name__=="__main__":unittest.main()

class StabilityTests(unittest.TestCase):
    def test_stabilization_reduces_frame_jitter(self):
        old=BodyMotion(style=1,expressive_eyes=False)
        new=BodyMotion(style=1,expressive_eyes=True,seed=17)
        old_x=[];new_x=[]
        for i in range(180):
            e=.22 if i%2 else .66
            v=Voice(.12,e,180 if i%2 else 270,.9,.35,True,.6)
            s=ExpressionState(name="normal",relative_db=1,pitch_rel=-.85 if i%2 else .85)
            old_x.append(old.update(v,s,1/30).x)
            new_x.append(new.update(v,s,1/30).x)
        # Remove slow sway by comparing changes of frame velocity.
        def jitter(xs):
            return sum(abs(xs[i]-2*xs[i-1]+xs[i-2]) for i in range(12,len(xs)))
        self.assertLess(jitter(new_x),jitter(old_x)*.60)

class GainCalibrationTests(unittest.TestCase):
    def test_sensitive_mic_reduces_gain(self):
        from src.audio import Analyzer
        a=Analyzer(.012,20)
        self.assertTrue(a.calibrate_gain(.11))
        self.assertLess(a.gain,8)
        self.assertGreater(a.gain,4)
        self.assertFalse(a.calibrate_gain(.005))
    def test_quiet_mic_limit(self):
        from src.audio import Analyzer
        a=Analyzer(.012,4)
        self.assertTrue(a.calibrate_gain(.019))
        self.assertEqual(a.gain,20)
