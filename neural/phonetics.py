"""Praat-based acoustic estimates. Not a perceptual breathiness score."""
import numpy as np
import parselmouth

def measure(path):
    sound = parselmouth.Sound(str(path))
    pitch = sound.to_pitch(pitch_floor=75,pitch_ceiling=400)
    formants = sound.to_formant_burg(maximum_formant=5500)
    harmonicity = sound.to_harmonicity_cc(minimum_pitch=75)
    times = pitch.xs()[pitch.selected_array["frequency"] > 0]
    def summary(values):
        a = np.asarray(values,dtype=float)
        a = a[np.isfinite(a)]
        return {"median":float(np.median(a)),"count":int(a.size)} if a.size else {"median":None,"count":0}
    return {"formants_hz":{f"F{i}":summary([formants.get_value_at_time(i,t) for t in times]) for i in range(1,4)},
            "harmonics_to_noise_db":summary(harmonicity.values[harmonicity.values > -100]),
            "voiced_frames":int(len(times)),
            "breathiness_status":"HNR proxy only; perceptual validation required"}
