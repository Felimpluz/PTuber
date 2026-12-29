import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest
import pygame,numpy as np
from src.hair import hair_transform,deform_hair,PAD
from src.art import lit_variant
from src.avatar import Avatar
from src.config import SUKI
from src.physics import BodyMotion
from src.audio import Voice
from src.prosody import ExpressionState

class PolishTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init();pygame.display.set_mode((1,1));cls.avatar=Avatar(SUKI)
    @classmethod
    def tearDownClass(cls):pygame.display.quit()
    def test_roots_fixed_and_tips_move(self):
        for front,top,h in [(False,36,363),(True,57,320)]:
            self.assertEqual(hair_transform(130,top,h,17,8,7,front),(0,0,0))
            self.assertGreater(hair_transform(top+h,top,h,17,8,7,front)[0],13)
    def test_deformation_no_mutation_and_bounds(self):
        for name in ("front_layer","back_layer"):
            part=self.avatar.parts[name];img=part.image
            original=pygame.image.tobytes(img,"RGBA")
            warped=deform_hair(img,part.origin[1],20,13,10,name=="front_layer")
            self.assertEqual(pygame.image.tobytes(img,"RGBA"),original)
            self.assertEqual(warped.get_size(),(img.get_width()+2*PAD,img.get_height()+2*PAD))
            self.assertGreater(warped.get_bounding_rect().width,img.get_width()-4)
            self.assertEqual(warped.get_at((0,0)).a,0)
    def test_light_cached_variant_preserves_asset(self):
        for name,part in self.avatar.parts.items():
            original=pygame.image.tobytes(part.image,"RGBA")
            variant=lit_variant(name,part.image)
            self.assertEqual(variant.get_size(),part.image.get_size())
            self.assertEqual(pygame.image.tobytes(part.image,"RGBA"),original)
            self.assertGreater(variant.get_bounding_rect().width,0)
    def test_idle_strands_and_voice_response(self):
        m=BodyMotion()
        idle=[m.update(Voice(),ExpressionState(),1/30) for _ in range(240)]
        self.assertGreater(max(p.hair_sway for p in idle)-min(p.hair_sway for p in idle),8)
        active=[m.update(Voice(.25,.9,240,.9,.5,True,.7),ExpressionState(name="normal"),1/30) for _ in range(30)]
        self.assertGreater(max(p.hair_spread for p in active),5)
        self.assertTrue(all(abs(p.hair_sway)<=20 for p in idle+active))

if __name__=="__main__":unittest.main()
