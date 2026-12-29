from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUKI = ROOT / "assets" / "avatars" / "Suki"
SUKI_CLEAN = ROOT / "assets" / "avatars" / "SukiClean"
WIDTH, HEIGHT = 960, 540
FPS = 30
DEFAULT_GATE = 0.012  # RMS amplitude on normalized [-1, 1] microphone samples
DEFAULT_GAIN = 4.0
MIN_HEAR_HZ = 65
MAX_HEAR_HZ = 450
