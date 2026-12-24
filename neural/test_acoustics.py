import unittest
import tempfile
from pathlib import Path
try:
    import numpy as np
    import soundfile as sf
except ImportError:
    np = None

@unittest.skipIf(np is None,"acoustic dependencies unavailable")
class TestAcoustics(unittest.TestCase):
    def test_known_pitch_and_silence(self):
        from neural.acoustics import analyze
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"tone.wav"
            sr=24000
            sf.write(p,.2*np.sin(2*np.pi*200*np.arange(sr)/sr),sr)
            self.assertAlmostEqual(analyze(p)["pitch_median_hz"],200,delta=5)
            sf.write(p,np.zeros(sr),sr)
            self.assertIsNone(analyze(p)["pitch_median_hz"])
