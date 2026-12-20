# Shetipradhan daily price reel: prices.csv -> video.mp4 (1080x1920, 30 fps, voice + music), cover.jpg, captions.
# usage: python3 daily_post.py <prices.csv> <out_dir> <skill_dir> [--report-date YYYY-MM-DD] [--districts district_prices.csv]
#        [--voice VOICE_ID | --no-voice]
# Voice: Sarvam bulbul:v4-flash through the skill's sarvam_tts.py (needs api.sarvam.ai and a key on the environment).
# If the voice fails, the reel is made with music only and post.json says voice=false.
import csv, sys, os, json, glob, subprocess, datetime, argparse, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('prices'); ap.add_argument('out'); ap.add_argument('skill')
ap.add_argument('--report-date', default=None, help='last market day to report (default: today in India; the job runs in the evening)')
ap.add_argument('--voice', default='ritu_mr_narration'); ap.add_argument('--no-voice', action='store_true')
ap.add_argument('--districts', default=None, help='district_prices.csv from fetch_districts.py (optional)')
ap.add_argument('--source', choices=['msamb', 'agmarknet'], default='msamb',
                help='whose prices the file holds, for the source lines (agmarknet: from agmarknet_reel_prices.py)')
A = ap.parse_args()
SRC_LONG, SRC_SHORT, SRC_CAPTION = {
    'msamb': ('महाराष्ट्र राज्य कृषी पणन मंडळ (MSAMB)', 'MSAMB', 'महाराष्ट्र राज्य कृषी पणन मंडळ (msamb.com)'),
    'agmarknet': ('ॲगमार्कनेट, भारत सरकार (data.gov.in)', 'Agmarknet', 'ॲगमार्कनेट, भारत सरकार (data.gov.in)')}[A.source]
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

# District sections (Santy, 2026-12-18): Ahilyanagar and Pune, MSAMB district-wise view, all commodities.
# One row per commodity (its busiest variety), priced per quintal, busiest first; the latest day up to the
# report day with at least 5 such rows. A district with no data is left out; no file means no district scenes.
DIST_ORDER = ['अहिल्यानगर', 'पुणे']
DIST_ACCENT = {'अहिल्यानगर': (120, 200, 255), 'पुणे': (255, 170, 90)}
def district_reports():
    if not A.districts or not os.path.exists(A.districts): return []
    try:
        drs = [r for r in csv.DictReader(open(A.districts, encoding='utf-8'))
               if r['unit'] == 'क्विंटल' and r['modal'] and r['date'] <= REPORT and int(r['modal']) > 0]
    except Exception as e:
        print('district data unreadable, skipped:', e, file=sys.stderr); return []
    out = []
    for dist in DIST_ORDER:
        rs = [r for r in drs if r['district'] == dist]
        by_date = {}
        for r in rs: by_date.setdefault(r['date'], []).append(r)
        days = [d for d in sorted(by_date) if len(by_date[d]) >= 5]
        if not days: continue
        day = days[-1]; prev_day = days[-2] if len(days) > 1 else None
        prev = {(r['commodity'], r['variety']): int(r['modal']) for r in by_date.get(prev_day, [])}
        best = {}
        for r in by_date[day]:
            if r['commodity'] not in best or int(r['arrival'] or 0) > int(best[r['commodity']]['arrival'] or 0): best[r['commodity']] = r
        items = []
        for r in sorted(best.values(), key=lambda r: -int(r['arrival'] or 0))[:10]:
            m = int(r['modal']); pm = prev.get((r['commodity'], r['variety']))
            items.append(dict(name=r['commodity'], variety=r['variety'], modal=m, arrival=int(r['arrival'] or 0),
                              pct=round((m - pm) / pm * 100, 1) if pm else None))
        out.append(dict(district=dist, day=day, items=items))
    return out
DREP = district_reports()

# ---------------- narration ----------------
# Numbers are spoken from Marathi words: the voice reads some digit strings digit by digit ("1, 8, 4, 3").
_MR = ('शून्य एक दोन तीन चार पाच सहा सात आठ नऊ दहा अकरा बारा तेरा चौदा पंधरा सोळा सतरा अठरा एकोणीस वीस '
       'एकवीस बावीस तेवीस चोवीस पंचवीस सव्वीस सत्तावीस अठ्ठावीस एकोणतीस तीस एकतीस बत्तीस तेहेतीस चौतीस पस्तीस '
       'छत्तीस सदतीस अडतीस एकोणचाळीस चाळीस एक्केचाळीस बेचाळीस त्रेचाळीस चव्वेचाळीस पंचेचाळीस सेहेचाळीस सत्तेचाळीस '
       'अठ्ठेचाळीस एकोणपन्नास पन्नास एक्कावन्न बावन्न त्रेपन्न चोपन्न पंचावन्न छप्पन्न सत्तावन्न अठ्ठावन्न एकोणसाठ साठ '
       'एकसष्ट बासष्ट त्रेसष्ट चौसष्ट पासष्ट सहासष्ट सदुसष्ट अडुसष्ट एकोणसत्तर सत्तर एक्काहत्तर बाहत्तर त्र्याहत्तर '
       'चौऱ्याहत्तर पंचाहत्तर शहात्तर सत्याहत्तर अठ्ठ्याहत्तर एकोणऐंशी ऐंशी एक्क्याऐंशी ब्याऐंशी त्र्याऐंशी चौऱ्याऐंशी '
       'पंच्याऐंशी शहाऐंशी सत्त्याऐंशी अठ्ठ्याऐंशी एकोणनव्वद नव्वद एक्क्याण्णव ब्याण्णव त्र्याण्णव चौऱ्याण्णव पंच्याण्णव '
       'शहाण्णव सत्त्याण्णव अठ्ठ्याण्णव नव्व्याण्णव').split()
_SHE = {1: 'एकशे', 2: 'दोनशे', 3: 'तीनशे', 4: 'चारशे', 5: 'पाचशे', 6: 'सहाशे', 7: 'सातशे', 8: 'आठशे', 9: 'नऊशे'}
def mrnum(n):
    n = int(round(n))
    if n < 100: return _MR[n]
    parts = []
    if n >= 100000: parts.append(mrnum(n // 100000) + ' लाख'); n %= 100000
    if n >= 1000: parts.append(mrnum(n // 1000) + ' हजार'); n %= 1000
    if n >= 100:
        h, n = divmod(n, 100)
        parts.append('शंभर' if h == 1 and n == 0 and not parts else _SHE[h])
    if n: parts.append(_MR[n])
    return ' '.join(parts)
def mrday_spoken(iso): y, m, d = map(int, iso.split('-')); return f'{mrnum(d)} {MONTHS[m-1]}'
def pct_words(p):
    if p is None or abs(p) < 0.5: return 'कालच्या इतकाच'
    return f"{'वाढ' if p > 0 else 'घट'} {abs(round(p)):d} टक्के"
def crop_line(c):
    name, _, msp, _n = CROPS[c['crop']]
    top = c['items'][0]
    s = f"{name}: {top['market']} बाजारात {mrnum(top['modal'])} रुपये"
    if top['pct'] is not None and abs(top['pct']) >= 0.5:
        s += f", {'वाढ' if top['pct'] > 0 else 'घट'} {mrnum(abs(round(top['pct'])))} टक्के"
    s += '.'
    if msp: s += f" हमीभावापेक्षा {'जास्त' if top['modal'] >= msp else 'कमी'}."
    return s
def district_line(dr):
    return f"{dr['district']} जिल्हा: " + ", ".join(f"{it['name']} {mrnum(it['modal'])}" for it in dr['items'][:4]) + " रुपये क्विंटल."
LINES = [f"शेतीप्रधान बाजारभाव, {mrday_spoken(POST_DATE)}."] + [crop_line(c) for c in REP] + [district_line(dr) for dr in DREP] + \
        ["सर्व बाजारांचे सविस्तर भाव खाली डिस्क्रिप्शनमध्ये दिले आहेत. "
         "बाजार समित्या आपले भाव दिवसभरात टप्प्याटप्प्याने पाठवतात. हे रात्री आठ वाजेपर्यंत आलेले भाव आहेत, "
         "काही बाजारांचे भाव त्यानंतर येतात. म्हणून माल विकण्यापूर्वी आपल्या बाजार समितीत आजचा भाव नक्की तपासा. "
         "रोज भावासाठी फॉलो करा!"]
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
        if any(r['pct'] is not None for r in c['items']):   # no earlier day to compare with: no change legend
            d.text((60, 1600), 'बदल: मागील बाजार दिवसाच्या तुलनेत · रेषा: ७ दिवसांचा कल', font=F(28), fill=MUTED)
        d.text((60, 1640), 'स्रोत: ' + SRC_LONG, font=F(28), fill=MUTED)
        return im
    return fr

def scene_district(dr, dur):
    accent = DIST_ACCENT.get(dr['district'], GOLD)
    def fr(t, prog):
        im, d = base(prog)
        a = ease(t / 0.45)
        d.text((60, 330 - 40 * (1 - a)), dr['district'], font=F(100, True), fill=mix(accent, BG, a))
        nw = d.textlength(dr['district'], font=F(100, True))
        d.text((60 + nw + 24, 380 - 40 * (1 - a)), 'जिल्हा', font=F(56, True), fill=mix(WHITE, BG, a))
        d.text((60, 470), dev(mrdate(dr['day'])), font=F(42, True), fill=WHITE)
        d.text((60 + d.textlength(dev(mrdate(dr['day'])), font=F(42, True)) + 20, 478), "· जिल्ह्याचा सरासरी भाव ₹/क्विंटल", font=F(34), fill=MUTED)
        y0, rh = 556, 102
        stagger = min(0.16, (dur * 0.45) / max(1, len(dr['items'])))
        for i, r in enumerate(dr['items']):
            p = ease((t - 0.3 - i * stagger) / 0.4)
            if p <= 0: continue
            layer = Image.new('RGBA', (960, rh), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
            ld.rounded_rectangle([0, 6, 960, rh - 6], 22, fill=(255, 255, 255, 26))
            ld.rounded_rectangle([0, 6, 10, rh - 6], 5, fill=accent + (255,))
            ld.text((34, 18), r['name'], font=F(48, True), fill=WHITE)
            v = r['variety'] if r['variety'] not in ('---', '----', '') else ''
            if v: ld.text((34 + ld.textlength(r['name'], font=F(48, True)) + 16, 34), v[:16], font=F(28), fill=MUTED)
            # no day-on-day change here: the district figure mixes whichever markets reported that day,
            # so a change would compare different sets of markets
            price = '₹' + dev(inr(r['modal'])); pw = ld.textlength(price, font=F(56, True))
            ld.text((930 - pw, 16), price, font=F(56, True), fill=GOLD)
            layer.putalpha(layer.getchannel('A').point(lambda q: int(q * p)))
            im.paste(layer, (60 + int(80 * (1 - p)), y0 + i * rh), layer)
        d.text((60, 1600), 'जिल्ह्यातील बाजार समित्यांचा मिळून सरासरी भाव (आवकेनुसार)', font=F(28), fill=MUTED)
        d.text((60, 1640), 'स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (MSAMB), जिल्हा निहाय', font=F(28), fill=MUTED)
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
        if DREP: ctext(d, 1150, '+ ' + ' · '.join(dr['district'] for dr in DREP) + ' जिल्हा', F(52, True), mix(GOLD, BG, c2))
        return im
    return fr

def scene_outro(dur):
    def fr(t, prog):
        im, d = base(1.0)
        a = ease(t / 0.5)
        # Santy 2026-12-18: tell viewers the real fact: committees upload rates through the day,
        # these are the rates in by 8 PM, some markets report later, so confirm before selling.
        # Santy 2026-12-18: say right after the price sections that every price is in the description/caption.
        dtxt = 'सर्व बाजारांचे सविस्तर भाव डिस्क्रिप्शनमध्ये'; dw = d.textlength(dtxt, font=F(44, True))
        d.rounded_rectangle([(W - dw) / 2 - 30, 342, (W + dw) / 2 + 30, 418], 38, fill=mix((40, 120, 60), BG, a))
        ctext(d, 352, dtxt, F(44, True), mix(WHITE, BG, a))
        ctext(d, 470, 'हे भाव रात्री ८ वाजेपर्यंत', F(56, True), mix(GOLD, BG, a))
        ctext(d, 540, 'बाजार समित्यांनी पाठवलेले', F(56, True), mix(GOLD, BG, a))
        ctext(d, 625, 'काही बाजारांचे भाव त्यानंतर येतात', F(42), mix(MUTED, BG, a))
        ctext(d, 760, 'माल विकण्यापूर्वी आपल्या बाजार', F(58, True), mix(WHITE, BG, a))
        ctext(d, 835, 'समितीत आजचा भाव नक्की तपासा', F(58, True), mix(WHITE, BG, a))
        ctext(d, 960, 'तुमच्या बाजारात भाव किती? कमेंट करा', F(44), mix(MUTED, BG, a))
        b = ease((t - 0.5) / 0.5)
        ctext(d, 1110, 'रोजच्या बाजारभावासाठी', F(62, True), mix(GOLD, BG, b))
        ctext(d, 1190, 'फॉलो करा @shetipradhan', F(62, True), mix(GOLD, BG, b))
        return im
    return fr

# scene durations: voice clip + breathing room, or fixed
def dur_for(i, default):
    return max(default, clips[i][1] + 0.7) if clips else default
scenes = [('intro', dur_for(0, 2.6), None)]
for i, c in enumerate(REP, 1): scenes.append(('crop', dur_for(i, 5.0), c))
for i, dr in enumerate(DREP, len(REP) + 1): scenes.append(('district', dur_for(i, 7.0), dr))
scenes.append(('outro', dur_for(len(REP) + len(DREP) + 1, 3.0), None))

frames = os.path.join(OUT, 'frames'); os.makedirs(frames, exist_ok=True)
for f in glob.glob(os.path.join(frames, '*.png')): os.remove(f)
total = sum(s[1] for s in scenes); n = 0; t0 = 0.0; starts = []
for kind, dur, c in scenes:
    starts.append(t0)
    fn = scene_intro(dur) if kind == 'intro' else scene_outro(dur) if kind == 'outro' else \
         scene_district(c, dur) if kind == 'district' else scene_crop(c, dur)
    for k in range(int(round(dur * FPS))):
        fn(k / FPS, (t0 + k / FPS) / total).save(os.path.join(frames, f'{n:05d}.png'), compress_level=1); n += 1
    t0 += dur
total = n / FPS

# ---------------- audio ----------------
import audio, numpy as np
from scipy.io import wavfile
moods = ['intro'] + ['groove'] * (len(REP) + len(DREP)) + ['bright']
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

# ---------------- cover: "शेतीप्रधान बाजारभाव" (Santy, 2026-12-20; replaces the बाजार वार्ता front page) ----------------
# Green banner (logo, शेतीप्रधान / बाजारभाव), saffron date ribbon with the market day, then a drawn scene
# (assets/bazarbhav/scene.png: farmer with phone, soybean sack, onions, fields) with a red LIVE badge, a speech
# bubble and a big phone showing onion and soybean: today's modal price, change and a 7-market-day graph.
# Yellow bottom bar: विकण्यापूर्वी भाव नक्की तपासा! Same cover on Instagram, YouTube and Facebook.
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
NEWS_DIR = os.path.join(ASSET_DIR, 'news')
PREF = {'onion': 'लासलगाव', 'soybean': 'लातूर', 'cotton': 'हिंगणघाट', 'tur': 'लातूर'}
WEEKDAYS = ['सोमवार', 'मंगळवार', 'बुधवार', 'गुरुवार', 'शुक्रवार', 'शनिवार', 'रविवार']
B_GRN, B_GRN2, B_SAF, B_YEL = (10, 92, 46), (24, 130, 60), (255, 153, 20), (255, 210, 30)
B_RED, B_INK, B_SUB = (222, 23, 40), (20, 28, 24), (110, 118, 112)
B_UP, B_DN, B_EQ = (22, 163, 74), (220, 38, 38), (100, 116, 139)

def cover_cards():
    """Onion and soybean (preferred market, else the busiest); other crops only if one of them is missing."""
    by = {c['crop']: c for c in REP}
    order = [k for k in ('onion', 'soybean') if k in by] + [k for k in by if k not in ('onion', 'soybean')]
    out = []
    for k in order[:2]:
        c = by[k]; out.append((k, next((r for r in c['items'] if r['market'] == PREF.get(k)), c['items'][0])))
    return out

def price_graph(im, box, vals, col):
    x0, y0, x1, y1 = box; d = ImageDraw.Draw(im, 'RGBA')
    for i in range(4):   # faint guide lines
        gy = y0 + (y1 - y0) * i / 3; d.line([(x0, gy), (x1, gy)], fill=(0, 0, 0, 22), width=2)
    if len(vals) < 2: vals = vals * 2
    lo, hi = min(vals), max(vals); pad = (hi - lo) * 0.15 or max(1, hi * 0.02); lo, hi = lo - pad, hi + pad
    pts = [(x0 + i * (x1 - x0) / (len(vals) - 1), y1 - (v - lo) / (hi - lo) * (y1 - y0)) for i, v in enumerate(vals)]
    fill = Image.new('RGBA', im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fill)
    fd.polygon(pts + [(x1, y1), (x0, y1)], fill=col + (255,))
    grad = Image.new('L', im.size, 0); gd = ImageDraw.Draw(grad)
    for yy in range(int(y0), int(y1) + 1): gd.line([(x0, yy), (x1, yy)], fill=int(90 * (1 - (yy - y0) / (y1 - y0 + 1))))
    fill.putalpha(Image.composite(grad, Image.new('L', im.size, 0), fill.getchannel('A')))
    im.alpha_composite(fill)
    d = ImageDraw.Draw(im); d.line(pts, fill=col, width=8, joint='curve')
    for px, py in pts[:-1]: d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=WHITE, outline=col, width=4)
    lx, ly = pts[-1]; d.ellipse([lx - 14, ly - 14, lx + 14, ly + 14], fill=col, outline=WHITE, width=4)

def bazarbhav_cover(path):
    im = Image.open(os.path.join(ASSET_DIR, 'bazarbhav', 'scene.png')).convert('RGBA').resize((W, H))
    d = ImageDraw.Draw(im)
    # banner: gradient green, logo, title
    for yy in range(300): d.line([(0, yy), (W, yy)], fill=mix(B_GRN2, B_GRN, yy / 300))
    lg = LOGO.resize((224, 224), Image.LANCZOS)
    d.ellipse([26, 26, 274, 274], fill=WHITE); im.alpha_composite(lg, (38, 38))
    d.text((302, 30), 'शेतीप्रधान', font=F(92, True), fill=B_YEL)
    d.text((302, 128), 'बाजारभाव', font=F(128, True), fill=WHITE)
    # date ribbon: always the market day being reported (the daily run only posts when that is today)
    y, m, dd = map(int, POST_DATE.split('-'))
    dt = f'{WEEKDAYS[datetime.date(y, m, dd).weekday()]}, {dev(dd)} {MONTHS[m - 1]} {dev(y)}'
    d.rectangle([0, 300, W, 396], fill=B_SAF); d.rectangle([0, 396, W, 404], fill=B_GRN)
    f = F(62, True); d.text(((W - d.textlength(dt, font=f)) / 2, 306), dt, font=f, fill=WHITE, stroke_width=2, stroke_fill=(160, 70, 0))
    # speech bubble, top left
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([36, 438, 470, 534], 26, fill=(0, 0, 0, 70)); sd.rounded_rectangle([566, 444, 1050, 534], 45, fill=(0, 0, 0, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8))); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 430, 464, 526], 26, fill=WHITE)
    d.polygon([(180, 524), (230, 524), (236, 566)], fill=WHITE)
    d.ellipse([52, 448, 112, 508], outline=B_RED, width=7); d.line([(82, 478), (82, 458)], fill=B_INK, width=6); d.line([(82, 478), (98, 488)], fill=B_INK, width=6)
    d.text((128, 438), 'भाव रोज अपडेट', font=F(56, True), fill=B_INK)
    # LIVE badge: red text, red dot
    d.rounded_rectangle([560, 436, 1044, 526], 45, fill=WHITE, outline=B_RED, width=6)
    lf = F(80, True); lt = 'LIVE'; lw = d.textlength(lt, font=lf)
    d.text((640, 414), lt, font=lf, fill=B_RED); d.ellipse([640 + lw + 26, 461, 640 + lw + 66, 501], fill=B_RED)
    d.text((640 + lw + 90, 444), 'भाव', font=F(58, True), fill=B_INK)
    # phone mock-up, right
    px0, py0, px1, py1 = 548, 586, 1054, 1606
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([px0 + 10, py0 + 16, px1 + 10, py1 + 16], 64, fill=(0, 0, 0, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14))); d = ImageDraw.Draw(im)
    d.rounded_rectangle([px0, py0, px1, py1], 64, fill=(22, 26, 34)); d.rounded_rectangle([px0 + 4, py0 + 4, px1 - 4, py1 - 4], 60, outline=(70, 78, 92), width=3)
    sx0, sy0, sx1, sy1 = px0 + 18, py0 + 18, px1 - 18, py1 - 18
    d.rounded_rectangle([sx0, sy0, sx1, sy1], 48, fill=(250, 252, 248))
    d.rounded_rectangle([(sx0 + sx1) / 2 - 60, sy0 + 14, (sx0 + sx1) / 2 + 60, sy0 + 42], 14, fill=(22, 26, 34))
    d.text((sx0 + 30, sy0 + 50), 'आजचे भाव', font=F(46, True), fill=B_INK)
    d.rounded_rectangle([sx1 - 162, sy0 + 58, sx1 - 26, sy0 + 108], 25, fill=(254, 226, 226))
    d.ellipse([sx1 - 148, sy0 + 74, sx1 - 128, sy0 + 94], fill=B_RED); d.text((sx1 - 118, sy0 + 58), 'LIVE', font=F(38, True), fill=B_RED)
    cards = cover_cards(); top = sy0 + 130; chh = (sy1 - 20 - top) / max(1, len(cards))
    for i, (cr, it) in enumerate(cards):
        cy = int(top + i * chh)
        if i: d.line([(sx0 + 26, cy - 8), (sx1 - 26, cy - 8)], fill=(220, 226, 220), width=3)
        ic = os.path.join(NEWS_DIR, cr + '.png'); nx = sx0 + 28
        if os.path.exists(ic):
            ii = Image.open(ic).convert('RGBA'); ii.thumbnail((70, 70)); im.alpha_composite(ii, (sx0 + 26 + (70 - ii.width) // 2, cy + 14 + (70 - ii.height) // 2)); nx = sx0 + 110
            d = ImageDraw.Draw(im)
        d.text((nx, cy), CROPS[cr][0], font=F(60, True), fill=B_INK)
        mk = it['market']; mf = F(34); d.text((sx1 - 28 - d.textlength(mk, font=mf), cy + 22), mk, font=mf, fill=B_SUB)
        p = it['pct']
        if p is None: col, ctxt, up = B_EQ, '', None
        elif abs(p) < 0.05: col, ctxt, up = B_EQ, 'स्थिर', None
        else: col, ctxt, up = (B_UP if p > 0 else B_DN), dev(f'{abs(p):g}%'), p > 0
        pr = '₹' + dev(inr(it['modal'])); pf = F(100, True)
        while d.textlength(pr, font=pf) > sx1 - sx0 - 60: pf = F(pf.size - 4, True)
        d.text((sx0 + 26, cy + 72), pr, font=pf, fill=col)
        d.text((sx0 + 30, cy + 196), '/ क्विंटल', font=F(40, True), fill=B_INK)
        cf = F(46, True); tw = d.textlength(ctxt, font=cf); d.text((sx1 - 28 - tw, cy + 190), ctxt, font=cf, fill=col)
        if up is not None: tri(d, sx1 - 28 - tw - 46, cy + 208, up, col, 34)
        if len(it['spark']) > 1: price_graph(im, (sx0 + 34, cy + 268, sx1 - 40, cy + chh - 40), it['spark'], col); d = ImageDraw.Draw(im)
    # bottom bar
    d.rectangle([0, H - 172, W, H], fill=B_YEL); d.rectangle([0, H - 180, W, H - 172], fill=B_GRN)
    f = F(72, True); t = 'विकण्यापूर्वी भाव नक्की तपासा!'
    while d.textlength(t, font=f) > W - 80: f = F(f.size - 2, True)
    d.text(((W - d.textlength(t, font=f)) / 2, H - 172), t, font=f, fill=B_GRN)
    t2 = 'सरासरी भाव ₹/क्विंटल  •  स्रोत: ' + SRC_SHORT; f2 = F(36)
    d.text(((W - d.textlength(t2, font=f2)) / 2, H - 72), t2, font=f2, fill=B_INK)
    im.convert('RGB').save(path, quality=92)

try:
    bazarbhav_cover(os.path.join(OUT, 'cover.jpg'))
except Exception as e:   # never lose the day's reel over the cover: fall back to the old card cover
    print('bazarbhav cover failed, using the card cover:', e, file=sys.stderr)
    scene_crop(REP[0], 6.0)(5.0, 0.3).convert('RGB').save(os.path.join(OUT, 'cover.jpg'), quality=92)

# Open the reel on the cover itself (1 s hold), so Facebook, which takes its reel thumbnail from the start of the
# video and cannot be given a cover through the API, shows the same बाजारभाव cover as Instagram and YouTube.
HOLD = 1.0
try:
    v0, v1 = os.path.join(OUT, 'video_body.mp4'), os.path.join(OUT, 'video.mp4')
    os.replace(v1, v0)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', v0, '-loop', '1', '-framerate', str(FPS), '-t', f'{HOLD}',
                    '-i', os.path.join(OUT, 'cover.jpg'),
                    '-filter_complex', f'[1:v]scale={W}:{H},setsar=1,format=yuv420p[c];[0:v]setsar=1,format=yuv420p[b];'
                                       f'[c][b]concat=n=2:v=1:a=0[v];[0:a]adelay={int(HOLD*1000)}:all=1[a]',
                    '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high',
                    '-pix_fmt', 'yuv420p', '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
                    '-movflags', '+faststart', v1], check=True)
    os.remove(v0); total += HOLD
except Exception as e:   # keep the reel without the cover opening rather than lose it
    print('cover opening failed, reel kept as is:', e, file=sys.stderr)
    if not os.path.exists(v1) and os.path.exists(v0): os.replace(v0, v1)

# ---------------- captions ----------------
EMO = {'onion': '🧅', 'soybean': '🫘', 'cotton': '☁️', 'tur': '🌾'}
def line(r):
    ch = '' if r['pct'] is None or abs(r['pct']) < 0.05 else (f" (▲{abs(r['pct']):g}%)" if r['pct'] > 0 else f" (▼{abs(r['pct']):g}%)")
    return f"• {r['market']}: ₹{inr(r['modal'])}{ch}"
parts = [f"🗓️ {mrdate(POST_DATE)} | कांदा, सोयाबीन, कापूस, तूर बाजारभाव", "📈 शेतीप्रधान बाजारभाव", ""]
for c in REP:
    name, _, msp, note = CROPS[c['crop']]
    parts.append(f"{EMO[c['crop']]} {name} (सरासरी भाव ₹/क्विंटल, {mrday(c['day'])}):")
    parts += [line(r) for r in c['items']]
    if msp:
        top = c['items'][0]; diff = round((top['modal'] - msp) / msp * 100)
        parts.append(f"हमीभाव ₹{inr(msp)}{' (' + note + ')' if note else ''}: {top['market']} {abs(diff)}% {'जास्त' if diff >= 0 else 'कमी'}")
    parts.append("")
DIST_AT = len(parts)   # district lines go here; trimmed later if Instagram's 2,200 characters run out
parts += (["(कंसात: मागील बाजार दिवसाच्या तुलनेत बदल)", ""] if any(r['pct'] is not None for c in REP for r in c['items']) else []) + [
          "⏰ बाजार समित्या भाव दिवसभरात टप्प्याटप्प्याने पाठवतात. हे रात्री ८ वाजेपर्यंत आलेले भाव आहेत; काही बाजारांचे भाव त्यानंतर येतात.",
          "✅ माल विकण्यापूर्वी आपल्या बाजार समितीत आजचा भाव नक्की तपासा.", "",
          "👇 तुमच्या बाजारात भाव किती? कमेंट करा.", "रोजच्या बाजारभावासाठी फॉलो करा @shetipradhan",
          ""]
if VOICE: parts.append("आवाज: AI (Sarvam)")
parts += ["स्रोत: " + SRC_CAPTION, ""]
ig_tags = "#शेतीप्रधान #बाजारभाव #कांदाभाव #सोयाबीनभाव #कापूसभाव #तूरभाव #महाराष्ट्र #शेतकरी #मंडीभाव #onionprice #soybeanprice #cottonprice #turprice #mandibhav #maharashtra"
def dline(it):
    v = f" ({it['variety']})" if it['variety'] not in ('---', '----', '') else ''
    return f"• {it['name']}{v}: ₹{inr(it['modal'])}"
def district_parts(n):
    out = []
    for dr in DREP:
        out.append(f"📍 {dr['district']} जिल्हा (सरासरी भाव ₹/क्विंटल, {mrday(dr['day'])}):")
        out += [dline(it) for it in dr['items'][:n]]; out.append("")
    return out
# Standard Shetipradhan link block (Santy, 2026-12-18): short links; on YouTube these exact forms show as chips.
# Never www., fb.com or the numeric Facebook id; nothing stuck right after a link.
LINKS_YT = ("🔔 चॅनेल सबस्क्राइब करा: youtube.com/@shetipradhanofficial\n"
            "📸 Instagram: https://instagram.com/shetipradhan\n"
            "👍 Facebook: https://facebook.com/shetipradhanofficial\n\n")
LINKS_SOCIAL = LINKS_YT.replace("youtube.com/@", "https://youtube.com/@")
ig_tags += " #अहिल्यानगर #पुणे" if DREP else ""
def build(n):
    b = "\n".join(parts[:DIST_AT] + district_parts(n) + parts[DIST_AT:])
    return b, b + LINKS_SOCIAL + ig_tags
DN = 10
body, ig = build(DN)
while len(ig) > 2200 and DN > 0: DN -= 1; body, ig = build(DN)
body_full, _ = build(10)   # YouTube and Facebook have room for every district line
fb = body_full.replace("फॉलो करा @shetipradhan", "पेज फॉलो करा!") + LINKS_SOCIAL + "#शेतीप्रधान #बाजारभाव #कांदाभाव #सोयाबीनभाव #कापूसभाव #तूरभाव #महाराष्ट्र #शेतकरी"
yt = body_full.replace("फॉलो करा @shetipradhan", "चॅनेल सबस्क्राइब करा!") + LINKS_YT + ig_tags
# YouTube title (Santy's choice, 2026-12-19): a hook from the day's biggest real price move, so viewers read it at a
# glance, e.g. "🧅 कांदा भाव घसरले! लासलगाव ₹1,950 | आजचे बाजारभाव 19 डिसेंबर #Shorts". The emoji follows the crop.
# Each crop is read at its well-known market (PREF) when that market reported, else its busiest market; the crop
# that moved most (|change| >= 0.5%) leads. If nothing moved that much, the first crop leads with "भाव स्थिर".
def title_pick():
    cards = [(c['crop'], next((i for i in c['items'] if i['market'] == PREF.get(c['crop'])), c['items'][0])) for c in REP]
    moved = [x for x in cards if x[1]['pct'] is not None and abs(x[1]['pct']) >= 0.5]
    if not moved: return cards[0][0], cards[0][1], None if all(it['pct'] is None for _, it in cards) else 'स्थिर'
    cr, it = max(moved, key=lambda x: abs(x[1]['pct']))
    return cr, it, 'वाढले' if it['pct'] > 0 else 'घसरले'
_cr, _it, _word = title_pick()
yt_title = (f"{EMO[_cr]} {CROPS[_cr][0]} भाव {_word}! {_it['market']} ₹{inr(_it['modal'])}" if _word else
            f"{EMO[_cr]} {CROPS[_cr][0]} आजचा भाव: {_it['market']} ₹{inr(_it['modal'])}") + \
           f" | आजचे बाजारभाव {mrday(POST_DATE)} #Shorts"
json.dump(dict(date=POST_DATE, report_date=REPORT, voice=VOICE, lines=LINES,
               crops={c['crop']: c['day'] for c in REP},
               instagram=ig[:2200], facebook=fb, yt_title=yt_title[:100], yt_description=yt[:4900],
               yt_tags=["शेतीप्रधान","बाजारभाव","कांदा भाव","सोयाबीन भाव","कापूस भाव","तूर भाव","onion price today","soybean price today","cotton price today","mandi bhav"]
                       + (["अहिल्यानगर बाजारभाव", "पुणे बाजारभाव"] if DREP else []),
               districts={dr['district']: dr['day'] for dr in DREP},
               duration=round(total, 2)), open(os.path.join(OUT, 'post.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', POST_DATE, f'{total:.1f}s', 'voice' if VOICE else 'no-voice', {c['crop']: (c['day'], len(c['items'])) for c in REP},
      {dr['district']: (dr['day'], len(dr['items'])) for dr in DREP}, f'ig={len(ig)}')
