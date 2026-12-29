import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest
from unittest.mock import patch
from dataclasses import replace
import pygame
from src.avatar import Avatar
from src.config import SUKI_CLEAN
from src.hair import HairMesh
from src.renderer import Renderer
from src.physics import Pose
from src.audio import Voice

class MemorySafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init();pygame.font.init()
        cls.screen=pygame.display.set_mode((640,360))
    @classmethod
    def tearDownClass(cls):
        pygame.display.quit();pygame.font.quit()
    def test_hair_reuses_large_surfaces_and_bounded_stripes(self):
        part=Avatar(SUKI_CLEAN).parts["back_layer"]
        mesh=HairMesh(part.image,part.origin[1])
        before=mesh.render(0,0,0)
        original=pygame.image.tobytes(before,"RGBA")
        canvas=mesh._canvas
        for i in range(64):
            after=mesh.render((i%40)-20,(i%17),i%11)
            self.assertIs(after,before)
            self.assertIs(mesh._canvas,canvas)
            self.assertLessEqual(len(mesh._stripes),32)
        self.assertNotEqual(pygame.image.tobytes(after,"RGBA"),original)
        self.assertEqual(after.get_at((0,0)).a,0)
    def test_hair_oom_degrades_instead_of_crashing(self):
        renderer=Renderer(Avatar(SUKI_CLEAN))
        pose=replace(Pose(),hair_sway=12,hair_spread=5)
        with patch("src.renderer.HairMesh",side_effect=pygame.error("Out of memory")) as factory:
            renderer.draw(self.screen,pose,Voice(),show_hud=False)
            renderer.draw(self.screen,pose,Voice(),show_hud=False)
        self.assertEqual(factory.call_count,1)
        self.assertFalse(renderer.hair_motion)
        self.assertTrue(renderer.hair_memory_fallback)
        self.assertFalse(renderer.hair_meshes)
    def test_unrelated_render_errors_not_hidden(self):
        renderer=Renderer(Avatar(SUKI_CLEAN))
        with patch("src.renderer.HairMesh",side_effect=pygame.error("Invalid format")):
            with self.assertRaisesRegex(pygame.error,"Invalid format"):
                renderer.draw(self.screen,replace(Pose(),hair_sway=10),Voice(),show_hud=False)
