# Publish the daily reel to Instagram and the Facebook Page with Meta's Graph API (no Windsor, no Claude).
# Credentials from environment variables (GitHub Actions secrets), never stored in the repo:
#   META_PAGE_TOKEN  long-lived Page access token of the Shetipradhan Facebook Page (the Instagram account is linked to it)
#   FB_PAGE_ID       Facebook Page id (104830917603869)
#   IG_USER_ID       Instagram professional account id (17841449673004189)
#   GRAPH_VERSION    optional, e.g. v23.0
# usage: python3 meta_publish.py instagram POST.json VIDEO_URL COVER_URL
#        python3 meta_publish.py facebook  POST.json VIDEO_URL
#        python3 meta_publish.py thumbnail VIDEO_ID COVER.jpg     -> sets the picture as the Facebook video's thumbnail
#   thumbnail also works without META_PAGE_TOKEN when the token is saved as a network secret for graph.facebook.com
#   (the proxy then puts the real token in the Authorization header).
# Prints JSON {"id": ...} on success or {"error": ...} (exit 1).
import os, sys, json, time, uuid, urllib.request, urllib.parse, urllib.error

VER = os.environ.get("GRAPH_VERSION", "v23.0")
G = os.environ.get("GRAPH_URL", "https://graph.facebook.com") + f"/{VER}"   # GRAPH_URL is for tests only

def die(msg):
    print(json.dumps({"error": msg}, ensure_ascii=False)); sys.exit(1)

def env(k):
    v = os.environ.get(k)
    if not v: die(f"missing environment variable {k}")
    return v

def req(method, url, params=None, headers=None, timeout=120):
    data = urllib.parse.urlencode(params).encode() if (params and method == "POST") else None
    if params and method == "GET": url += "?" + urllib.parse.urlencode(params)
    r = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        die(f"HTTP {e.code} on {url.split('?')[0]}: {e.read().decode(errors='replace')[:400]}")

def instagram(pj, video_url, cover_url):
    tok, ig = env("META_PAGE_TOKEN"), env("IG_USER_ID")
    c = req("POST", f"{G}/{ig}/media", dict(media_type="REELS", video_url=video_url, cover_url=cover_url,
                                             caption=pj["instagram"], share_to_feed="true", access_token=tok))
    cid = c["id"]
    for _ in range(60):                       # up to ~10 minutes for Instagram to fetch and process the video
        s = req("GET", f"{G}/{cid}", dict(fields="status_code,status", access_token=tok))
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") in ("ERROR", "EXPIRED"): die(f"Instagram processing failed: {s}")
        time.sleep(10)
    else:
        die("Instagram processing timed out")
    p = req("POST", f"{G}/{ig}/media_publish", dict(creation_id=cid, access_token=tok))
    return {"id": p["id"]}

def facebook(pj, video_url):
    tok, page = env("META_PAGE_TOKEN"), env("FB_PAGE_ID")
    if float(pj.get("duration", 0)) <= 89:    # Reel (Facebook reels allow 3-90 s)
        s = req("POST", f"{G}/{page}/video_reels", dict(upload_phase="start", access_token=tok))
        vid = s["video_id"]
        up = urllib.request.Request(f"https://rupload.facebook.com/video-upload/{VER}/{vid}", data=b"", method="POST",
                                    headers={"Authorization": "OAuth " + tok, "file_url": video_url})
        try:
            with urllib.request.urlopen(up, timeout=300) as r: json.load(r)
        except urllib.error.HTTPError as e:
            die(f"Facebook reel upload failed: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")
        f = req("POST", f"{G}/{page}/video_reels", dict(upload_phase="finish", video_id=vid, video_state="PUBLISHED",
                                                        description=pj["facebook"], access_token=tok))
        if not f.get("success", True): die(f"Facebook reel finish failed: {f}")
        return {"id": vid, "kind": "reel"}
    v = req("POST", f"{G}/{page}/videos", dict(file_url=video_url, title=pj["facebook"].splitlines()[0][:255],
                                               description=pj["facebook"], access_token=tok), timeout=600)
    return {"id": v.get("id"), "kind": "video"}

def thumbnail(video_id, image, tries=6, wait=20):
    if not video_id.isdigit(): die(f"need the numeric Facebook video id, got {video_id}")
    img = open(image, "rb").read()
    if img[:2] != b"\xff\xd8" or len(img) > 10_000_000: die("the thumbnail must be a JPEG of at most 10 MB")
    auth = {"Authorization": "Bearer " + os.environ.get("META_PAGE_TOKEN", "from-network-secret")}
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="is_preferred"\r\n\r\ntrue\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="source"; filename="cover.jpg"\r\nContent-Type: image/jpeg\r\n\r\n').encode() \
           + img + f"\r\n--{b}--\r\n".encode()
    err = ""
    for i in range(tries):                    # a new reel can still be processing: try again for about 2 minutes
        if i: time.sleep(wait)
        r = urllib.request.Request(f"{G}/{video_id}/thumbnails", data=body, method="POST",
                                   headers={**auth, "Content-Type": f"multipart/form-data; boundary={b}"})
        try:
            with urllib.request.urlopen(r, timeout=120) as resp: res = json.load(resp)
            if res.get("success") is False: err = str(res); continue
            t = req("GET", f"{G}/{video_id}/thumbnails", dict(fields="id,is_preferred"), auth).get("data", [])
            return {"id": video_id, "thumbnail": "set", "preferred": any(x.get("is_preferred") for x in t)}
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code} {e.read().decode(errors='replace')[:300]}"
            if e.code in (401, 403, 407) or '"code":190' in err.replace(" ", ""): break   # token or access problem: waiting won't help
        except urllib.error.URLError as e:
            err = f"no connection to Facebook: {e.reason}"
            if "403" in str(e.reason): break
    die(f"thumbnail not set: {err}")

if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "thumbnail":
        print(json.dumps(thumbnail(sys.argv[2], sys.argv[3]))); sys.exit(0)
    if len(sys.argv) < 4: die("usage: meta_publish.py instagram|facebook POST.json VIDEO_URL [COVER_URL]")
    pj = json.load(open(sys.argv[2], encoding="utf-8"))
    out = instagram(pj, sys.argv[3], sys.argv[4]) if sys.argv[1] == "instagram" else facebook(pj, sys.argv[3])
    print(json.dumps(out, ensure_ascii=False))
