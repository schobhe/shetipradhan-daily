# Upload a video to the Shetipradhan YouTube channel with the YouTube Data API v3 (no Windsor daily limit).
# Credentials come from environment variables set on the cloud environment by Santy (never stored in the repo):
#   YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN   (OAuth client + refresh token with the youtube.upload
#   scope; youtube or youtube.force-ssl is also needed for playlists and thumbnails)
# Network hosts needed: oauth2.googleapis.com, www.googleapis.com
#
# usage:
#   python3 yt_upload.py check                      -> verifies the credentials, prints the channel title
#   python3 yt_upload.py upload META.json           -> uploads; prints JSON {"video_id": ..., "playlist": ..., "thumbnail": ...}
#   python3 yt_upload.py upload-post POST.json VIDEO [THUMB] [PLAYLIST_ID]   -> same, from daily_post.py's post.json
#   python3 yt_upload.py thumbnail VIDEO_ID IMAGE   -> (re)sets a thumbnail, with the vertical Shorts version; prints JSON
#   python3 yt_upload.py describe VIDEO_ID POST.json -> replaces the description of a video that is already up (safe to repeat)
#   Uploading can take up to ~5 minutes more than before, while it waits for YouTube to process a Short: allow 600 s.
# META.json keys: video (local path or https URL), title, description, tags[], category_id ("27"),
#   privacy_status ("public"), made_for_kids (false), playlist_id (optional), thumbnail (optional path or URL)
import os, sys, json, time, mimetypes, tempfile, urllib.request, urllib.parse, urllib.error

TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"

def die(msg, code=1):
    print(json.dumps({"error": msg}, ensure_ascii=False)); sys.exit(code)

def access_token():
    need = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]
    missing = [k for k in need if not os.environ.get(k)]
    if missing: die("missing environment variables: " + ", ".join(missing))
    body = urllib.parse.urlencode(dict(client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                                       refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token")).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=body), timeout=60) as r:
            return json.load(r)["access_token"]
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")
        hint = " (refresh token expired or revoked: if the Google Cloud OAuth app is in Testing mode, tokens expire after 7 days)" if "invalid_grant" in txt else ""
        die(f"token refresh failed: HTTP {e.code} {txt[:300]}{hint}")

def call(method, url, tok, data=None, headers=None, raw=False):
    h = {"Authorization": "Bearer " + tok}; h.update(headers or {})
    if data is not None and not isinstance(data, (bytes, bytearray)) and not hasattr(data, "read"):
        data = json.dumps(data).encode(); h.setdefault("Content-Type", "application/json; charset=UTF-8")
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    with urllib.request.urlopen(req, timeout=600) as r:
        return r if raw else json.load(r)

def local_file(src, suffix):
    if not src.startswith("http"): return src
    fd, p = tempfile.mkstemp(suffix=suffix); os.close(fd)
    urllib.request.urlretrieve(src, p); return p

def upload(meta):
    tok = access_token()
    path = local_file(meta["video"], ".mp4"); size = os.path.getsize(path)
    body = {"snippet": {"title": meta["title"][:100], "description": meta.get("description", "")[:5000],
                        "tags": meta.get("tags", []), "categoryId": str(meta.get("category_id", "27")),
                        "defaultLanguage": "mr", "defaultAudioLanguage": "mr"},
            "status": {"privacyStatus": meta.get("privacy_status", "public"),
                       "selfDeclaredMadeForKids": bool(meta.get("made_for_kids", False))}}
    # resumable session
    start = lambda: call("POST", UPLOAD + "/videos?uploadType=resumable&part=snippet,status", tok, body,
                         {"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}, raw=True)
    try: r = start()
    except urllib.error.HTTPError as e:      # nothing is uploaded yet here; YouTube may count the 5000 limit in bytes: then the short text
        txt = e.read().decode(errors="replace")
        if e.code != 400 or "escription" not in txt or not meta.get("description_short"): die(f"upload refused: HTTP {e.code} {txt[:300]}")
        body["snippet"]["description"] = meta["description_short"]; r = start()
    session = r.headers["Location"]
    vid = None
    for attempt in range(5):
        try:
            with open(path, "rb") as f:
                req = urllib.request.Request(session, data=f, method="PUT",
                                             headers={"Authorization": "Bearer " + tok, "Content-Type": "video/mp4", "Content-Length": str(size)})
                with urllib.request.urlopen(req, timeout=1800) as resp:
                    vid = json.load(resp)["id"]; break
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")
            if e.code in (500, 502, 503, 504) and attempt < 4: time.sleep(5 * (attempt + 1)); continue
            if "uploadLimitExceeded" in txt or "quotaExceeded" in txt: die("YouTube quota/upload limit reached: " + txt[:300])
            die(f"upload failed: HTTP {e.code} {txt[:400]}")
    if not vid: die("upload failed after retries")
    out = {"video_id": vid, "url": "https://youtu.be/" + vid}
    if meta.get("playlist_id"):
        try:
            call("POST", API + "/playlistItems?part=snippet", tok,
                 {"snippet": {"playlistId": meta["playlist_id"], "resourceId": {"kind": "youtube#video", "videoId": vid}}})
            out["playlist"] = "added"
        except urllib.error.HTTPError as e:
            out["playlist"] = f"failed: HTTP {e.code} {e.read().decode(errors='replace')[:200]}"
    if meta.get("thumbnail"):
        out["thumbnail"] = set_thumbnail(tok, vid, meta["thumbnail"])
    print(json.dumps(out, ensure_ascii=False))

def describe(vid, pj):
    tok = access_token()
    try:
        items = call("GET", API + "/videos?part=snippet&id=" + vid, tok).get("items")
        if not items: die("video not found: " + vid)
        old = items[0]["snippet"]; err = ""     # an update replaces the whole snippet: send back everything else as it was
        keep = {k: old[k] for k in ("title", "categoryId", "tags", "defaultLanguage", "defaultAudioLanguage") if k in old}
        for text in (pj["yt_description"][:5000], pj.get("yt_description_short")):
            if not text: continue
            try: call("PUT", API + "/videos?part=snippet", tok, {"id": vid, "snippet": dict(keep, description=text)}); return {"video_id": vid, "description": "updated"}
            except urllib.error.HTTPError as e:
                err = f"HTTP {e.code} {e.read().decode(errors='replace')[:300]}"
                if e.code != 400 or "escription" not in err: break
        die("description not updated: " + err)
    except urllib.error.HTTPError as e: die(f"description not updated: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")

def set_thumbnail(tok, vid, src, wait=240):
    """Set the thumbnail; for a Short, make sure YouTube also has its vertical version.
    A thumbnail set while the video is still processing gets only the landscape sizes, and the Shorts feed and the
    channel's Shorts tab then show no thumbnail (seen 24-26 Dec 2026). So wait for processing (up to `wait` s),
    and if the vertical size (shortsAspectRatio) is missing, set the same picture again."""
    try:
        tp = local_file(src, ".jpg")
        with open(tp, "rb") as f: img = f.read()
        ctype = mimetypes.guess_type(tp)[0] or "image/jpeg"
        def put(): return call("POST", UPLOAD + "/thumbnails/set?videoId=" + vid, tok, img, {"Content-Type": ctype})["items"][0]
        sizes = put()
        if "shortsAspectRatio" in sizes: return "set (vertical)"
        t0 = time.time(); status = ""
        while time.time() - t0 < wait:
            v = call("GET", API + "/videos?part=processingDetails,fileDetails&id=" + vid, tok)["items"][0]
            status = v.get("processingDetails", {}).get("processingStatus", "")
            if status in ("succeeded", "failed", "terminated"): break
            time.sleep(15)
        s = (v.get("fileDetails", {}).get("videoStreams") or [{}])[0]
        if s and s.get("widthPixels", 1) >= s.get("heightPixels", 0): return "set"   # not vertical: not a Short
        sizes = put()
        return "set (vertical)" if "shortsAspectRatio" in sizes else f"set, but no vertical version yet (processing: {status or 'unknown'}); run: yt_upload.py thumbnail {vid} IMAGE"
    except urllib.error.HTTPError as e:
        return f"failed: HTTP {e.code} {e.read().decode(errors='replace')[:200]}"

if __name__ == "__main__":
    if len(sys.argv) < 2: die("usage: yt_upload.py check | upload META.json")
    if sys.argv[1] == "check":
        tok = access_token()
        try:
            d = call("GET", API + "/channels?part=snippet&mine=true", tok)
            print(json.dumps({"ok": True, "channel": [c["snippet"]["title"] for c in d.get("items", [])]}, ensure_ascii=False))
        except urllib.error.HTTPError as e:
            die(f"channel check failed: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")
    elif sys.argv[1] == "upload":
        upload(json.load(open(sys.argv[2], encoding="utf-8")))
    elif sys.argv[1] == "upload-post":   # upload-post POST.json VIDEO [THUMB] [PLAYLIST_ID]  (daily_post.py output)
        pj = json.load(open(sys.argv[2], encoding="utf-8"))
        upload(dict(video=sys.argv[3], title=pj["yt_title"], description=pj["yt_description"], description_short=pj.get("yt_description_short"), tags=pj.get("yt_tags", []),
                    category_id="27", privacy_status="public", made_for_kids=False,
                    thumbnail=sys.argv[4] if len(sys.argv) > 4 else None, playlist_id=sys.argv[5] if len(sys.argv) > 5 else None))
    elif sys.argv[1] == "describe":     # describe VIDEO_ID POST.json
        print(json.dumps(describe(sys.argv[2], json.load(open(sys.argv[3], encoding="utf-8"))), ensure_ascii=False))
    elif sys.argv[1] == "thumbnail":    # thumbnail VIDEO_ID IMAGE
        print(json.dumps({"video_id": sys.argv[2], "thumbnail": set_thumbnail(access_token(), sys.argv[2], sys.argv[3])}, ensure_ascii=False))
    else:
        die("unknown command " + sys.argv[1])
