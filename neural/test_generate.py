import unittest
import tempfile
import wave
import struct
from pathlib import Path
from neural.generate import validate, inspect_wav

class TestBaseline(unittest.TestCase):
    def test_validation(self):
        for text,speed in [("",1),("x",float("nan")),("x",2),("x"*4001,1)]:
            with self.assertRaises(ValueError):
                validate(text,speed)
        validate("Hello",0.94)

    def test_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.wav"
            with wave.open(str(p),"wb") as f:
                f.setparams((1,2,24000,0,"NONE","not compressed"))
                f.writeframes(struct.pack("<hhh",1000,-1000,32767))
            self.assertEqual(inspect_wav(p)["clipped_samples"],1)

if __name__ == "__main__":
    unittest.main()
