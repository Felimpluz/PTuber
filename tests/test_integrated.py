import unittest,math
from src.config import SUKI,ROOT
from src.words import FastWordEvents,WordEvent
from src.gestures import GesturePolicy,overlay,DURATION,Gesture
from src.physics import BodyMotion
from src.visemes import VisemeMotion,demo_vowel
from src.audio import Analyzer
from src.prosody import Prosody

class IntegratedTests(unittest.TestCase):
    def test_extended_vocab(self):
        g=GesturePolicy(SUKI/"gestures-full.json")
        self.assertEqual(len(g.phrases),12)
        try:
            from vosk import Model,SetLogLevel
        except ImportError:
            self.skipTest("Optional vosk")
        path=ROOT/"models"/"vosk-model-small-es-0.42"
        if not path.exists():self.skipTest("Optional model")
        SetLogLevel(-1);m=Model(str(path))
        for phrase in g.phrases:
            for w in phrase.split():self.assertGreaterEqual(m.vosk_model_find_word(w),0,w)
    def test_each_phrase_partial_once(self):
        g=GesturePolicy(SUKI/"gestures-full.json")
        for phrase in g.phrases:
            f=FastWordEvents(g.phrases)
            self.assertIn(phrase,[e.phrase for e in f.push({"partial":phrase})])
            self.assertEqual(f.push({"text":phrase},final=True),[])
    def test_integrated_pose_each_gesture(self):
        body=BodyMotion();v=VisemeMotion();a=Analyzer();pro=Prosody()
        for name,duration in DURATION.items():
            if not duration:continue
            for i in range(30):
                x,rate=demo_vowel("AEIOU"[i%5])
                f=a.analyze(x,rate);state=pro.update(f,1/30,a.gate)
                p=v.update(body.update(f,state,1/30),f,x,rate,1/30,a.gate)
                q=overlay(p,Gesture("bonis",name,1,0,duration,1,1),duration/2)
                self.assertEqual((p.mouth_open,p.mouth_width_scale,p.mouth_height_scale),(q.mouth_open,q.mouth_width_scale,q.mouth_height_scale))
                self.assertLessEqual(abs(q.hair_lag-q.x),4.00001)
                self.assertLessEqual(abs(q.tilt),13)
                self.assertTrue(all(math.isfinite(x) for x in vars(q).values()))
    def test_suki_original_config_unchanged(self):
        g=GesturePolicy(SUKI/"gestures.json")
        self.assertEqual(set(g.phrases),{"hola","no sé","bonis"})
    def test_F_no_teeth(self):
        v=VisemeMotion();x,r=demo_vowel("F");f=Analyzer().analyze(x,r)
        for _ in range(20):p=v.update(BodyMotion().update(f,Prosody().update(f,1/30,.012),1/30),f,x,r,1/30)
        self.assertEqual(v.label,"F")
        self.assertNotIn("mouth_teeth",vars(p))

if __name__=="__main__":unittest.main()
