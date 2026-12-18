"""Fetch the versioned Hand Landmarker model into a local ignored directory."""
import hashlib
import urllib.request
from pathlib import Path

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
DIGEST = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"
target = Path(__file__).resolve().parent.parent / "tmp" / "hand_landmarker.task"
target.parent.mkdir(exist_ok=True)
if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest()!=DIGEST:
    with urllib.request.urlopen(MODEL_URL,timeout=120) as response:
        payload=response.read(10_000_000)
    if hashlib.sha256(payload).hexdigest()!=DIGEST:
        raise ValueError("Model checksum differs. Verify the official asset.")
    target.write_bytes(payload)
print("Verified Hand Landmarker model.")
