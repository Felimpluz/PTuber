import unittest
import numpy as np
from src.visemes import *
from src.audio import Analyzer,Voice
from src.physics import Pose

class VisemeTests(unittest.TestCase):
    def test_all_vowels_at_multiple_pitches(self):
        for label in DEFAULT_CENTERS:
            for pitch in (110,155,220,270):
                with self.subTest(label=label,pitch=pitch):
                    x,r=demo_vowel(label,pitch=pitch)
                    self.assertEqual(vowel_label(formants(x,r)),label)
    def test_vowel_shapes_and_silence(self):
        analyzer=Analyzer()
        for label in DEFAULT_CENTERS:
            v=VisemeMotion();x,r=demo_vowel(label)
            f=analyzer.analyze(x,r)
            for _ in range(20):p=v.update(Pose(mouth_open=.9),f,x,r,1/30)
            self.assertEqual(v.label,label)
            self.assertAlmostEqual(p.mouth_width_scale,SHAPES[label][0],delta=.02)
            self.assertAlmostEqual(p.mouth_height_scale,SHAPES[label][1],delta=.02)
            for _ in range(30):p=v.update(Pose(),Voice(),[],r,1/30)
            self.assertEqual(v.label,"silence")
            self.assertAlmostEqual(p.mouth_width_scale,1,delta=.02)
    def test_nasal_fricative(self):
        a=Analyzer()
        for label in ("M/P/B","F"):
            v=VisemeMotion();x,r=demo_vowel(label);f=a.analyze(x,r)
            for _ in range(20):p=v.update(Pose(mouth_open=.8),f,x,r,1/30)
            self.assertEqual(v.label,label)
            self.assertLess(p.mouth_height_scale,.32)
    def test_calibrate_and_invalid(self):
        v=VisemeMotion()
        self.assertFalse(v.calibrate("A",[None]*10))
        self.assertTrue(v.calibrate("A",[(820,1520)]*12))
        self.assertEqual(v.centers["A"],(820,1520))
        self.assertEqual(vowel_label((820,1520),v.centers),"A")
    def test_preserves_pose(self):
        v=VisemeMotion();x,r=demo_vowel("U");f=Analyzer().analyze(x,r)
        pose=Pose(tilt=6,x=3,mouth_open=.6)
        for _ in range(10):p=v.update(pose,f,x,r,1/30)
        self.assertEqual((p.tilt,p.x,p.mouth_open),(6,3,.6))
        self.assertEqual(pose.mouth_width_scale,1)
    def test_invalid_signal(self):
        self.assertIsNone(formants([],48000))
        self.assertIsNone(formants(np.zeros(2400),48000))
        self.assertIsNone(formants(np.zeros(4800),4000))

if __name__=="__main__":unittest.main()
