import math
import unittest
from src.audio import Voice, Analyzer
from src.prosody import Prosody, expression_demo, ExpressionState
from src.physics import Motion, ExpressionMotion

class ProsodyTests(unittest.TestCase):
    def test_dbfs(self):
        self.assertAlmostEqual(Voice(rms=.1).dbfs,-20,places=4)
        self.assertEqual(Voice().dbfs,-80)
    def test_normal_voice_calibration_requires_voicing(self):
        p=Prosody()
        self.assertFalse(p.calibrate([Voice(rms=.1)]*100,.012))
        wave=[Voice(.1,.35,160,.9,.2,True,.7)]*80
        self.assertTrue(p.calibrate(wave,.012))
        self.assertAlmostEqual(p.normal_rms,.1)
        self.assertAlmostEqual(p.normal_pitch,160)
    def test_short_burst_does_not_trigger_whisper(self):
        p=Prosody()
        v=Voice(.03,.08,0,0,.5,False,.1)
        for _ in range(4): state=p.update(v,1/30,.012)
        self.assertNotEqual(state.name,"whisper")
        for _ in range(9): state=p.update(v,1/30,.012)
        self.assertEqual(state.name,"whisper")
    def test_silence_wins_over_whisper(self):
        p=Prosody()
        for _ in range(25): state=p.update(Voice(.005,.0,0,0,.9,False,.1),1/30,.012)
        self.assertEqual(state.name,"silence")
    def test_loudness_has_hysteresis(self):
        p=Prosody()
        for i in range(15):
            state=p.update(Voice(.24,.7,165+i*4,.9,.25,True,.7),1/30,.012)
        self.assertEqual(state.name,"strong")
        for i in range(6):
            state=p.update(Voice(.13,.4,165+i*7,.9,.25,True,.7),1/30,.012)
        self.assertEqual(state.name,"strong")
        for i in range(15):
            state=p.update(Voice(.08,.2,180+i*5,.9,.25,True,.7),1/30,.012)
        self.assertEqual(state.name,"normal")
    def test_sustained_needs_time_and_stable_pitch(self):
        p=Prosody()
        f=Voice(.07,.3,196,.95,.2,True,.8)
        for _ in range(12): state=p.update(f,1/30,.012)
        self.assertNotEqual(state.name,"sustained")
        for _ in range(20): state=p.update(f,1/30,.012)
        self.assertEqual(state.name,"sustained")
        for _ in range(12): state=p.update(Voice(),1/30,.012)
        self.assertEqual(state.name,"silence")
    def test_moving_pitch_is_not_sustained(self):
        p=Prosody()
        for i in range(90):
            f=Voice(.075,.25,140+60*(i%10)/10,.9,.22,True,.7)
            state=p.update(f,1/30,.012)
        self.assertEqual(state.name,"normal")
    def test_demo_runs_through_real_analysis(self):
        a,p=Analyzer(),Prosody()
        observed={}
        for i in range(345):
            f=a.analyze(*expression_demo(i/30))
            state=p.update(f,1/30,a.gate)
            if i in (16,70,127,202,288):observed[i]=state.name
        self.assertEqual(list(observed.values()),["silence","normal","whisper","strong","sustained"])
    def test_weak_whisper_below_normal_gate(self):
        import numpy as np
        a=Analyzer(gate=.035); a.noise_floor=.005
        p=Prosody(normal_rms=.065)
        y=np.random.default_rng(17).normal(0,.015,4080)
        weak=a.analyze(y,48000,weak_voice=True)
        self.assertEqual(weak.energy,0)
        self.assertGreater(weak.brightness,.1)
        for _ in range(15):state=p.update(weak,1/30,a.gate,a.noise_floor)
        self.assertEqual(state.name,"whisper")
        # Stage 1 remains gated, no accidental opening.
        plain=a.analyze(y,48000)
        self.assertEqual(plain.brightness,0)
        self.assertEqual(plain.energy,0)
    def test_whisper_calibration_does_not_accept_silence(self):
        p=Prosody()
        self.assertFalse(p.calibrate_whisper([Voice(rms=.001)]*90,.005))
        v=Voice(.014,0,0,0,.6,False,.1)
        self.assertTrue(p.calibrate_whisper([v]*90,.005))
        self.assertAlmostEqual(p.whisper_ref,.014)
    def test_background_below_floor_is_silent(self):
        p=Prosody()
        v=Voice(.006,0,0,0,.8,False,.2)
        for _ in range(30):state=p.update(v,1/30,.025,.006)
        self.assertEqual(state.name,"silence")
    def test_low_band_ratio(self):
        import numpy as np
        a=Analyzer()
        x=np.arange(4080)/48000
        low=a.analyze(.18*np.sin(2*np.pi*150*x),48000)
        high=a.analyze(.18*np.sin(2*np.pi*1800*x),48000)
        self.assertGreater(low.low_fraction,.9)
        self.assertLess(high.low_fraction,.1)

class ExpressionTests(unittest.TestCase):
    def test_preserve_previous_mouth_exactly(self):
        m,expr=Motion(),ExpressionMotion()
        for i in range(90):
            v=Voice(.1,.7*(.5+.5*math.sin(i/8)),200,.9,.5,True,.7)
            a=m.update(v,1/30)
            b=expr.update(v,ExpressionState(name="strong"),1/30)
            self.assertEqual(a.mouth_open,b.mouth_open)
            self.assertEqual(a.mouth_wide,b.mouth_wide)
            self.assertEqual((b.body_sx,b.body_sy),(1,1))
    def test_whisper_closes_eyes_and_strong_opens(self):
        m=ExpressionMotion()
        v=Voice(.025,.055,0,0,.3,False,.2)
        for _ in range(20):p=m.update(v,ExpressionState(name="whisper"),1/30)
        self.assertLess(p.eye_open,.43)
        self.assertGreater(p.eye_open,.34)
        for _ in range(25):p=m.update(Voice(.25,.9,240,.9,.3,True,.5),ExpressionState(name="strong"),1/30)
        self.assertGreater(p.eye_open,1.08)
        self.assertLess(p.y,-7)
    def test_sustained_gaze_stays_sideways_then_returns(self):
        m=ExpressionMotion()
        f=Voice(.1,.3,180,.95,.3,True,.7)
        for i in range(40):p=m.update(f,ExpressionState(name="sustained"),1/30)
        first=p.gaze_x
        self.assertGreater(first,10.4)
        for i in range(40):p=m.update(f,ExpressionState(name="sustained"),1/30)
        self.assertAlmostEqual(p.gaze_x,first,places=3)
        for i in range(40):p=m.update(f,ExpressionState(name="normal"),1/30)
        self.assertAlmostEqual(p.gaze_x,0,places=3)
        for i in range(40):p=m.update(f,ExpressionState(name="sustained"),1/30)
        self.assertLess(p.gaze_x,-10.4)
    def test_sustained_holds_pose(self):
        m=ExpressionMotion()
        f=Voice(.1,.3,180,.95,.3,True,.7)
        for _ in range(20):m.update(f,ExpressionState(name="normal",pitch_rel=.3),1/30)
        m.update(f,ExpressionState(name="sustained"),1/30)
        t=(m.pose.x,m.pose.y,m.pose.eye_open,m.pose.brows,m.pose.head_sx,m.pose.head_sy)
        for _ in range(90):m.update(f,ExpressionState(name="sustained"),1/30)
        self.assertEqual(t,(m.pose.x,m.pose.y,m.pose.eye_open,m.pose.brows,m.pose.head_sx,m.pose.head_sy))

if __name__=="__main__":unittest.main()
