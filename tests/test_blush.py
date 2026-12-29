import unittest
from src.physics import Pose
from src.gestures import Gesture,overlay

class BlushTests(unittest.TestCase):
    def test_bonis_blush_and_fade(self):
        base=Pose(mouth_open=.5)
        g=Gesture("bonis","tilt",1,0,1,1,1)
        pose=overlay(base,g,.5)
        self.assertGreater(pose.blush,.7)
        self.assertEqual(pose.mouth_open,base.mouth_open)
        self.assertEqual(base.blush,0)
        self.assertLess(overlay(base,g,1).blush,.01)
    def test_non_blush_phrase(self):
        self.assertEqual(overlay(Pose(),Gesture("hola","nod",1,0,1,1,1),.5).blush,0)
if __name__=="__main__":unittest.main()
