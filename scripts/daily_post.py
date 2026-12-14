# Shetipradhan daily price post: prices.csv -> video.mp4 (9:16, ~15 s, music), cover.jpg, captions.
# usage: python3 daily_post.py <prices.csv> <out_dir> <skill_dir>
import csv, sys, os, json, glob, subprocess, datetime
from PIL import Image, ImageDraw, ImageFont

PRICES, OUT, SKILL = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
FB = os.path.join(SKILL, 'assets', 'Mukta-Bold.ttf'); FX = os.path.join(SKILL, 'assets', 'Mukta-ExtraBold.ttf')
LOGO = Image.open(os.path.join(SKILL, 'assets', 'logo.png')).convert('RGBA')
MSP_SOY = 5708  # सोयाबीन हमीभाव 2026-27
W, H, FPS = 1080, 1920, 30
BG, BG2, GOLD, WHITE, MUTED = (20, 58, 28), (31, 84, 40), (247, 196, 38), (255, 255, 255), (198, 222, 196)
UP, DOWN, ONION = (120, 220, 120), (255, 120, 110), (214, 92, 140)
MONTHS = ['जानेवारी','फेब्रुवारी','मार्च','एप्रिल','मे','जून','जुलै','ऑगस्ट','सप्टेंबर','ऑक्टोबर','नोव्हेंबर','डिसेंबर']
DEV = str.maketrans('0123456789', '०१२३४५६७८९')
def dev(s): return str(s).translate(DEV)
def inr(v):
    s = str(int(v));  head, tail = s[:-3], s[-3:]
    while len(head) > 2: tail = head[-2:] + ',' + tail; head = head[:-2]
    return (head + ',' + tail) if head else tail
def mrdate(iso):
    y, m, d = map(int, iso.split('-')); return f'{d} {MONTHS[m-1]} {y}'
_fc = {}
def F(size, bold=False):
    k = (size, bold)
    if k not in _fc: _fc[k] = ImageFont.truetype(FX if bold else FB, size, layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]

# ---------- data ----------
rows = [r for r in csv.DictReader(open(PRICES, encoding='utf-8')) if r['modal']]
latest_date = max(r['date'] for r in rows)
def latest(crop):
    by = {}
    for r in rows:
        if r['crop'] == crop: by.setdefault(r['market'], []).append(r)
    out = []
    for m, rs in by.items():
        rs.sort(key=lambda r: r['date']); cur = rs[-1]
        if cur['date'] != latest_date: continue   # only markets that traded on the latest day
        prev = rs[-2] if len(rs) > 1 else None
        modal = int(cur['modal']); pct = round((modal - int(prev['modal'])) / int(prev['modal']) * 100, 1) if prev else None
        out.append(dict(market=m, variety=cur['variety'], modal=modal, arrival=int(cur['arrival'] or 0), pct=pct))
    return sorted(out, key=lambda r: -r['arrival'])
onion, soy = latest('onion'), latest('soybean')
if not onion and not soy: sys.exit('no markets traded on the latest date')
DATE = mrdate(latest_date)

# ---------- drawing ----------
def base():
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    for y in range(H): d.line([(0, y), (W, y)], fill=tuple(int(BG[i] + (BG2[i] - BG[i]) * y / H) for i in range(3)))
    lg = LOGO.resize((120, 120)); im.paste(lg, (60, 190), lg)
    d.text((200, 205), 'शेतीप्रधान', font=F(44, True), fill=GOLD)
    d.text((200, 258), 'रोजचे बाजारभाव', font=F(30), fill=MUTED)
    return im
def ctext(d, y, s, font, fill):
    w = d.textlength(s, font=font); d.text(((W - w) / 2, y), s, font=font, fill=fill)
def tri(d, x, y, up, col, s=22):
    d.polygon([(x, y + s), (x + s, y + s), (x + s / 2, y)] if up else [(x, y), (x + s, y), (x + s / 2, y + s)], fill=col)
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def crop_card(t, title, items, accent, note=None):
    im = base(); d = ImageDraw.Draw(im)
    a = ease(t / 0.5)
    d.text((60, 360 - 30 * (1 - a)), title, font=F(84, True), fill=accent)
    d.text((60, 470), f'{dev(DATE)} · सरासरी भाव ₹/क्विंटल', font=F(34), fill=MUTED)
    y0 = 560; rowh = 118
    for i, r in enumerate(items[:6]):
        p = ease((t - 0.35 - i * 0.18) / 0.45)
        if p <= 0: continue
        y = y0 + i * rowh; x = 60 - 60 * (1 - p)
        layer = Image.new('RGBA', (W, rowh), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        ld.rounded_rectangle([0, 6, 960, rowh - 10], 22, fill=(255, 255, 255, 22))
        ld.text((30, 14), r['market'], font=F(44, True), fill=WHITE)
        v = r['variety'] if r['variety'] != '---' else ''
        if v: ld.text((30, 66), v, font=F(28), fill=MUTED)
        price = '₹' + dev(inr(r['modal'])); pw = ld.textlength(price, font=F(52, True))
        ld.text((700 - pw, 22), price, font=F(52, True), fill=GOLD)
        if r['pct'] is None or r['pct'] == 0:
            ld.text((740, 32), '—' if r['pct'] is None else '०%', font=F(36), fill=MUTED)
        else:
            col = UP if r['pct'] > 0 else DOWN
            tri(ld, 735, 42, r['pct'] > 0, col)
            ld.text((768, 28), dev(f"{abs(r['pct']):g}") + '%', font=F(38, True), fill=col)
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * p)))
        im.paste(layer, (int(x), y), layer)
    if note and t > 1.6:
        p = ease((t - 1.6) / 0.5); col = tuple(int(MUTED[i] * p + BG2[i] * (1 - p)) for i in range(3))
        d.text((60, y0 + min(6, len(items)) * rowh + 16), note, font=F(34), fill=col)
    d.text((60, 1590), 'बदल: मागील बाजार दिवसाच्या तुलनेत', font=F(28), fill=MUTED)
    d.text((60, 1630), 'स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (MSAMB)', font=F(28), fill=MUTED)
    return im

def intro(t):
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    for y in range(H): d.line([(0, y), (W, y)], fill=tuple(int(BG[i] + (BG2[i] - BG[i]) * y / H) for i in range(3)))
    s = int(340 + 40 * ease(t / 0.8)); lg = LOGO.resize((s, s)); im.paste(lg, ((W - s) // 2, 330), lg)
    a = ease((t - 0.3) / 0.6)
    ctext(d, 760 + 30 * (1 - a), 'बाजारभाव', F(110, True), tuple(int(GOLD[i] * a + BG[i] * (1 - a)) for i in range(3)))
    ctext(d, 900, 'कांदा व सोयाबीन', F(64, True), WHITE)
    ctext(d, 1000, dev(DATE), F(44), MUTED)
    return im

def outro(t):
    im = base(); d = ImageDraw.Draw(im)
    ctext(d, 620, 'विक्रीपूर्वी आपल्या बाजार', F(52, True), WHITE)
    ctext(d, 690, 'समितीत भाव तपासा', F(52, True), WHITE)
    ctext(d, 840, 'तुमच्या बाजारात आज भाव किती?', F(46), MUTED)
    ctext(d, 905, 'कमेंट करा', F(46), MUTED)
    a = ease((t - 0.3) / 0.5)
    ctext(d, 1080, 'रोज सकाळी भावासाठी', F(56, True), tuple(int(GOLD[i] * a + BG[i] * (1 - a)) for i in range(3)))
    ctext(d, 1150, 'फॉलो करा @shetipradhan', F(56, True), tuple(int(GOLD[i] * a + BG[i] * (1 - a)) for i in range(3)))
    return im

lat = next((r for r in soy if r['market'] == 'लातूर'), soy[0] if soy else None)
soy_note = f"हमीभाव ₹{dev(inr(MSP_SOY))} (२०२६-२७)" if soy else None
scenes = [('intro', 2.6, intro)]
if onion: scenes.append(('onion', 5.2, lambda t: crop_card(t, 'कांदा', onion, ONION)))
if soy: scenes.append(('soy', 5.2, lambda t: crop_card(t, 'सोयाबीन', soy, GOLD, soy_note)))
scenes.append(('outro', 2.8, outro))

# ---------- render ----------
frames = os.path.join(OUT, 'frames'); os.makedirs(frames, exist_ok=True)
for f in glob.glob(os.path.join(frames, '*.png')): os.remove(f)
n = 0; starts = []; tt = 0.0
for name, dur, fn in scenes:
    starts.append(tt); tt += dur
    for k in range(int(dur * FPS)):
        fn(k / FPS).save(os.path.join(frames, f'{n:05d}.png')); n += 1
total = n / FPS
import audio
moods = {'intro': 'intro', 'onion': 'groove', 'soy': 'groove', 'outro': 'bright'}
audio.make_music({'starts': starts, 'total': total, 'body': total - 0.8, 'moods': [moods[s[0]] for s in scenes]}, os.path.join(OUT, 'music.wav'), bpm=96)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(frames, '%05d.png'),
                '-i', os.path.join(OUT, 'music.wav'), '-af', f'afade=t=in:d=0.5,afade=t=out:st={total-1.2:.2f}:d=1.2,loudnorm=I=-16',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart',
                os.path.join(OUT, 'video.mp4')], check=True)

# cover: onion card fully drawn (or soybean)
(crop_card(3.0, 'कांदा', onion, ONION) if onion else crop_card(3.0, 'सोयाबीन', soy, GOLD, soy_note)).save(os.path.join(OUT, 'cover.jpg'), quality=90)

# ---------- captions ----------
def line(r, msp=False):
    ch = '' if r['pct'] in (None, 0) else (f" (▲{abs(r['pct']):g}%)" if r['pct'] > 0 else f" (▼{abs(r['pct']):g}%)")
    return f"• {r['market']}: ₹{inr(r['modal'])}{ch}"
parts = [f"🧅 कांदा व सोयाबीन बाजारभाव | {DATE}", ""]
if onion:
    las = next((r for r in onion if r['market'] == 'लासलगाव'), None)
    parts += ["कांदा (सरासरी भाव, ₹/क्विंटल):"] + [line(r) for r in onion]
    parts.append("")
if soy:
    parts += ["सोयाबीन (सरासरी भाव, ₹/क्विंटल):"] + [line(r) for r in soy]
    if lat: parts.append(f"लातूरचा भाव हमीभावापेक्षा (₹{inr(MSP_SOY)}) {abs(round((lat['modal']-MSP_SOY)/MSP_SOY*100))}% {'जास्त' if lat['modal']>=MSP_SOY else 'कमी'}.")
    parts.append("")
parts += ["(कंसात: मागील बाजार दिवसाच्या तुलनेत बदल)", "विक्रीपूर्वी आपल्या बाजार समितीत भाव तपासा.", "",
          "👇 तुमच्या बाजारात आज भाव किती? कमेंट करा.", "रोज सकाळी बाजारभावासाठी फॉलो करा @shetipradhan", "",
          "स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (msamb.com)", ""]
ig_tags = "#शेतीप्रधान #बाजारभाव #कांदाभाव #सोयाबीनभाव #कांदा #सोयाबीन #लासलगाव #लातूर #महाराष्ट्र #शेतकरी #मंडीभाव #onionprice #soybeanprice #mandibhav #maharashtra"
ig = "\n".join(parts) + ig_tags
fb = ig.replace("फॉलो करा @shetipradhan", "पेज फॉलो करा!").replace(ig_tags, "#शेतीप्रधान #बाजारभाव #कांदाभाव #सोयाबीनभाव #महाराष्ट्र #शेतकरी #onionprice #soybeanprice")
las = next((r for r in onion if r['market'] == 'लासलगाव'), None)
yt_title = f"कांदा व सोयाबीन बाजारभाव {DATE}" + (f" | लासलगाव ₹{inr(las['modal'])}" if las else "") + " #Shorts"
yt_desc = ig.replace("फॉलो करा @shetipradhan", "चॅनेल सबस्क्राइब करा!")
json.dump(dict(date=latest_date, instagram=ig, facebook=fb, yt_title=yt_title[:100], yt_description=yt_desc[:4900],
               yt_tags=["शेतीप्रधान","बाजारभाव","कांदा भाव","सोयाबीन भाव","लासलगाव","लातूर","onion price today","soybean price today","mandi bhav","maharashtra"],
               duration=round(total, 2)), open(os.path.join(OUT, 'post.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', latest_date, f'{total:.1f}s', len(onion), len(soy))
