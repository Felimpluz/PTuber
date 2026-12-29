import json,math,time,unittest
import numpy as np
from src.config import ROOT,SUKI
from src.words import WordEvent, extract_events, StreamingResampler, SpeechWorker, validated_bonis, FastWordEvents
from src.gestures import Gesture,GesturePolicy,overlay,DURATION
from src.physics import Pose

PHRASES=("hola","no sé","bonis")
def event_result(*tokens,conf=.95):
    return json.dumps({"result":[{"word":t,"conf":conf} for t in tokens]})
class WordTests(unittest.TestCase):
    def test_exact_words(self):
        self.assertEqual([e.phrase for e in extract_events(event_result("hola","amiga","bonis"),PHRASES)],["hola","bonis"])
    def test_not_substrings(self):
        self.assertEqual(extract_events(event_result("holanda","bonitos","boni"),PHRASES),[])
    def test_reject_low_confidence(self):
        self.assertEqual(extract_events(event_result("hola",conf=.3),PHRASES),[])
    def test_hesitation(self):
        self.assertEqual([e.phrase for e in extract_events(event_result("no","sé","porque"),PHRASES)],["no sé"])
        self.assertEqual([e.phrase for e in extract_events(event_result("no","se"),PHRASES)],["no sé"])
        self.assertEqual(extract_events(event_result("no","se","puede"),PHRASES),[])
    def test_bonis_fallback_needs_low_confidence_overlap(self):
        weak={"result":[{"word":"bombones","conf":.34,"start":.09,"end":.72}]}
        focus=[json.dumps({"result":[{"word":"bonis","conf":.98,"start":.18,"end":.66}]})]
        self.assertEqual(validated_bonis(weak,focus).phrase,"bonis")
        high={"result":[{"word":"bombones","conf":.94,"start":.09,"end":.72}]}
        self.assertIsNone(validated_bonis(high,focus))
        distant={"result":[{"word":"otro","conf":.34,"start":1.8,"end":2.3}]}
        self.assertIsNone(validated_bonis(distant,focus))
    def test_bonis_fallback_rejects_uncertain_or_short_token(self):
        weak={"result":[{"word":"x","conf":.34,"start":.09,"end":.72}]}
        for conf,end in [(.6,.68),(.99,.16)]:
            focus=[json.dumps({"result":[{"word":"bonis","conf":conf,"start":.1,"end":end}]})]
            self.assertIsNone(validated_bonis(weak,focus))
    def test_partial_ignored(self):
        self.assertEqual(extract_events('{"partial":"hola"}',PHRASES),[])
    def test_fast_partial_no_duplicate_final(self):
        f=FastWordEvents(PHRASES)
        self.assertEqual([e.phrase for e in f.push({"partial":"hola"})],["hola"])
        self.assertEqual(f.push({"partial":"hola [unk]"}),[])
        self.assertEqual(f.push({"text":"hola"},final=True),[])
        self.assertEqual([e.phrase for e in f.push({"partial":"bonis"})],["bonis"])
    def test_fast_no_confidence_or_ambiguity_filter(self):
        f=FastWordEvents(PHRASES)
        self.assertEqual([e.phrase for e in f.push({"partial":"no se puede"})],["no sé"])
        self.assertEqual(f.push({"partial":"holanda"}),[])
    def test_resampling_counts(self):
        for rate in (44100,48000,16000):
            with self.subTest(rate=rate):
                r=StreamingResampler(rate)
                data=np.sin(2*np.pi*180*np.arange(rate)/rate).astype(np.float32)
                chunks=[r.push(data[i:i+1379]) for i in range(0,len(data),1379)]
                self.assertLessEqual(abs(len(b"".join(chunks))//2-16000),1)
    def test_queue_bounded(self):
        w=SpeechWorker("none",PHRASES);w.enabled=True
        for _ in range(100):w.submit(np.ones(300,dtype=np.float32),48000)
        self.assertLessEqual(w.audio.qsize(),30)
        self.assertTrue(w.reset_event.is_set())
        w.stop()
    def test_actual_model_vocabulary_and_silence(self):
        path=ROOT/"models"/"vosk-model-small-es-0.42"
        if not path.exists():self.skipTest("Optional installed model not present")
        try:import vosk
        except ImportError:self.skipTest("Optional Vosk not installed")
        vosk.SetLogLevel(-1);model=vosk.Model(str(path))
        for word in ("hola","no","sé","bonis"):
            self.assertGreaterEqual(model.vosk_model_find_word(word),0)
        rec=vosk.KaldiRecognizer(model,16000);rec.SetWords(True)
        for _ in range(16):
            if rec.AcceptWaveform(bytes(3200)):
                self.assertEqual(extract_events(rec.Result(),PHRASES),[])
        self.assertEqual(extract_events(rec.FinalResult(),PHRASES),[])
    def test_real_worker_model_load_and_stop(self):
        path=ROOT/"models"/"vosk-model-small-es-0.42"
        if not path.exists():self.skipTest("Optional installed model not present")
        w=SpeechWorker(path,PHRASES);w.start();w.resume()
        deadline=time.monotonic()+12
        while "Cargando" in w.status and time.monotonic()<deadline:time.sleep(.02)
        self.assertEqual(w.status,"Reconocimiento local listo",w.error)
        self.assertEqual(w.vocabulary,dict.fromkeys(PHRASES,True))
        w.stop()
        self.assertFalse(w.thread.is_alive())

class GestureTests(unittest.TestCase):
    def policy(self):return GesturePolicy(SUKI/"gestures.json",seed=17)
    def test_cooldown(self):
        p=self.policy()
        self.assertIsNotNone(p.react(WordEvent("hola",.95),1,.4))
        self.assertIsNone(p.react(WordEvent("bonis",.95),1.1,.4))
        self.assertIsNone(p.react(WordEvent("hola",.95),2.8,.4))
        self.assertIsNotNone(p.react(WordEvent("hola",.95),4,.4))
    def test_all_probabilities_and_no_immediate_repeat(self):
        p=self.policy();chosen=set();last=None
        for i in range(500):
            g=p.react(WordEvent("bonis",.98),i*4,.2)
            self.assertIsNotNone(g);chosen.add(g.name)
            self.assertNotEqual(g.name,last);last=g.name
        self.assertEqual(chosen,{"sweet_smile","tilt","happy_eyes","sparkle"})
    def test_hola_includes_no_gesture(self):
        p=self.policy();names={p.react(WordEvent("hola",.9),i*4,.2).name for i in range(500)}
        self.assertIn("none",names)
    def test_policy_rejects_unconfigured(self):
        self.assertIsNone(self.policy().react(WordEvent("otra",.99),0,.5))
    def test_overlay_does_not_mutate_or_change_validated_mouth(self):
        for name,duration in DURATION.items():
            if not duration:continue
            p=Pose(mouth_open=.61,mouth_wide=.4,gaze_x=3)
            g=Gesture("bonis",name,.99,0,duration,1,1)
            result=overlay(p,g,duration/2)
            self.assertEqual((p.mouth_open,p.mouth_wide,p.tilt,p.gaze_x),(.61,.4,0,3))
            self.assertEqual((result.mouth_open,result.mouth_wide),(.61,.4))
    def test_tilt_leaves_at_end(self):
        p=Pose()
        g=Gesture("no sé","tilt",.95,0,1,1,1)
        self.assertGreater(overlay(p,g,.5).tilt,5)
        self.assertAlmostEqual(overlay(p,g,1).tilt,0)
    def test_sparkle_rare_action_is_local(self):
        p=Pose();g=Gesture("bonis","sparkle",.95,0,1.3,1,1)
        self.assertGreater(overlay(p,g,.65).sparkle,.9)
        self.assertEqual(p.sparkle,0)
if __name__=="__main__":unittest.main()
