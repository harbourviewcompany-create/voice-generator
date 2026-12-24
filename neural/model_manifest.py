"""Discover immutable upstream revision and file digests; not license approval."""
import hashlib
import json
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download

REPO = "hexgrad/Kokoro-82M"
FILES = ("config.json", "kokoro-v1_0.pth", "voices/af_heart.pt", "README.md")

def capture():
    info = HfApi().model_info(REPO)
    revision = info.sha
    if not revision or len(revision) != 40:
        raise RuntimeError("Missing immutable revision")
    files = {}
    for name in FILES:
        path = Path(hf_hub_download(REPO,name,revision=revision))
        with path.open("rb") as stream:
            files[name] = hashlib.file_digest(stream,"sha256").hexdigest()
    card = info.card_data
    return {"repo":REPO,"revision":revision,"sha256":files,
            "declared_license":getattr(card,"license",None),
            "license_reviewed":False,"runtime_enforced":False}

if __name__ == "__main__":
    print(json.dumps(capture(),indent=2))

def verify(manifest):
    import re
    import hmac
    if manifest.get("repo") != REPO or not re.fullmatch(r"[0-9a-f]{40}",manifest.get("revision","")):
        raise ValueError("Invalid model revision")
    if set(manifest.get("sha256",{})) != set(FILES):
        raise ValueError("Incomplete checkpoint manifest")
    paths={}
    for name in FILES:
        expected=manifest["sha256"][name]
        if not re.fullmatch(r"[0-9a-f]{64}",expected):
            raise ValueError("Invalid checkpoint digest")
        path=Path(hf_hub_download(REPO,name,revision=manifest["revision"]))
        with path.open("rb") as stream:
            actual=hashlib.file_digest(stream,"sha256").hexdigest()
        if not hmac.compare_digest(actual,expected):
            raise RuntimeError("Checkpoint integrity failure: "+name)
        paths[name]=path
    return paths
