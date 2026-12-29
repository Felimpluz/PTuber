import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest
import pygame
from src.avatar import Avatar
from src.config import SUKI,SUKI_CLEAN
from src.render_buffers import TorsoMesh,ScaleBuffers,torso_point
from src.memory import enough_for_words,critically_low

class TorsoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init();pygame.display.set_mode((640,360))
    @classmethod
    def tearDownClass(cls):pygame.display.quit()
    def test_top_neck_bottom_fixed(self):
        neutral=(220.,160.);neck=(240.,137.)
        self.assertEqual(torso_point(0,neutral,neck,140,1.04,12),neck)
        for t in (.7,.8,.9,1.):
            self.assertEqual(torso_point(t,neutral,neck,140,1.04,12),(220.,160.+t*140))
    def test_bottom_pixels_identical_on_both_rigs(self):
        for directory in [SUKI,SUKI_CLEAN]:
            a=Avatar(directory);part=a.parts["body"].image
            scale=a.rig["body_scale"];height=round(part.get_height()*scale)
            m=TorsoMesh();pool=ScaleBuffers()
            frames=[]
            for pose in [((220,100),1,1,0),((244,80),1.04,1.05,12),((202,115),.96,.96,-12)]:
                screen=pygame.Surface((480,340),pygame.SRCALPHA)
                m.draw(screen,part,(220,100),pose[0],scale,*pose[1:],pool)
                frames.append(screen)
            cut=100+int(height*.75)
            lower=[pygame.image.tobytes(f.subsurface((0,cut,480,340-cut)),"RGBA") for f in frames]
            upper=[pygame.image.tobytes(f.subsurface((0,30,480,cut-30)),"RGBA") for f in frames]
            self.assertEqual(lower[0],lower[1])
            self.assertEqual(lower[0],lower[2])
            self.assertNotEqual(upper[0],upper[1])
            self.assertNotEqual(upper[1],upper[2])
    def test_scratch_buffer_reuse_pixel_identical(self):
        pool=ScaleBuffers(max_bytes=512*1024,max_items=8)
        source=Avatar(SUKI_CLEAN).parts["front_layer"].image
        ref=pygame.transform.smoothscale(source,(120,150))
        first=pool.scale(source,(120,150))
        self.assertEqual(pygame.image.tobytes(ref,"RGBA"),pygame.image.tobytes(first,"RGBA"))
        self.assertIs(first,pool.scale(source,(120,150)))
        for i in range(20):pool.scale(source,(100+i,100+i))
        self.assertLessEqual(pool.bytes,pool.max_bytes)
        self.assertLessEqual(len(pool.buffers),pool.max_items)
    def test_windows_commit_thresholds(self):
        self.assertFalse(enough_for_words(40))
        self.assertFalse(enough_for_words(640))
        self.assertTrue(enough_for_words(900))
        self.assertTrue(critically_low(40))
        self.assertFalse(critically_low(200))
        self.assertTrue(enough_for_words(None))
