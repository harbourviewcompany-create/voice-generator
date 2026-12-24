"""Bounded candidate search. Scores acoustic targets, not human naturalness."""
import argparse
import json
from pathlib import Path
from neural.generate import generate
from neural.acoustics import analyze

def compare(text, directory, device="cpu"):
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=False)
    candidates=[]
    for speed in (.88,.94,1.0,1.06):
        path=directory/f"speed-{speed:.2f}.wav"
        receipt=generate(text,speed,path,device)
        metrics=analyze(path)
        pitch=metrics["pitch_median_hz"]
        wpm=len(text.split())*60/metrics["duration_seconds"]
        score=abs(wpm-135)/135 + (abs(pitch-212.5)/212.5 if pitch is not None else 2)
        candidates.append({"file":path.name,"score":score,"wpm":wpm,"acoustics":metrics,"receipt":receipt})
    candidates.sort(key=lambda x:x["score"])
    result={"method":"parameter search, not training","certified":False,"candidates":candidates}
    (directory/"comparison.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--text",required=True)
    p.add_argument("--directory",required=True)
    p.add_argument("--device",choices=["cpu","cuda"],default="cpu")
    a=p.parse_args()
    print(json.dumps(compare(a.text,a.directory,a.device),indent=2))
