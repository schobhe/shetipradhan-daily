# Publish the daily reel to Instagram and the Facebook Page with Meta's Graph API (no Windsor, no Claude).
# Credentials from environment variables (GitHub Actions secrets), never stored in the repo:
#   META_PAGE_TOKEN  (or a network secret for graph.facebook.com, see below) long-lived Page access token of the Shetipradhan Facebook Page (the Instagram account is linked to it)
#   FB_PAGE_ID       optional, Facebook Page id (default: Shetipradhan)
#   IG_USER_ID       optional, Instagram account id (default: Shetipradhan)
#   GRAPH_VERSION    optional, e.g. v23.0
# usage: python3 meta_publish.py check                                        -> can the key post to Facebook and Instagram?
#        python3 meta_publish.py instagram POST.json VIDEO_URL COVER_URL
#        python3 meta_publish.py instagram-test POST.json VIDEO_URL COVER_URL -> the same, stops before publishing
#        python3 meta_publish.py facebook  POST.json VIDEO_URL
#        python3 meta_publish.py thumbnail VIDEO_ID COVER.jpg                 -> sets the picture as the Facebook video's thumbnail
# Everything also works without META_PAGE_TOKEN when the token is saved as a network secret for graph.facebook.com
# (the proxy then puts the real token in the Authorization header), so only that one host is used.
# Prints JSON {"id": ...} on success or {"error": ..., "published": "no"|"unknown"} (exit 1).
# "unknown" = the reply to the publish call was lost: look at the profile before posting again, never retry blindly.
import os, sys, json, time, uuid, urllib.request, urllib.parse, urllib.error

VER = os.environ.get("GRAPH_VERSION", "v23.0")
G = os.environ.get("GRAPH_URL", "https://graph.facebook.com") + f"/{VER}"   # GRAPH_URL is for tests only

PAGE = os.environ.get("FB_PAGE_ID") or "104830917603869"
IG = os.environ.get("IG_USER_ID") or "17841449673004189"

def die(msg, published="no"):
    print(json.dumps({"error": msg, "published": published}, ensure_ascii=False)); sys.exit(1)

def auth():
    return {"Authorization": "Bearer " + (os.environ.get("META_PAGE_TOKEN") or "from-network-secret")}

def req(method, url, params=None, headers=None, timeout=120, publishes=False, soft=False):
    data = urllib.parse.urlencode(params).encode() if (params and method == "POST") else None
    if params and method == "GET": url += "?" + urllib.parse.urlencode(params)
    r = urllib.request.Request(url, data=data, method=method, headers=headers or auth())
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        if soft and e.code == 400: return None
        die(f"HTTP {e.code} on {url.split('?')[0]}: {e.read().decode(errors='replace')[:400]}",
            "unknown" if publishes and e.code >= 500 else "no")
    except (OSError, ValueError) as e:        # no connection, timeout or an unreadable reply
        die(f"no usable reply from {url.split('?')[0]}: {e}", "unknown" if publishes else "no")

def check():
    me = req("GET", f"{G}/me", dict(fields="id,name"))
    if me.get("id") != PAGE: die(f"the key belongs to {me.get('name')}, not to the Shetipradhan Page")
    ig = req("GET", f"{G}/{PAGE}", dict(fields="instagram_business_account")).get("instagram_business_account") or {}
    if ig.get("id") != IG: die("the key has no access to the Shetipradhan Instagram account (old Facebook-only key?)")
    req("GET", f"{G}/{IG}/content_publishing_limit", dict(fields="quota_usage"))
    return {"facebook": "ok", "instagram": "ok"}

def instagram(pj, video_url, cover_url, publish=True):
    c = req("POST", f"{G}/{IG}/media", dict(media_type="REELS", video_url=video_url, cover_url=cover_url,
                                             caption=pj["instagram"], share_to_feed="true",
                                             is_ai_generated="true" if pj.get("voice", True) else "false"))
    cid = c["id"]
    for _ in range(54):                       # up to ~9 minutes for Instagram to fetch and process the video
        s = req("GET", f"{G}/{cid}", dict(fields="status_code,status"))
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") in ("ERROR", "EXPIRED"): die(f"Instagram processing failed: {s}")
        time.sleep(float(os.environ.get("GRAPH_WAIT", "10")))
    else:
        die("Instagram processing timed out")
    if not publish: return {"test": "accepted by Instagram, nothing published"}
    p = req("POST", f"{G}/{IG}/media_publish", dict(creation_id=cid), publishes=True)
    print(json.dumps({"id": p["id"], "link": link(p["id"])})); sys.exit(0)

def link(mid):                                # the post is already up here: a failed look-up must not look like a failed post
    try:
        q = urllib.request.Request(f"{G}/{mid}?fields=permalink", headers=auth())
        with urllib.request.urlopen(q, timeout=60) as r: return json.load(r).get("permalink")
    except (OSError, ValueError): return None

def facebook(pj, video_url):                  # one call for every length; Facebook shows vertical videos as reels
    def post(text, soft=False): return req("POST", f"{G}/{PAGE}/videos", dict(file_url=video_url, title=(pj.get("title") or pj["facebook"].splitlines()[0])[:255],
                                               description=text, published="true"), timeout=500, publishes=True, soft=soft)
    short = pj.get("facebook_short")          # region reels: a very long price list; if Facebook refuses it (HTTP 400, nothing posted), the short one
    v = post(pj["facebook"], soft=bool(short)) or post(short)
    if not v.get("id"): die(f"Facebook gave no video id: {v}", "unknown")
    return {"id": v["id"], "link": f"https://www.facebook.com/reel/{v['id']}/"}

def thumbnail(video_id, image, tries=6, wait=20):
    if not video_id.isdigit(): die(f"need the numeric Facebook video id, got {video_id}")
    img = open(image, "rb").read()
    if img[:2] != b"\xff\xd8" or len(img) > 10_000_000: die("the thumbnail must be a JPEG of at most 10 MB")
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="is_preferred"\r\n\r\ntrue\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="source"; filename="cover.jpg"\r\nContent-Type: image/jpeg\r\n\r\n').encode() \
           + img + f"\r\n--{b}--\r\n".encode()
    err = ""
    for i in range(tries):                    # a new reel can still be processing: try again for about 2 minutes
        if i: time.sleep(wait)
        r = urllib.request.Request(f"{G}/{video_id}/thumbnails", data=body, method="POST",
                                   headers={**auth(), "Content-Type": f"multipart/form-data; boundary={b}"})
        try:
            with urllib.request.urlopen(r, timeout=120) as resp: res = json.load(resp)
            if res.get("success") is False: err = str(res); continue
            t = req("GET", f"{G}/{video_id}/thumbnails", dict(fields="id,is_preferred")).get("data", [])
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
    if sys.argv[1:] == ["check"]:
        print(json.dumps(check())); sys.exit(0)
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if {"instagram": 5, "instagram-test": 5, "facebook": 4}.get(cmd) != len(sys.argv):
        die("usage: meta_publish.py check | instagram[-test] POST.json VIDEO_URL COVER_URL | facebook POST.json VIDEO_URL | thumbnail VIDEO_ID COVER.jpg")
    pj = json.load(open(sys.argv[2], encoding="utf-8"))
    out = facebook(pj, sys.argv[3]) if cmd == "facebook" else instagram(pj, sys.argv[3], sys.argv[4], cmd == "instagram")
    print(json.dumps(out, ensure_ascii=False))
