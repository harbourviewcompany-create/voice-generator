"""Offline acoustic measurements; estimates, not perceptual certification."""
import json
import argparse
import numpy as np
import soundfile as sf

def analyze(path):
    audio, sr = sf.read(path, dtype="float64")
    if audio.ndim != 1 or sr < 8000 or not len(audio) or not np.isfinite(audio).all():
        raise ValueError("Expected finite mono speech at >=8 kHz")
    size, hop = int(sr*.04), int(sr*.01)
    low, high = int(sr/400), int(sr/75)
    pitches, periodicities, centroids = [], [], []
    active = 0
    for start in range(0,len(audio)-size+1,hop):
        frame = audio[start:start+size]
        if np.sqrt(np.mean(frame**2)) < .005:
            continue
        active += 1
        frame = frame - frame.mean()
        corr = np.correlate(frame,frame,mode="full")[size-1:]
        if corr[0] <= 0:
            continue
        # First strong local maximum avoids choosing a later pitch multiple.
        peaks = [i for i in range(low+1,high) if corr[i]>=corr[i-1] and corr[i]>corr[i+1]]
        strong = [i for i in peaks if corr[i]/corr[0] >= .55]
        if strong:
            lag = strong[0]
            pitches.append(sr/lag)
            periodicities.append(float(corr[lag]/corr[0]))
        spectrum = np.abs(np.fft.rfft(frame*np.hanning(size)))
        if spectrum.sum():
            centroids.append(float(np.dot(np.fft.rfftfreq(size,1/sr),spectrum)/spectrum.sum()))
    total = max(0,1+(len(audio)-size)//hop)
    return {"duration_seconds":len(audio)/sr,"active_frames":active,
            "voiced_frames":len(pitches),"analyzed_frames":total,
            "pitch_median_hz":float(np.median(pitches)) if pitches else None,
            "pitch_iqr_hz":float(np.percentile(pitches,75)-np.percentile(pitches,25)) if pitches else None,
            "periodicity_median":float(np.median(periodicities)) if periodicities else None,
            "spectral_centroid_hz":float(np.median(centroids)) if centroids else None,
            "method":"frame autocorrelation estimates; not formant or breathiness certification"}

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("wav")
    print(json.dumps(analyze(p.parse_args().wav),indent=2,allow_nan=False))
