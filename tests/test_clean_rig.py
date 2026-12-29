import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import pygame,unittest
from src.avatar import Avatar
from src.renderer import Renderer
from src.config import SUKI,SUKI_CLEAN
from src.physics import BodyMotion,Pose
from src.audio import Voice
from src.prosody import ExpressionState
from src.visemes import VisemeMotion,demo_vowel
from src.audio import Analyzer
from src.gestures import Gesture,overlay

class CleanRigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init();pygame.font.init();cls.screen=pygame.display.set_mode((960,540))
    @classmethod
    def tearDownClass(cls):pygame.display.quit();pygame.font.quit()
    def test_both_rigs_and_registration(self):
        a=Avatar(SUKI);b=Avatar(SUKI_CLEAN)
        self.assertEqual(set(a.parts),set(b.parts));self.assertEqual(len(b.parts),10)
        x,y=b.rig["mouth_center"];l,t,r,bot=b.rig["mouth_safe"]
        self.assertTrue(l<x<r and t<y<bot)
        for name in ("face","front_layer","back_layer","eye_left","eye_right"):
            part=b.parts[name];self.assertGreater(part.image.get_width(),10)
            self.assertTrue(all(v>=0 for v in part.origin))
    def test_dynamic_pose_render(self):
        r=Renderer(Avatar(SUKI_CLEAN));body=BodyMotion(style=1,expressive_eyes=True,seed=17)
        a=Analyzer();v=VisemeMotion()
        for label in "AEIOU":
            x,rate=demo_vowel(label);f=a.analyze(x,rate)
            for _ in range(10):
                p=v.update(body.update(f,ExpressionState(name="normal",pitch_rel=.5),1/30),f,x,rate,1/30)
            p=overlay(p,Gesture("bonis","tilt",1,0,1,1,1),.5)
            r.draw(self.screen,p,f,background=1,show_hud=False)
        r.draw(self.screen,overlay(Pose(),Gesture("bonis","wink",1,0,1,1,-1),.5),Voice(),show_hud=False)
if __name__=="__main__":unittest.main()
