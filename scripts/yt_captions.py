# Add a Marathi caption file to a Shetipradhan YouTube video. Same YT_ variables as yt_upload.py; prints no secrets.
# usage: python3 yt_captions.py VIDEO_ID FILE.srt
import json, os, sys, uuid, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yt_upload import access_token
vid, srt = sys.argv[1:3]; b = uuid.uuid4().hex
meta = {"snippet": {"videoId": vid, "language": "mr", "name": "मराठी"}}
body = (f"--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n--{b}\r\nContent-Type: application/octet-stream\r\n\r\n").encode() \
       + open(srt, "rb").read() + f"\r\n--{b}--".encode()
r = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet", data=body, method="POST",
                           headers={"Authorization": "Bearer " + access_token(), "Content-Type": f"multipart/related; boundary={b}"})
try:
    with urllib.request.urlopen(r, timeout=120) as x: print(json.dumps({"captions": "added", "id": json.load(x)["id"]}))
except urllib.error.HTTPError as e: print(json.dumps({"captions": f"failed: HTTP {e.code} {e.read().decode(errors='replace')[:200]}"})); sys.exit(1)
