"""Microphone capture and low-cost voice features. No recording or network I/O."""
from dataclasses import dataclass
import math
import queue
import time

import numpy as np

from src.config import DEFAULT_GATE, DEFAULT_GAIN, MIN_HEAR_HZ, MAX_HEAR_HZ


@dataclass(frozen=True)
class Voice:
    rms: float = 0.0
    energy: float = 0.0
    pitch: float = 0.0
    confidence: float = 0.0
    brightness: float = 0.0
    voiced: bool = False
    low_fraction: float = 0.0

    @property
    def dbfs(self):
        return max(-80.0, 20.0*math.log10(max(self.rms, 1e-4)))


class Analyzer:
    def __init__(self, gate=DEFAULT_GATE, gain=DEFAULT_GAIN):
        self.gate = gate
        self.gain = gain
        self.noise_floor = gate / 3

    def calibrate(self, rms_values):
        if rms_values:
            self.noise_floor = max(0.001, float(np.median(rms_values)))
            self.gate = min(0.4, max(0.004, self.noise_floor * 2.5))

    def calibrate_gain(self,normal_rms,target=.58):
        # Normal speaking should sit near the middle of the animation range.
        # This avoids clipping the control envelope when gain was set to 20.
        if not math.isfinite(normal_rms) or normal_rms<=self.gate*1.05:return False
        self.gain=max(.5,min(20.,target/max(.001,normal_rms-self.gate)))
        return True

    def analyze(self, samples, sample_rate, *, weak_voice=False):
        y = np.asarray(samples, dtype=np.float32).reshape(-1)
        if len(y) < 64 or sample_rate < 8000:
            return Voice()
        y = np.nan_to_num(y, nan=0.0, posinf=0.0, neginf=0.0)
        y = y - np.mean(y)
        rms = float(np.sqrt(np.mean(y * y)))
        energy = float(np.clip((rms - self.gate) * self.gain, 0, 1))
        # Stage 2 needs acoustic cues even below the speaking gate, so it
        # can identify a whisper without changing Stage 1 mouth behavior.
        feature_floor = max(.0015, self.noise_floor*1.12) if weak_voice else self.gate
        if rms < feature_floor:
            return Voice(rms=rms)
        # FFT autocorrelation costs O(n log n) and gives a reliable estimate
        # for voiced sounds, not an artificial pitch for unvoiced consonants.
        n = len(y)
        window = np.hanning(n)
        z = y * window
        fft_size = 1 << (2*n-1).bit_length()
        spec = np.fft.rfft(z, n=fft_size)
        power = np.abs(spec) ** 2
        ac = np.fft.irfft(power, n=fft_size)[:n]
        confidence = 0.0
        pitch = 0.0
        lo = max(2, int(sample_rate / MAX_HEAR_HZ))
        hi = min(n-2, int(sample_rate / MIN_HEAR_HZ))
        if ac[0] > 1e-9 and lo < hi:
            ac /= ac[0]
            local = np.flatnonzero((ac[lo:hi] >= ac[lo-1:hi-1]) &
                                   (ac[lo:hi] >= ac[lo+1:hi+1])) + lo
            if len(local):
                strongest = float(np.max(ac[local]))
                candidates = local[ac[local] >= max(0.43, strongest*0.87)]
                if len(candidates):
                    lag = int(candidates[0])
                    confidence = float(ac[lag])
                    pitch = float(sample_rate / lag)
        freqs = np.fft.rfftfreq(fft_size, 1/sample_rate)
        band = (freqs >= 80) & (freqs <= 6500)
        mass = float(np.sum(power[band]))
        centroid = float(np.sum(freqs[band]*power[band])/mass) if mass > 1e-9 else 0
        brightness = float(np.clip((centroid-250)/3500, 0, 1))
        low = (freqs >= 80) & (freqs <= 500)
        low_fraction = float(np.sum(power[low])/mass) if mass > 1e-9 else 0.0
        return Voice(rms, energy, pitch, confidence, brightness, pitch > 0, low_fraction)


class Microphone:
    """Latest samples only; PortAudio runs asynchronously, playback never blocks."""
    def __init__(self, device=None):
        self.device = device
        self.stream = None
        self.rate = 48000
        self.blocks = queue.Queue(maxsize=8)
        self.history = np.empty(0, dtype=np.float32)
        self.last_data = 0.0
        self.status = "Micrófono apagado"
        self.error = None
        self.name = ""
        self.word_sink = None

    def _callback(self, indata, frames, timing, status):
        # Do not do analysis or print from the audio callback.
        samples=indata[:,0].copy()
        if self.word_sink is not None:
            self.word_sink(samples,self.rate)
        try:
            self.blocks.put_nowait(samples)
        except queue.Full:
            try:
                self.blocks.get_nowait()
                self.blocks.put_nowait(samples)
            except (queue.Empty, queue.Full):
                pass

    @property
    def active(self):
        return self.stream is not None

    def start(self):
        self.stop()
        self.error = None
        try:
            import sounddevice as sd
            selected = sd.query_devices(self.device, "input")
            self.rate = int(selected["default_samplerate"])
            self.name = str(selected["name"])
            if self.rate < 8000:
                raise RuntimeError("Frecuencia de muestreo no compatible")
            self.stream = sd.InputStream(device=self.device, channels=1,
                                         samplerate=self.rate, blocksize=0,
                                         dtype="float32", callback=self._callback)
            self.stream.start()
            self.status = "Micrófono activo"
            return True
        except Exception as exc:
            self.stop()
            self.error = str(exc)
            self.status = "Sin micrófono disponible"
            return False

    def stop(self):
        stream, self.stream = self.stream, None
        if stream is not None:
            try:
                stream.stop()
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass
        while True:
            try:
                self.blocks.get_nowait()
            except queue.Empty:
                break
        self.history = np.empty(0, dtype=np.float32)
        self.last_data = 0.0
        self.status = "Micrófono apagado"

    def read(self):
        incoming = []
        while True:
            try:
                incoming.append(self.blocks.get_nowait())
            except queue.Empty:
                break
        if incoming:
            self.last_data = time.monotonic()
            n = int(self.rate * 0.085)
            self.history = np.concatenate([self.history, *incoming])[-n:]
        if not self.active or time.monotonic() - self.last_data > 0.25:
            return np.empty(0, dtype=np.float32), self.rate
        return self.history, self.rate


def demo_samples(t, rate=24000):
    """Silent deterministic stand-in for voice input, for testing the same analyzer."""
    cycle = t % 5
    duration = 0.085
    x = np.arange(int(rate*duration), dtype=np.float32) / rate
    amplitude = 0.001 if cycle < 0.8 or cycle > 4.4 else 0.08 + 0.24 * (0.5+0.5*math.sin(t*6))
    freq = 160 + 75*math.sin(t*2.0)
    return amplitude*(np.sin(2*np.pi*freq*x) + 0.25*np.sin(2*np.pi*freq*2*x)), rate


def input_devices():
    import sounddevice as sd
    return [(i, d["name"], int(d["default_samplerate"])) for i, d in enumerate(sd.query_devices())
            if d["max_input_channels"] > 0]
