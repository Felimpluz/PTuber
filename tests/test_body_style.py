import math,unittest
from src.physics import BodyMotion
from src.audio import Voice
from src.prosody import ExpressionState

class BodyStyleTests(unittest.TestCase):
    def test_more_visible_idle(self):
        old=BodyMotion();new=BodyMotion(style=2)
        frames_old=[];frames_new=[]
        for _ in range(300):
            frames_old.append(old.update(Voice(),ExpressionState(),1/30))
            frames_new.append(new.update(Voice(),ExpressionState(),1/30))
        amplitude=lambda frames,key: max(getattr(p,key) for p in frames)-min(getattr(p,key) for p in frames)
        for key in ("body_tilt","scarf_sy","y"):
            self.assertGreater(amplitude(frames_new,key),amplitude(frames_old,key)*1.3,key)
    def test_energetic_speaking_and_bounded_return(self):
        m=BodyMotion(style=2)
        frames=[]
        for i in range(240):
            e=.75 if i%20<10 else .06
            f=Voice(.16 if e>.3 else .017,e,180+35*math.sin(i*.07),.9,.4,True,.5)
            state=ExpressionState(name="normal",relative_db=3 if e>.3 else -12,pitch_rel=math.sin(i*.07)*.7)
            frames.append(m.update(f,state,1/30))
        self.assertGreater(max(p.scarf_sy for p in frames)-min(p.scarf_sy for p in frames),.16)
        self.assertTrue(all(.96<=p.body_sy<=1.055 and abs(p.body_tilt)<=12 for p in frames))
        for _ in range(180):p=m.update(Voice(),ExpressionState(),1/30)
        self.assertLess(p.mouth_open,.01)
        self.assertLess(m.gesture_energy,.01)
    def test_styles_and_mouth_unchanged(self):
        a=BodyMotion();b=BodyMotion(style=1)
        self.assertEqual(b.style_name,"Vivo")
        self.assertEqual(b.cycle_style(),"Expresivo")
        self.assertEqual(b.cycle_style(),"Caricatura")
        self.assertEqual(b.cycle_style(),"Suave")
        for i in range(120):
            f=Voice(.14,.55,220,.9,.35,True,.4)
            state=ExpressionState(name="normal",relative_db=6,pitch_rel=.4)
            pa=a.update(f,state,1/30);pb=b.update(f,state,1/30)
            self.assertEqual((pa.mouth_open,pa.mouth_wide,pa.gaze_x),(pb.mouth_open,pb.mouth_wide,pb.gaze_x))
    def test_sustained_lateral_look(self):
        m=BodyMotion(style=2)
        f=Voice(.16,.65,220,.9,.4,True,.5)
        for _ in range(60):p=m.update(f,ExpressionState(name="sustained",relative_db=4),1/30)
        self.assertGreater(abs(p.gaze_x),9)

if __name__=="__main__":unittest.main()
