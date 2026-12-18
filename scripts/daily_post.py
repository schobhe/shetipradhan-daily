# Shetipradhan daily price reel: prices.csv -> video.mp4 (1080x1920, 30 fps, voice + music), cover.jpg, captions.
# usage: python3 daily_post.py <prices.csv> <out_dir> <skill_dir> [--report-date YYYY-MM-DD] [--voice VOICE_ID | --no-voice]
# Voice: Sarvam bulbul:v4-flash through the skill's sarvam_tts.py (needs api.sarvam.ai and a key on the environment).
# If the voice fails, the reel is made with music only and post.json says voice=false.
import csv, sys, os, json, glob, subprocess, datetime, argparse, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('prices'); ap.add_argument('out'); ap.add_argument('skill')
ap.add_argument('--report-date', default=None, help='last market day to report (default: today in India; the job runs in the evening)')
ap.add_argument('--voice', default='ritu_mr_narration'); ap.add_argument('--no-voice', action='store_true')
A = ap.parse_args()
OUT, SKILL = A.out, A.skill
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
FB = os.path.join(SKILL, 'assets', 'Mukta-Bold.ttf'); FX = os.path.join(SKILL, 'assets', 'Mukta-ExtraBold.ttf')
LOGO = Image.open(os.path.join(SKILL, 'assets', 'logo.png')).convert('RGBA')
W, H, FPS = 1080, 1920, 30
BG, BG2 = (16, 48, 24), (30, 86, 40)
GOLD, WHITE, MUTED = (247, 196, 38), (255, 255, 255), (196, 222, 194)
UP, DOWN = (110, 226, 130), (255, 122, 108)
# crop: (Marathi name, accent colour, MSP or None, MSP note)  — MSPs: kharif 2026-27 (CCEA, 13 May 2026)
CROPS = {
    'onion':   ('कांदा',   (232, 96, 150), None, None),
    'soybean': ('सोयाबीन', (247, 196, 38), 5708, None),
    'cotton':  ('कापूस',   (150, 210, 255), 8267, 'मध्यम धागा'),
    'tur':     ('तूर',     (255, 150, 60), 8450, None),
}
MONTHS = ['जानेवारी','फेब्रुवारी','मार्च','एप्रिल','मे','जून','जुलै','ऑगस्ट','सप्टेंबर','ऑक्टोबर','नोव्हेंबर','डिसेंबर']
DEV = str.maketrans('0123456789', '०१२३४५६७८९')
def dev(s): return str(s).translate(DEV)
def inr(v):
    s = str(int(v)); head, tail = s[:-3], s[-3:]
    while len(head) > 2: tail = head[-2:] + ',' + tail; head = head[:-2]
    return (head + ',' + tail) if head else tail
def mrdate(iso): y, m, d = map(int, iso.split('-')); return f'{d} {MONTHS[m-1]} {y}'
def mrday(iso): y, m, d = map(int, iso.split('-')); return f'{d} {MONTHS[m-1]}'
_fc = {}
def F(size, bold=False):
    k = (size, bold)
    if k not in _fc: _fc[k] = ImageFont.truetype(FX if bold else FB, size, layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def mix(c1, c2, a): return tuple(int(c1[i] * a + c2[i] * (1 - a)) for i in range(3))

# ---------------- data ----------------
ist_today = (datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=5, minutes=30)).date()
REPORT = A.report_date or ist_today.isoformat()
rows = [r for r in csv.DictReader(open(A.prices, encoding='utf-8')) if r['modal'] and r['date'] <= REPORT]
def crop_report(crop):
    rs = [r for r in rows if r['crop'] == crop]
    if not rs: return None
    by_date = {}
    for r in rs: by_date.setdefault(r['date'], []).append(r)
    dates = sorted(by_date)
    day = next((d for d in reversed(dates) if len(by_date[d]) >= 3), dates[-1])   # latest day with >= 3 markets
    hist = {}
    for r in rs:
        if r['date'] <= day: hist.setdefault(r['market'], []).append(r)
    items = []
    for m, h in hist.items():
        h.sort(key=lambda r: r['date']); cur = h[-1]
        if cur['date'] != day: continue
        prev = h[-2] if len(h) > 1 else None
        modal = int(cur['modal'])
        pct = round((modal - int(prev['modal'])) / int(prev['modal']) * 100, 1) if prev else None
        items.append(dict(market=m, variety=cur['variety'], modal=modal, arrival=int(cur['arrival'] or 0), pct=pct,
                          spark=[int(x['modal']) for x in h[-7:]]))
    items.sort(key=lambda r: -r['arrival'])
    return dict(crop=crop, day=day, items=items[:6])
REP = [c for c in (crop_report(k) for k in CROPS) if c and c['items']]
if not REP: sys.exit('no prices on or before ' + REPORT)
POST_DATE = max(c['day'] for c in REP)

# ---------------- narration ----------------
def pct_words(p):
    if p is None or abs(p) < 0.5: return 'कालच्या इतकाच'
    return f"{'वाढ' if p > 0 else 'घट'} {abs(round(p)):d} टक्के"
def crop_line(c):
    name, _, msp, _n = CROPS[c['crop']]
    top = c['items'][0]
    s = f"{name}: {top['market']} बाजारात {top['modal']} रुपये"
    if top['pct'] is not None and abs(top['pct']) >= 0.5:
        s += f", {'वाढ' if top['pct'] > 0 else 'घट'} {abs(round(top['pct']))} टक्के"
    s += '.'
    if msp: s += f" हमीभावापेक्षा {'जास्त' if top['modal'] >= msp else 'कमी'}."
    return s
LINES = [f"शेतीप्रधान बाजारभाव, {mrday(POST_DATE)}."] + [crop_line(c) for c in REP] + \
        ["विक्रीपूर्वी बाजार समितीत भाव तपासा. रोज भावासाठी फॉलो करा!"]
clips = []
VOICE = False
if not A.no_voice:
    try:
        from sarvam_tts import synth
        vdir = os.path.join(OUT, 'voice'); os.makedirs(vdir, exist_ok=True)
        for i, line in enumerate(LINES):
            p = os.path.join(vdir, f'{i}.wav'); open(p, 'wb').write(synth(line, A.voice, pace=1.08))
            w = wave.open(p); clips.append((p, w.getnframes() / w.getframerate())); w.close()
        VOICE = True
    except Exception as e:
        print('voice unavailable, music only:', e, file=sys.stderr); clips = []

# ---------------- drawing ----------------
BGIMG = Image.new('RGB', (W, H)); _d = ImageDraw.Draw(BGIMG)
for y in range(H): _d.line([(0, y), (W, y)], fill=mix(BG2, BG, y / H))
glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse([-300, -500, W + 300, 700], fill=60)
BGIMG = Image.composite(Image.new('RGB', (W, H), (60, 120, 60)), BGIMG, glow.filter(ImageFilter.GaussianBlur(160)))
LOGO_S = LOGO.resize((124, 124), Image.LANCZOS)
def base(progress):
    im = BGIMG.copy(); d = ImageDraw.Draw(im)
    im.paste(LOGO_S, (60, 188), LOGO_S)
    d.text((200, 196), 'शेतीप्रधान', font=F(50, True), fill=GOLD)
    d.text((200, 256), 'रोजचे बाजारभाव', font=F(32), fill=MUTED)
    d.rounded_rectangle([60, 176, 1020, 182], 3, fill=(255, 255, 255, 40))
    d.rounded_rectangle([60, 176, 60 + int(960 * progress), 182], 3, fill=GOLD)
    return im, d
def ctext(d, y, s, font, fill):
    d.text(((W - d.textlength(s, font=font)) / 2, y), s, font=font, fill=fill)
def tri(d, x, y, up, col, s=24):
    d.polygon([(x, y + s), (x + s, y + s), (x + s / 2, y)] if up else [(x, y), (x + s, y), (x + s / 2, y + s)], fill=col)
def spark(d, x, y, w, h, vals, col):
    if len(vals) < 2: return
    lo, hi = min(vals), max(vals); rng = (hi - lo) or 1
    pts = [(x + i * w / (len(vals) - 1), y + h - (v - lo) / rng * h) for i, v in enumerate(vals)]
    d.line(pts, fill=col, width=4, joint='curve'); d.ellipse([pts[-1][0] - 6, pts[-1][1] - 6, pts[-1][0] + 6, pts[-1][1] + 6], fill=col)

def scene_crop(c, dur):
    name, accent, msp, note = CROPS[c['crop']]
    def fr(t, prog):
        im, d = base(prog)
        a = ease(t / 0.45)
        d.text((60, 330 - 40 * (1 - a)), name, font=F(110, True), fill=mix(accent, BG, a))
        d.text((60, 470), dev(mrdate(c['day'])), font=F(42, True), fill=WHITE)
        d.text((60 + d.textlength(dev(mrdate(c['day'])), font=F(42, True)) + 20, 478), "· सरासरी भाव ₹/क्विंटल", font=F(34), fill=MUTED)
        y0, rh = 560, 150
        stagger = min(0.22, (dur * 0.45) / max(1, len(c['items'])))
        for i, r in enumerate(c['items']):
            p = ease((t - 0.3 - i * stagger) / 0.4)
            if p <= 0: continue
            layer = Image.new('RGBA', (960, rh), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
            ld.rounded_rectangle([0, 8, 960, rh - 8], 26, fill=(255, 255, 255, 26))
            ld.rounded_rectangle([0, 8, 10, rh - 8], 5, fill=accent + (255,))
            ld.text((34, 20), r['market'], font=F(54, True), fill=WHITE)
            v = r['variety'] if r['variety'] != '---' else ''
            if v: ld.text((34, 88), v[:22], font=F(30), fill=MUTED)
            spark(ld, 400, 42, 120, 62, r['spark'], accent + (255,))
            price = '₹' + dev(inr(r['modal'])); pw = ld.textlength(price, font=F(64, True))
            ld.text((790 - pw, 32), price, font=F(64, True), fill=GOLD)
            if r['pct'] is None or abs(r['pct']) < 0.05:
                ld.text((818, 44), '—' if r['pct'] is None else '०%', font=F(38), fill=MUTED)
            else:
                col = UP if r['pct'] > 0 else DOWN
                tri(ld, 812, 58, r['pct'] > 0, col)
                ld.text((844, 42), dev(f"{abs(r['pct']):g}") + '%', font=F(38, True), fill=col)
            layer.putalpha(layer.getchannel('A').point(lambda q: int(q * p)))
            im.paste(layer, (60 + int(80 * (1 - p)), y0 + i * rh), layer)
        if msp:
            p = ease((t - 0.9) / 0.5)
            if p > 0:
                top = c['items'][0]['modal']; diff = round((top - msp) / msp * 100)
                yb = y0 + len(c['items']) * rh + 18
                d.rounded_rectangle([60, yb, 1020, yb + 92], 26, fill=mix((255, 255, 255), BG, 0.10 * p))
                lab = f"हमीभाव ₹{dev(inr(msp))}" + (f" ({note})" if note else '')
                d.text((92, yb + 20), lab, font=F(38, True), fill=mix(WHITE, BG, p))
                tag = f"{c['items'][0]['market']}: {dev(abs(diff))}% {'जास्त' if diff >= 0 else 'कमी'}"
                tw = d.textlength(tag, font=F(36, True))
                d.text((988 - tw, yb + 22), tag, font=F(36, True), fill=mix(UP if diff >= 0 else DOWN, BG, p))
        d.text((60, 1600), 'बदल: मागील बाजार दिवसाच्या तुलनेत · रेषा: ७ दिवसांचा कल', font=F(28), fill=MUTED)
        d.text((60, 1640), 'स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (MSAMB)', font=F(28), fill=MUTED)
        return im
    return fr

def scene_intro(dur):
    def fr(t, prog):
        im, d = BGIMG.copy(), None; d = ImageDraw.Draw(im)
        s = int(380 + 40 * ease(t / 0.9)); lg = LOGO.resize((s, s), Image.LANCZOS); im.paste(lg, ((W - s) // 2, 300), lg)
        a = ease((t - 0.15) / 0.5)
        ds = dev(mrdate(POST_DATE)); fd = F(72, True); w = d.textlength(ds, font=fd)
        d.rounded_rectangle([(W - w) / 2 - 36, 735, (W + w) / 2 + 36, 845], 30, fill=mix(GOLD, BG, a))
        ctext(d, 745, ds, fd, mix(BG, GOLD, a) if a > 0.5 else mix(GOLD, BG, a))
        b = ease((t - 0.4) / 0.5)
        ctext(d, 880 + 40 * (1 - b), 'बाजारभाव', F(130, True), mix(GOLD, BG, b))
        c2 = ease((t - 0.65) / 0.5)
        ctext(d, 1060, ' · '.join(CROPS[c['crop']][0] for c in REP), F(58, True), mix(WHITE, BG, c2))
        return im
    return fr

def scene_outro(dur):
    def fr(t, prog):
        im, d = base(1.0)
        a = ease(t / 0.5)
        ctext(d, 640, 'विक्रीपूर्वी आपल्या बाजार', F(58, True), mix(WHITE, BG, a))
        ctext(d, 715, 'समितीत भाव तपासा', F(58, True), mix(WHITE, BG, a))
        ctext(d, 860, 'तुमच्या बाजारात भाव किती? कमेंट करा', F(44), mix(MUTED, BG, a))
        b = ease((t - 0.5) / 0.5)
        ctext(d, 1030, 'रोजच्या बाजारभावासाठी', F(62, True), mix(GOLD, BG, b))
        ctext(d, 1110, 'फॉलो करा @shetipradhan', F(62, True), mix(GOLD, BG, b))
        if VOICE: ctext(d, 1700, 'आवाज: AI (Sarvam)', F(26), MUTED)
        return im
    return fr

# scene durations: voice clip + breathing room, or fixed
def dur_for(i, default):
    return max(default, clips[i][1] + 0.7) if clips else default
scenes = [('intro', dur_for(0, 2.6), None)]
for i, c in enumerate(REP, 1): scenes.append(('crop', dur_for(i, 5.0), c))
scenes.append(('outro', dur_for(len(REP) + 1, 3.0), None))

frames = os.path.join(OUT, 'frames'); os.makedirs(frames, exist_ok=True)
for f in glob.glob(os.path.join(frames, '*.png')): os.remove(f)
total = sum(s[1] for s in scenes); n = 0; t0 = 0.0; starts = []
for kind, dur, c in scenes:
    starts.append(t0)
    fn = scene_intro(dur) if kind == 'intro' else scene_outro(dur) if kind == 'outro' else scene_crop(c, dur)
    for k in range(int(round(dur * FPS))):
        fn(k / FPS, (t0 + k / FPS) / total).save(os.path.join(frames, f'{n:05d}.png'), compress_level=1); n += 1
    t0 += dur
total = n / FPS

# ---------------- audio ----------------
import audio, numpy as np
from scipy.io import wavfile
moods = ['intro'] + ['groove'] * len(REP) + ['bright']
mpath = os.path.join(OUT, 'music.wav')
audio.make_music({'starts': starts, 'total': total, 'body': total - 0.8, 'moods': moods}, mpath, bpm=96)
mix_in = ['-i', mpath]
if clips:
    SR = 44100; vt = np.zeros(int(total * SR) + SR)
    for (p, ln), st in zip(clips, starts):
        tmp = p + '.44k.wav'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', p, '-ar', str(SR), '-ac', '1', tmp], check=True)
        sr, x = wavfile.read(tmp); x = x.astype(np.float32) / 32768.0
        j = int((st + 0.35) * SR); vt[j:j + len(x)] += x[:len(vt) - j]
    vpath = os.path.join(OUT, 'voice.wav'); wavfile.write(vpath, SR, (np.clip(vt, -1, 1) * 32767).astype(np.int16))
    mix_in += ['-i', vpath]
    af = (f'[1:a]volume=0.35,afade=t=in:d=0.5,afade=t=out:st={total-1.2:.2f}:d=1.2[m];'
          f'[2:a]aformat=channel_layouts=stereo,volume=1.6[v];[v]asplit[v1][v2];'
          f'[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];'
          f'[md][v2]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]')
else:
    af = f'[1:a]afade=t=in:d=0.5,afade=t=out:st={total-1.2:.2f}:d=1.2,loudnorm=I=-14:TP=-1.5[a]'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(frames, '%05d.png'), *mix_in,
                '-filter_complex', af, '-map', '0:v', '-map', '[a]',
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', str(FPS),
                '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart',
                os.path.join(OUT, 'video.mp4')], check=True)
for f in glob.glob(os.path.join(frames, '*.png')): os.remove(f)

# cover: first crop card fully drawn
scene_crop(REP[0], 6.0)(5.0, 0.3).convert('RGB').save(os.path.join(OUT, 'cover.jpg'), quality=92)

# ---------------- captions ----------------
EMO = {'onion': '🧅', 'soybean': '🫘', 'cotton': '☁️', 'tur': '🌾'}
def line(r):
    ch = '' if r['pct'] is None or abs(r['pct']) < 0.05 else (f" (▲{abs(r['pct']):g}%)" if r['pct'] > 0 else f" (▼{abs(r['pct']):g}%)")
    return f"• {r['market']}: ₹{inr(r['modal'])}{ch}"
parts = [f"📅 {mrdate(POST_DATE)} | कांदा, सोयाबीन, कापूस, तूर बाजारभाव", ""]
for c in REP:
    name, _, msp, note = CROPS[c['crop']]
    parts.append(f"{EMO[c['crop']]} {name} (सरासरी भाव ₹/क्विंटल, {mrday(c['day'])}):")
    parts += [line(r) for r in c['items']]
    if msp:
        top = c['items'][0]; diff = round((top['modal'] - msp) / msp * 100)
        parts.append(f"हमीभाव ₹{inr(msp)}{' (' + note + ')' if note else ''}: {top['market']} {abs(diff)}% {'जास्त' if diff >= 0 else 'कमी'}")
    parts.append("")
parts += ["(कंसात: मागील बाजार दिवसाच्या तुलनेत बदल)", "विक्रीपूर्वी आपल्या बाजार समितीत भाव तपासा.", "",
          "👇 तुमच्या बाजारात भाव किती? कमेंट करा.", "रोजच्या बाजारभावासाठी फॉलो करा @shetipradhan",
          ""]
if VOICE: parts.append("आवाज: AI (Sarvam)")
parts += ["स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (msamb.com)", ""]
ig_tags = "#शेतीप्रधान #बाजारभाव #कांदाभाव #सोयाबीनभाव #कापूसभाव #तूरभाव #महाराष्ट्र #शेतकरी #मंडीभाव #onionprice #soybeanprice #cottonprice #turprice #mandibhav #maharashtra"
body = "\n".join(parts)
# Standard Shetipradhan link block (Santy, 2026-12-18): short links; on YouTube these exact forms show as chips.
# Never www., fb.com or the numeric Facebook id; nothing stuck right after a link.
LINKS_YT = ("🔔 चॅनेल सबस्क्राइब करा: youtube.com/@shetipradhanofficial\n"
            "📸 Instagram: https://instagram.com/shetipradhan\n"
            "👍 Facebook: https://facebook.com/shetipradhanofficial\n\n")
LINKS_SOCIAL = LINKS_YT.replace("youtube.com/@", "https://youtube.com/@")
ig = body + LINKS_SOCIAL + ig_tags
fb = body.replace("फॉलो करा @shetipradhan", "पेज फॉलो करा!") + LINKS_SOCIAL + "#शेतीप्रधान #बाजारभाव #कांदाभाव #सोयाबीनभाव #कापूसभाव #तूरभाव #महाराष्ट्र #शेतकरी"
yt = body.replace("फॉलो करा @shetipradhan", "चॅनेल सबस्क्राइब करा!") + LINKS_YT + ig_tags
first = REP[0]['items'][0]
yt_title = f"{mrdate(POST_DATE)} | कांदा, सोयाबीन, कापूस, तूर बाजारभाव | {first['market']} {CROPS[REP[0]['crop']][0]} ₹{inr(first['modal'])} #Shorts"
json.dump(dict(date=POST_DATE, report_date=REPORT, voice=VOICE, lines=LINES,
               crops={c['crop']: c['day'] for c in REP},
               instagram=ig[:2200], facebook=fb, yt_title=yt_title[:100], yt_description=yt[:4900],
               yt_tags=["शेतीप्रधान","बाजारभाव","कांदा भाव","सोयाबीन भाव","कापूस भाव","तूर भाव","onion price today","soybean price today","cotton price today","mandi bhav"],
               duration=round(total, 2)), open(os.path.join(OUT, 'post.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', POST_DATE, f'{total:.1f}s', 'voice' if VOICE else 'no-voice', {c['crop']: (c['day'], len(c['items'])) for c in REP})
