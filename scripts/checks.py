# Automatic checks on a finished daily reel, used when no one looks at it before publishing (GitHub Actions).
# usage: python3 checks.py OUT_DIR REPORT_DATE   -> exit 0 if fine, 1 with reasons if not
import sys, os, json, subprocess

out, day = sys.argv[1], sys.argv[2]
errs = []
def need(cond, msg):
    if not cond: errs.append(msg)

pj = os.path.join(out, 'post.json'); video = os.path.join(out, 'video.mp4'); cover = os.path.join(out, 'cover.jpg')
need(os.path.exists(pj), 'post.json missing')
need(os.path.exists(video) and os.path.getsize(video) > 500_000, 'video.mp4 missing or too small')
need(os.path.exists(cover) and os.path.getsize(cover) > 20_000, 'cover.jpg missing or too small')
if os.path.exists(pj):
    d = json.load(open(pj, encoding='utf-8'))
    need(d.get('voice') is True, 'no voice-over (Sarvam failed)')
    need(d.get('date') == day, f"reel date {d.get('date')} is not {day}")
    crops = d.get('crops') or {}
    need(len(crops) >= 3, f'only {len(crops)} crops in the reel')
    need(20 <= float(d.get('duration', 0)) <= 175, f"odd length {d.get('duration')} s")
    for k in ('instagram', 'facebook', 'yt_title', 'yt_description'):
        need(bool(d.get(k)), f'{k} text missing')
    need(len(d.get('instagram', '')) <= 2200, 'Instagram caption over 2,200 characters')
    need('₹' in d.get('instagram', ''), 'caption has no prices')
if os.path.exists(video):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height', '-of', 'json', video],
                       capture_output=True, text=True)
    st = json.loads(r.stdout or '{}').get('streams', [])
    need(any(s.get('codec_type') == 'audio' for s in st), 'video has no audio track')
    need(any(s.get('codec_type') == 'video' and s.get('width') == 1080 and s.get('height') == 1920 for s in st), 'video is not 1080x1920')
if errs:
    print('CHECKS FAILED: ' + '; '.join(errs)); sys.exit(1)
print('checks ok')
