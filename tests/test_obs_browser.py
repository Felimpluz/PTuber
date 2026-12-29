import os,unittest,urllib.request,time
from io import BytesIO
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import pygame
from src.obs_output import LocalBrowserOutput,FrameHub
from src.renderer import Renderer
from src.avatar import Avatar
from src.config import SUKI_CLEAN
from src.physics import Pose
from src.audio import Voice
class BrowserOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init();pygame.font.init();pygame.display.set_mode((1,1))
    @classmethod
    def tearDownClass(cls):
        pygame.display.quit();pygame.font.quit()
    def test_transparent_independent_frames(self):
        src=pygame.Surface((640,360),pygame.SRCALPHA)
        render=Renderer(Avatar(SUKI_CLEAN))
        stream=LocalBrowserOutput(0,fps=30);stream.start()
        try:
            self.assertTrue(stream.url.startswith("http://127.0.0.1:"))
            with urllib.request.urlopen(stream.url,timeout=2) as response:
                self.assertIn(b'canvas',response.read())
            render.draw(src,Pose(),Voice(),show_hud=False,transparent=True)
            self.assertEqual(src.get_at((0,0)).a,0)
            self.assertGreater(src.get_at((320,180)).a,0)
            stream.submit(src)
            with urllib.request.urlopen(stream.url+"frame.png?after=-1",timeout=3) as response:
                seq=response.headers["X-Frame"];png=response.read()
            img=pygame.image.load(BytesIO(png),"frame.png")
            self.assertEqual(img.get_size(),(640,360));self.assertEqual(img.get_at((0,0)).a,0)
            time.sleep(.045)
            render.draw(src,Pose(y=-17,mouth_open=.8),Voice(),show_hud=False,transparent=True)
            stream.submit(src)
            with urllib.request.urlopen(stream.url+"frame.png?after="+seq,timeout=3) as response:
                self.assertNotEqual(seq,response.headers["X-Frame"]);self.assertNotEqual(png,response.read())
            # No window is required for rendering the source Surface.
            self.assertEqual(pygame.display.get_surface().get_size(),(1,1))
        finally:stream.stop()
    def test_reused_frames_preserve_alpha_and_bound_buffers(self):
        hub=FrameHub(fps=30);surface=pygame.Surface((12,12),pygame.SRCALPHA)
        for i in range(30):
            hub.last_submit=-999;surface.fill((i,200,50,37+i))
            self.assertTrue(hub.submit(surface))
            frame=hub.queue.get_nowait()
            self.assertEqual(pygame.image.tobytes(frame,"RGBA"),pygame.image.tobytes(surface,"RGBA"))
            hub.free.put_nowait(frame)
        self.assertEqual(hub.allocated,1)
if __name__=="__main__":unittest.main()
