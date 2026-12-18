"""Generate one narration clip per scene with Sarvam AI (Bulbul) text-to-speech.

Needs api.sarvam.ai allowed in the session's network settings, and EITHER a network secret on the
cloud environment (host api.sarvam.ai, header api-subscription-key, no prefix; the proxy adds the key,
so no key is set in the session) OR the key in the SARVAM_API_KEY environment variable.
Never write the key into files, the skill, memory or the chat.
Usage: python3 sarvam_tts.py lines.json out_dir --speaker VOICE_ID [--model bulbul:v4-flash] [--pace 1.1]
Voices are not shared between models: v4-flash takes persona IDs (e.g. mrunal_mr_narration), v3 takes plain names (e.g. rupali).
lines.json: ["first scene line", "second scene line", ...]
"""
import os, sys, json, base64, argparse, urllib.request
from pathlib import Path

API = "https://api.sarvam.ai/text-to-speech"

def synth(text, speaker, model="bulbul:v4-flash", lang="mr-IN", pace=1.1):
    body = dict(text=text, target_language_code=lang, model=model, speaker=speaker, pace=pace)
    headers = {"Content-Type": "application/json"}
    if os.environ.get("SARVAM_API_KEY"): headers["api-subscription-key"] = os.environ["SARVAM_API_KEY"]
    req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
    return b"".join(base64.b64decode(a) for a in data["audios"])   # WAV bytes

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("lines"); ap.add_argument("out_dir")
    ap.add_argument("--speaker", required=True); ap.add_argument("--model", default="bulbul:v4-flash")
    ap.add_argument("--lang", default="mr-IN"); ap.add_argument("--pace", type=float, default=1.1)
    a = ap.parse_args()
    lines = json.load(open(a.lines)); out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    for i, line in enumerate(lines, 1):
        (out / f"{i}.wav").write_bytes(synth(line, a.speaker, a.model, a.lang, a.pace)); print("wrote", out / f"{i}.wav")
