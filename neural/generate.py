"""Local neural baseline. No commercial speech API. Model downloads may be required."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import wave
import math
import struct
from functools import lru_cache
from threading import RLock

_inference_lock = RLock()

@lru_cache(maxsize=2)
def get_pipeline(device):
    from kokoro import KPipeline
    return KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M', device=device)


def validate(text, speed):
    if not text.strip() or len(text) > 4000:
        raise ValueError("Text must contain 1–4000 characters")
    if not math.isfinite(speed) or not 0.75 <= speed <= 1.25:
        raise ValueError("Speed must be between 0.75 and 1.25")

def inspect_wav(path):
    with wave.open(str(path), "rb") as f:
        if f.getsampwidth() != 2 or f.getnchannels() != 1:
            raise ValueError("Expected mono PCM16")
        rate, count = f.getframerate(), f.getnframes()
        samples = [x[0] for x in struct.iter_unpack("<h", f.readframes(count))]
    if not samples or not any(samples):
        raise ValueError("Empty or silent synthesis")
    return {"sample_rate": rate, "duration_seconds": count/rate,
            "peak": max(abs(x) for x in samples)/32768,
            "clipped_samples": sum(x in (-32768,32767) for x in samples),
            "rms": math.sqrt(sum(x*x for x in samples)/len(samples))/32768}

def generate(text, speed, output, device):
    validate(text, speed)
    import numpy as np
    import soundfile as sf
    with _inference_lock:
        pipeline = get_pipeline(device)
        chunks = [audio.detach().cpu().numpy() if hasattr(audio, "detach") else np.asarray(audio)
                  for _, _, audio in pipeline(text, voice="af_heart", speed=speed)]
    if not chunks:
        raise RuntimeError("No audio generated")
    audio = np.concatenate(chunks)
    if not np.isfinite(audio).all() or np.max(np.abs(audio)) >= 1:
        raise RuntimeError("Nonfinite or clipping audio")
    output = Path(output)
    if output.suffix.lower() != ".wav":
        raise ValueError("Output must be WAV")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp)/"audio.wav"
        sf.write(staged, audio, 24000, subtype="PCM_16")
        metrics = inspect_wav(staged)
        if metrics["clipped_samples"]:
            raise RuntimeError("PCM clipping detected")
        receipt = {"engine":"kokoro", "model":"hexgrad/Kokoro-82M",
                   "voice":"af_heart", "profile":"willow-baseline",
                   "synthetic":True, "accent_verified":False,
                   "speed":speed, "sha256":hashlib.sha256(staged.read_bytes()).hexdigest(),
                   "metrics":metrics}
        os.replace(staged, output)
    return receipt

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--text", required=True)
    p.add_argument("--speed", type=float, default=0.94)
    p.add_argument("--output", default="willow.wav")
    p.add_argument("--device", choices=["cpu","cuda"], default="cpu")
    a = p.parse_args()
    print(json.dumps(generate(a.text,a.speed,a.output,a.device),indent=2))
