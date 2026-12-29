import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT","1")
import json
import math
import tempfile
import sys
from types import SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pygame

from src.audio import Analyzer, Microphone, Voice, demo_samples
from src.avatar import Avatar
from src.config import SUKI
from src.physics import Motion
from src.renderer import Renderer, rounded_w_mouth

def tone(f, amplitude=.3, rate=48000, duration=.085):
    return amplitude*np.sin(2*np.pi*f*np.arange(int(rate*duration))/rate)

class AudioTests(unittest.TestCase):
    def setUp(self): self.a=Analyzer()
    def test_silence(self):
        self.assertEqual(self.a.analyze(np.zeros(4096),48000),Voice())
    def test_below_gate(self):
        self.assertEqual(self.a.analyze(tone(200,.0005),48000).energy,0)
    def test_rms(self):
        self.assertAlmostEqual(self.a.analyze(tone(200),48000).rms,.3/math.sqrt(2),places=2)
    def test_energy(self):
        self.assertGreater(self.a.analyze(tone(200,.3),48000).energy,self.a.analyze(tone(200,.05),48000).energy)
    def test_pitch_range(self):
        for f in (85,110,150,200,270,350,420):
            with self.subTest(f=f):
                v=self.a.analyze(tone(f),48000)
                self.assertTrue(v.voiced)
                self.assertAlmostEqual(v.pitch,f,delta=f*.04)
    def test_noise_unvoiced(self):
        v=self.a.analyze(np.random.default_rng(1).normal(0,.1,4080),48000)
        self.assertFalse(v.voiced)
        self.assertGreater(v.energy,0)
    def test_brightness(self):
        self.assertGreater(self.a.analyze(tone(2700),48000).brightness,self.a.analyze(tone(175),48000).brightness)
    def test_finite(self):
        v=self.a.analyze([float("nan"),float("inf")]*2000,48000)
        self.assertTrue(math.isfinite(v.rms))
    def test_calibrate(self):
        self.a.calibrate([.02,.021,.019])
        self.assertAlmostEqual(self.a.gate,.05)
    def test_clamp(self):
        self.a.gain=20
        self.assertEqual(self.a.analyze(tone(220,1),48000).energy,1)
    def test_demo_silent_and_talk(self):
        x,r=demo_samples(0)
        self.assertEqual(self.a.analyze(x,r).energy,0)
        x,r=demo_samples(2)
        self.assertGreater(self.a.analyze(x,r).energy,0)
    def test_microphone_callback_no_recording(self):
        m=Microphone()
        for _ in range(20): m._callback(np.ones((500,1),dtype=np.float32),500,None,None)
        self.assertLessEqual(m.blocks.qsize(),8)
        m.stop()
        self.assertEqual(m.blocks.qsize(),0)
        self.assertFalse(m.active)
    def test_microphone_failure_graceful(self):
        def unavailable(*args):
            raise RuntimeError("no test microphone")
        m=Microphone()
        with patch.dict(sys.modules,{"sounddevice":SimpleNamespace(query_devices=unavailable)}):
            self.assertFalse(m.start())
        self.assertFalse(m.active)
        self.assertIn("no test microphone",m.error)
    def test_microphone_stream_path(self):
        class FakeStream:
            def __init__(self, **kwargs):
                self.callback=kwargs["callback"]
                self.stopped=False
                self.closed=False
            def start(self):
                samples=tone(220,.25).reshape(-1,1).astype(np.float32)
                self.callback(samples,len(samples),None,None)
            def stop(self): self.stopped=True
            def close(self): self.closed=True
        fake=SimpleNamespace(query_devices=lambda *a:{"default_samplerate":48000,"name":"Test input"},
                             InputStream=FakeStream)
        m=Microphone()
        with patch.dict(sys.modules,{"sounddevice":fake}):
            self.assertTrue(m.start())
            stream=m.stream
            samples,rate=m.read()
            v=self.a.analyze(samples,rate)
            self.assertAlmostEqual(v.pitch,220,delta=8)
            self.assertGreater(v.energy,0)
            m.stop()
            self.assertTrue(stream.stopped and stream.closed)
            self.assertFalse(m.active)

class MotionTests(unittest.TestCase):
    def test_response(self):
        m=Motion()
        v=Voice(.1,.8,200,.9,.4,True)
        for _ in range(20): p=m.update(v,1/30)
        self.assertGreater(p.mouth_open,.6)
        self.assertGreater(p.body_sy,1.02)
        self.assertLess(p.y,0)
    def test_decay(self):
        m=Motion()
        for _ in range(30): p=m.update(Voice(.1,.8,200,.9,.4,True),1/30)
        for _ in range(60): p=m.update(Voice(),1/30)
        self.assertLess(p.mouth_open,.01)
    def test_blinks(self):
        m=Motion()
        minimum=1
        for _ in range(300): minimum=min(minimum,m.update(Voice(),1/60).eye_open)
        self.assertLess(minimum,.3)
        self.assertEqual(m.pose.eye_open,1)
    def test_time_independent(self):
        a,b=Motion(),Motion()
        v=Voice(.1,.8,200,.9,.4,True)
        for _ in range(90): a.update(v,1/30)
        for _ in range(180): b.update(v,1/60)
        self.assertAlmostEqual(a.pose.mouth_open,b.pose.mouth_open,places=2)

class RigRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        cls.screen=pygame.display.set_mode((960,540))
        cls.avatar=Avatar(SUKI)
        cls.renderer=Renderer(cls.avatar)
    @classmethod
    def tearDownClass(cls): pygame.quit()
    def test_all_layers_have_trimmed_dimensions(self):
        self.assertEqual(len(self.avatar.parts),10)
        for name,part in self.avatar.parts.items():
            data=self.avatar.rig["parts"][name]
            self.assertEqual(list(part.image.get_size()),data["size"])
            self.assertLessEqual(part.image.get_width(),data["original_size"][0])
            self.assertGreater(part.image.get_bounding_rect().w,0)
        self.assertLess(self.avatar.parts["mouth"].image.get_width(),30)
        self.assertLess(self.avatar.parts["eyebrow_left"].image.get_width(),100)
        self.assertLess(self.avatar.parts["eye_left"].image.get_width(),70)
        self.assertLess(self.avatar.parts["face"].image.get_height(),180)
    def test_speaking_changes_render(self):
        m=Motion()
        p=m.update(Voice(),1/30)
        self.renderer.draw(self.screen,p,Voice(),show_hud=False)
        idle=pygame.image.tobytes(self.screen,"RGB")
        f=Voice(.2,.8,220,.9,.5,True)
        for _ in range(30): p=m.update(f,1/30)
        self.renderer.draw(self.screen,p,f,show_hud=False)
        self.assertNotEqual(idle,pygame.image.tobytes(self.screen,"RGB"))
    def test_closed_eyes_do_not_leave_pink_iris_slivers(self):
        from src.physics import Pose
        self.renderer.draw(self.screen,Pose(),Voice(),show_hud=False)
        # In the same head coordinates: pink iris and pink cheek silhouettes
        # should be absent in the closed-lid eye region, not a floating sliver.
        a=pygame.surfarray.array3d(self.screen)[370:562,230:288]
        pink=lambda z:int(np.count_nonzero((z[:,:,0]>160)&(z[:,:,1]<130)&(z[:,:,2]>75)))
        self.renderer.draw(self.screen,Pose(eye_open=.08),Voice(),show_hud=False)
        b=pygame.surfarray.array3d(self.screen)[370:562,230:288]
        self.assertGreater(pink(a),500)
        self.assertLess(pink(b),15)
    def test_body_drawn_in_front_of_back_hair(self):
        self.renderer.draw(self.screen,Motion().pose,Voice(),show_hud=False)
        # The intended shirt shoulder covers the lower central back hair.
        r,g,b,_=self.screen.get_at((450,370))
        self.assertGreater(b,r)
    def test_neck_has_no_yellow_or_transparent_gap(self):
        self.renderer.draw(self.screen,Motion().pose,Voice(),show_hud=False)
        for y in range(320,350):
            r,g,b,_=self.screen.get_at((480,y))
            self.assertFalse(r>180 and g>160 and b<155,(y,r,g,b))
        # The scarf sits high at the neck and the lower body is still visible.
        r,g,b,_=self.screen.get_at((480,370))
        self.assertGreater(r,220)
        self.assertGreater(b,150)
        r,g,b,_=self.screen.get_at((480,430))
        self.assertGreater(b,r)
    def test_isolated_mouth_leaves_other_layers_identical(self):
        from src.physics import Pose, mouth_only_pose
        p=mouth_only_pose(Pose(x=4,y=-8,head_sx=1.1,body_sy=1.3,mouth_open=0,eye_open=.1))
        self.renderer.draw(self.screen,p,Voice(),show_hud=False)
        a=pygame.surfarray.array3d(self.screen).copy()
        p=mouth_only_pose(Pose(x=-4,y=9,head_sx=.9,body_sy=.8,mouth_open=1,eye_open=.08))
        self.renderer.draw(self.screen,p,Voice(),show_hud=False)
        b=pygame.surfarray.array3d(self.screen).copy()
        diff=np.any(a!=b,axis=2)
        self.assertTrue(diff.any())
        xs,ys=np.where(diff)
        # All changed pixels remain within the localized mouth region.
        self.assertTrue(xs.min()>440 and xs.max()<495 and ys.min()>285 and ys.max()<335)
    def test_rounded_w_on_top_and_single_u_below(self):
        mouth=rounded_w_mouth(34,23)
        # Two upper dips, center peak, and one filled rounded lower bowl.
        self.assertLess(mouth.get_at((10,2)).a,32)
        self.assertGreater(mouth.get_at((19,2)).a,128)
        self.assertLess(mouth.get_at((27,2)).a,32)
        self.assertGreater(mouth.get_at((19,22)).a,128)
        self.assertLess(mouth.get_at((6,22)).a,32)
        self.assertLess(mouth.get_at((31,22)).a,32)
    def test_max_mouth_remains_within_white_face(self):
        from src.physics import Pose
        for stretch in (.975,1,1.025):
            for w in (0,.5,1):
                p=Pose(x=4,y=-7,head_sx=stretch,head_sy=2-stretch,mouth_open=0)
                self.renderer.draw(self.screen,p,Voice(),show_hud=False)
                before=pygame.surfarray.array3d(self.screen).copy()
                p.mouth_open=1
                p.mouth_wide=w
                self.renderer.draw(self.screen,p,Voice(),show_hud=False)
                after=pygame.surfarray.array3d(self.screen)
                changed=np.any(before!=after,axis=2)
                self.assertTrue(changed.any())
                touched=before[changed]
                white=(touched[:,0]>215)&(touched[:,1]>215)&(touched[:,2]>215)
                old_lip=(touched[:,0]>150)&(touched[:,1]<145)&(touched[:,2]>65)
                # Prefer no overlap whatsoever with the purple chin outline.
                lip_fringe=(touched[:,0]>185)&(touched[:,2]>150)&(touched[:,0]>=touched[:,2])&(touched[:,2]>=touched[:,1])
                self.assertTrue(np.all(white|old_lip|lip_fringe),"Mouth touched face outline or surrounding art")
    def test_green_chroma(self):
        self.renderer.draw(self.screen,Motion().pose,Voice(),background=1,show_hud=False)
        self.assertEqual(self.screen.get_at((0,0))[:3],(0,255,0))
    def test_sizes(self):
        for size in ((640,360),(960,540),(1280,720),(400,200)):
            surface=pygame.Surface(size)
            self.renderer.draw(surface,Motion().pose,Voice(),show_hud=True)

if __name__=="__main__": unittest.main()
