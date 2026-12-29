import os,unittest
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import pygame
from src.avatar import Avatar
from src.config import SUKI_CLEAN
from src.renderer import Renderer
from src.physics import Pose
from src.audio import Voice
class OBSModeTests(unittest.TestCase):
    def test_green_capture_has_no_hud(self):
        pygame.display.init();pygame.font.init();s=pygame.display.set_mode((960,540))
        r=Renderer(Avatar(SUKI_CLEAN))
        r.draw(s,Pose(),Voice(),background=1,show_hud=False)
        for position in [(0,0),(959,0),(959,539),(0,539),(25,50),(25,520)]:
            self.assertEqual(tuple(s.get_at(position))[:3],(0,255,0))
        self.assertNotEqual(tuple(s.get_at((480,250)))[:3],(0,255,0))
        pygame.display.quit();pygame.font.quit()
if __name__=="__main__":unittest.main()
