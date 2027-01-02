# Shetipradhan daily price reel: prices.csv -> video.mp4 (1080x1920, 30 fps, voice + music), cover.jpg, captions.
# usage: python3 daily_post.py <prices.csv> <out_dir> <skill_dir> [--report-date YYYY-MM-DD] [--districts district_prices.csv]
#        [--voice VOICE_ID | --no-voice]
# Voice: Sarvam bulbul:v4-flash through the skill's sarvam_tts.py (needs api.sarvam.ai and a key on the environment).
# If the voice fails, the reel is made with music only and post.json says voice=false.
import csv, sys, os, math, json, glob, subprocess, datetime, argparse, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('prices'); ap.add_argument('out'); ap.add_argument('skill')
ap.add_argument('--report-date', default=None, help='last market day to report (default: today in India; the job runs in the evening)')
ap.add_argument('--voice', default='ritu_mr_narration'); ap.add_argument('--no-voice', action='store_true')
ap.add_argument('--districts', default=None, help='district_prices.csv from fetch_districts.py (optional)')
ap.add_argument('--source', choices=['msamb', 'agmarknet'], default='msamb', help='agmarknet = backup prices from agmarknet_prices.py on a day without MSAMB; the reel and captions then name Agmarknet')
ap.add_argument('--as-of', default=None, help='HH:MM India time: the publish time; the reel says prices are in up to then (default: now)')
ap.add_argument('--cover', choices=['news', 'photo'], default='news', help="news = the opening board; photo = Santy's market-yard picture")
A = ap.parse_args()
AGM = A.source == 'agmarknet'
if AGM: A.districts = None   # the district prices are MSAMB's
OUT, SKILL = A.out, A.skill
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
FB = os.path.join(SKILL, 'assets', 'Mukta-Bold.ttf'); FX = os.path.join(SKILL, 'assets', 'Mukta-ExtraBold.ttf')
LOGO = Image.open(os.path.join(SKILL, 'assets', 'logo.png')).convert('RGBA')
W, H, FPS = 1080, 1920, 30
BG, BG2 = (16, 48, 24), (30, 86, 40)
GOLD, WHITE, MUTED = (247, 196, 38), (255, 255, 255), (196, 222, 194)
UP, DOWN = (84, 240, 112), (255, 100, 86)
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
# Price time = publish time (Santy, 2026-12-23). Never a time still to come: that would claim prices we don't have.
_now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=5, minutes=30)
if A.as_of:
    AS_H, AS_M = map(int, A.as_of.split(':'))
    if not (0 <= AS_H < 24 and 0 <= AS_M < 60): sys.exit('bad --as-of ' + A.as_of)
    if REPORT >= ist_today.isoformat() and AS_H * 60 + AS_M > _now.hour * 60 + _now.minute:
        sys.exit(f'--as-of {A.as_of} is still to come (now {_now:%H:%M} IST): fetch prices and render at that time')
else: AS_H, AS_M = _now.hour, _now.minute // 5 * 5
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
        items.append(dict(market=m, variety=cur['variety'], modal=modal, lo=int(cur['min'] or modal), hi=int(cur['max'] or modal), arrival=int(cur['arrival'] or 0), pct=pct,
                          same=bool(prev) and prev['variety'] == cur['variety'],
                          spark=[int(x['modal']) for x in h[-7:]]))
    items.sort(key=lambda r: -r['arrival'])
    return dict(crop=crop, day=day, items=items[:6])
REP = [c for c in (crop_report(k) for k in CROPS) if c and c['items']]
if not REP: sys.exit('no prices on or before ' + REPORT)
POST_DATE = max(c['day'] for c in REP)

PREF = {'onion': 'लासलगाव', 'soybean': 'लातूर', 'cotton': 'हिंगणघाट', 'tur': 'लातूर'}
def headline_pick():
    """(crop, item) with the biggest move today; also used for the title on every platform. Only crops reported on POST_DATE."""
    # Candidates per crop: its 3 busiest markets + the well-known one, and only like-for-like changes (same variety as the
    # market day before), so a tiny market or a change of variety never makes the headline.
    today = [c for c in REP if c['day'] == POST_DATE]
    cards = [(c['crop'], next((r for r in c['items'] if r['market'] == PREF.get(c['crop'])), c['items'][0])) for c in today]
    moved = [(c['crop'], r) for c in today for i, r in enumerate(c['items'])
             if (i < 3 or r['market'] == PREF.get(c['crop'])) and r['same'] and r['pct'] is not None and abs(r['pct']) >= 0.5]
    return max(moved, key=lambda x: abs(x[1]['pct'])) if moved else cards[0]
HOOK_CROP, HOOK = headline_pick()
REP.sort(key=lambda c: c['crop'] != HOOK_CROP)   # the crop with the biggest move goes first (stable sort)
HOOK_MOVED = HOOK['same'] and abs(HOOK['pct'] or 0) >= 0.5
HOOK_UP = (HOOK['pct'] or 0) > 0
def hook_words():   # e.g. ('कांदा', 'घसरला!')
    name = CROPS[HOOK_CROP][0]
    if not HOOK_MOVED: return name, 'भाव स्थिर'
    return name, (('घसरला!', 'वाढला!') if HOOK_CROP in ('onion', 'cotton') else ('भाव घसरले!', 'भाव वाढले!'))[HOOK_UP]

# District sections (Santy, 2026-12-18; per market since 2027-01-01): Ahilyanagar and Pune. Never a district average: every price is
# one bajar samiti's own, and its change and trend compare that market with itself (same variety and unit).
DIST_ORDER = ['अहिल्यानगर', 'पुणे']
DIST_ACCENT = {'अहिल्यानगर': (120, 200, 255), 'पुणे': (255, 170, 90)}
def short_market(m, code):   # sub-market first, its bajar samiti in brackets: 'जुन्नर -ओतूर' -> 'ओतूर (जुन्नर)'
    p = [x.strip() for x in m.replace('(अहमहदनगर)', '').replace('(', '').replace(')', '').split('-') if x.strip()]
    if len(p) > 1: return f"{' '.join(p[1:])} ({p[0]})"
    return p[0] + (' उपबाजार' if len(code) > 3 else '')   # two Kopargaon yards share one name: the 5-digit code is the sub-market
def district_reports():
    if not A.districts or not os.path.exists(A.districts): return []
    try:
        drs = [r for r in csv.DictReader(open(A.districts, encoding='utf-8'))
               if r['market'] and r['unit'] == 'क्विंटल' and r['modal'] and r['date'] <= REPORT and int(r['modal']) > 0]
    except Exception as e:
        print('district data unreadable, skipped:', e, file=sys.stderr); return []
    out = []
    for dist in DIST_ORDER:
        rs = [r for r in drs if r['district'] == dist]
        by_date, hist = {}, {}
        for r in sorted(rs, key=lambda r: r['date']):
            by_date.setdefault(r['date'], []).append(r); hist.setdefault((r['code'], r['commodity'], r['variety']), []).append(r)
        days = [d for d in sorted(by_date) if len(by_date[d]) >= 5]
        if not days: continue
        day = days[-1]; best = {}
        for r in by_date[day]:   # one row per market and commodity: its busiest variety that day
            k = (r['commodity'], r['code'])
            if k not in best or int(r['arrival'] or 0) > int(best[k]['arrival'] or 0): best[k] = r
        crops = {}
        for (com, code), r in best.items():
            h = [int(x['modal']) for x in hist[(code, com, r['variety'])] if x['date'] <= day]
            m = h[-1]; pct = round((m - h[-2]) / h[-2] * 100, 1) if len(h) > 1 else None
            lo, hi = int(r['min'] or m), int(r['max'] or m)
            # typing mistakes at the source (beetroot 1,800 -> 150): left out when the price is outside its own low-high range, or less than
            # 40% or more than 2.5 times that market's own middle price of the days before
            past = sorted(h[-7:-1]); mid = past[len(past) // 2] if past else m
            if not lo <= m <= hi or not 0.4 <= m / mid <= 2.5:
                print(f"left out, looks like a wrong entry: {r['market']} {com} {m} ({pct}%)", file=sys.stderr); continue
            crops.setdefault(com, []).append(dict(market=short_market(r['market'], r['code']), variety=r['variety'], modal=m, lo=lo, hi=hi,
                                                  arrival=int(r['arrival'] or 0), pct=pct, spark=h[-7:]))
        items = [dict(name=com, markets=sorted(ms, key=lambda x: -x['arrival'])) for com, ms in crops.items()]
        # crops sold in the most markets first (at most 5 count), then the busiest: that is where prices can be compared
        items.sort(key=lambda c: (-min(5, len(c['markets'])), -sum(x['arrival'] for x in c['markets'])))
        if items: out.append(dict(district=dist, day=day, items=items))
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
def _period(h): return 'रात्री' if h >= 20 or h < 4 else 'सकाळी' if h < 12 else 'दुपारी' if h < 16 else 'संध्याकाळी'
def time_spoken(h, m):   # 17:30 -> संध्याकाळी साडेपाच वाजेपर्यंत
    h12 = h % 12 or 12; p = _period(h)
    if m == 0: w = mrnum(h12)
    elif m == 15: w = 'सव्वा ' + mrnum(h12)
    elif m == 30: w = {1: 'दीड', 2: 'अडीच'}.get(h12, 'साडे' + mrnum(h12))
    elif m == 45: w = 'पाऊण' if h12 == 12 else 'पावणे ' + mrnum(h12 + 1)
    else: return f'{p} {mrnum(h12)} वाजून {mrnum(m)} मिनिटांपर्यंत'
    return f'{p} {w} वाजेपर्यंत'
def time_text(h, m):     # 17:30 -> संध्याकाळी ५:३० वाजेपर्यंत
    return f"{_period(h)} {dev(h % 12 or 12)}{':' + dev(f'{m:02d}') if m else ''} वाजेपर्यंत"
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
    parts = [f"{c['name'].split(' (')[0]}: " + ', '.join(f"{x['market'].split(' (')[0]} {mrnum(x['modal'])}" for x in c['markets'][:n]) for c, n in zip(dr['items'], (3, 2))]
    return f"{dr['district']} जिल्हा. " + ' रुपये. '.join(parts) + ' रुपये.'
# The news comes first: 18-19 Dec opened on a "कांदा घसरला!" board and were skipped less (59-64% against 74-81%) and
# reached about 10 times more people than the reels that opened on a logo or title. The date is spoken with the next card.
def hook_line():
    s = ' '.join(hook_words()) + ('' if HOOK_MOVED else '.') + f" {HOOK['market']} बाजारात आजचा भाव {mrnum(HOOK['modal'])} रुपये"
    if HOOK_MOVED:
        n = max(1, abs(round(HOOK['pct']))); s += f", {mrnum(n)} {'टक्क्याची' if n == 1 else 'टक्क्यांची'} {'वाढ' if HOOK_UP else 'घट'}"
    return s + '.'
def lead_line(c):   # the hook already gave one market's price: here the other markets, not the same number again
    rest = [r for r in c['items'] if r['market'] != HOOK['market']][:2]
    if not rest: return crop_line(c)
    s = f"{CROPS[c['crop']][0]}: " + ', '.join(f"{r['market']} {mrnum(r['modal'])}" for r in rest) + ' रुपये.'
    msp = CROPS[c['crop']][2]
    if msp: s += f" हमीभावापेक्षा {'जास्त' if HOOK['modal'] >= msp else 'कमी'}."
    return s
LINES = [hook_line(), f"शेतीप्रधान बाजारभाव, {mrday_spoken(POST_DATE)}. " + lead_line(REP[0])] + [crop_line(c) for c in REP[1:]] + [district_line(dr) for dr in DREP] + \
        ["सर्व बाजारांचे सविस्तर भाव खाली डिस्क्रिप्शनमध्ये दिले आहेत. "
         "बाजार समित्या आपले भाव दिवसभरात टप्प्याटप्प्याने पाठवतात. हे " + time_spoken(AS_H, AS_M) + " आलेले भाव आहेत, "
         "काही बाजारांचे भाव त्यानंतर येतात. म्हणून माल विकण्यापूर्वी आपल्या बाजार समितीत आजचा भाव नक्की तपासा. "
         "शेतीप्रधानला फॉलो करायला विसरू नका! "
         "इथे तुम्हाला रोजचे बाजारभाव, बातम्या, आणि जल अभियांत्रिकी, व नैसर्गिक संसाधन व्यवस्थापनाचे तांत्रिक व्हिडिओ पाहायला मिळतील."]
clips = []
VOICE = False
if not A.no_voice:
    try:
        from sarvam_tts import synth
        vdir = os.path.join(OUT, 'voice'); os.makedirs(vdir, exist_ok=True)
        for i, line in enumerate(LINES):
            p = os.path.join(vdir, f'{i}.wav'); open(p, 'wb').write(synth(line.replace('अभियांत्रिकी', 'अभियान्त्रिकी'), A.voice, pace=1.08))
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
def base(progress, day=None):
    im = BGIMG.copy(); d = ImageDraw.Draw(im)
    # Big date on every screen while the prices are read (Santy, 2027-01-01): the day the prices on this screen belong to.
    ds = dev(mrdate(day or POST_DATE)); d.rounded_rectangle([520, 200, 1020, 308], 24, fill=(255, 214, 20))
    d.text((770, 255), ds, font=fit(d, ds, 72, 456), fill=(12, 12, 14), anchor='mm')
    im.paste(LOGO_S, (60, 188), LOGO_S)
    d.text((200, 196), 'शेतीप्रधान', font=F(50, True), fill=GOLD)
    d.text((200, 256), 'बाजारभाव', font=F(32), fill=MUTED)
    d.rounded_rectangle([60, 176, 1020, 182], 3, fill=(255, 255, 255, 40))
    d.rounded_rectangle([60, 176, 60 + int(960 * progress), 182], 3, fill=GOLD)
    return im, d
def ctext(d, y, s, font, fill):
    d.text(((W - d.textlength(s, font=font)) / 2, y), s, font=font, fill=fill)
def tri(d, x, y, up, col, s=24):
    d.polygon([(x, y + s), (x + s, y + s), (x + s / 2, y)] if up else [(x, y), (x + s, y), (x + s / 2, y + s)], fill=col)
def move_col(a, b): return UP if b > a else DOWN if b < a else MUTED
def spark(d, x, y, w, h, vals):
    """Trend line coloured by price (Santy, 2027-01-01): each part green where the price rose, red where it fell, grey where
    it stayed the same. The last part and the end dot are always the same colour as the day's change shown beside the price."""
    if len(vals) < 2: return
    lo, hi = min(vals), max(vals); rng = (hi - lo) or 1
    pts = [(x + i * w / (len(vals) - 1), y + h - (v - lo) / rng * h) for i, v in enumerate(vals)]
    for i in range(1, len(pts)):
        col = move_col(vals[i - 1], vals[i]); d.line([pts[i - 1], pts[i]], fill=col, width=6)
        for px, py in (pts[i - 1], pts[i]): d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=col)   # round joins
    d.ellipse([pts[-1][0] - 9, pts[-1][1] - 9, pts[-1][0] + 9, pts[-1][1] + 9], fill=col)

# Every item shows its own picture (Santy, 2027-01-01): assets/icons, made by make_icons.py; map.json = MSAMB name -> file.
ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'icons')
try: ICON_OF = json.load(open(os.path.join(ICONS, 'map.json'), encoding='utf-8'))
except (OSError, ValueError): ICON_OF = {}
_ic = {}
def icon(key, box):   # key: crop id (onion, tur...) or the commodity's MSAMB name; None when there is no picture
    k = (key, box)
    if k not in _ic:
        try: _ic[k] = Image.open(os.path.join(ICONS, ICON_OF.get(key, key) + '.png')).convert('RGBA').resize((box, box), Image.LANCZOS)
        except OSError: _ic[k] = None
    return _ic[k]
def fit(d, s, size, maxw):
    while d.textlength(s, font=F(size, True)) > maxw: size -= 2
    return F(size, True)
def hook_board(t):
    """News board: opening scene and (at t=9) the cover. Everything is readable from frame 0; t only adds movement."""
    # red = fell, green = rose, amber = steady, so the cover changes with the news. Text stays out of Instagram's button areas.
    main = ((0, 122, 52) if HOOK_UP else (196, 12, 32)) if HOOK_MOVED else (176, 104, 0)
    lite = ((96, 236, 124) if HOOK_UP else (255, 92, 82)) if HOOK_MOVED else (255, 196, 70)
    YEL, INK = (255, 214, 20), (12, 12, 14)
    im = Image.new('RGB', (W, H), INK); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 526], fill=main)
    lg = LOGO.resize((140, 140), Image.LANCZOS); im.paste(lg, (56, 244), lg)
    # The series name, once for all (Santy, 2027-01-02). It ends at x 876: Instagram's reel sign covers the corner after that.
    f = fit(d, 'शेतीप्रधान बाजारभाव', 92, 660)
    d.text((216, 316), 'शेतीप्रधान', font=f, fill=YEL, anchor='lm'); d.text((216 + d.textlength('शेतीप्रधान ', font=f), 316), 'बाजारभाव', font=f, fill=WHITE, anchor='lm')
    # Big full-width date (Santy, 2027-01-01): the reel is a daily series, so viewers find a day by its cover in the profile grid.
    ds = dev(mrdate(POST_DATE)); d.rounded_rectangle([40, 448, 1040, 604], 30, fill=YEL)
    d.text((540, 525), ds, font=fit(d, ds, 142, 940), fill=INK, anchor='mm')
    name, verb = hook_words()
    f = fit(d, name + ' ' + verb, 142, 960)
    d.text((56, 686), name, font=f, fill=WHITE, anchor='lm'); d.text((56 + d.textlength(name + ' ', font=f), 686), verb, font=f, fill=lite, anchor='lm')
    pulse = 1 + 0.05 * max(0.0, 1 - abs((t % 1.6) - 0.3) / 0.3)      # the price beats gently
    d.rounded_rectangle([40, 760, 1040, 1150], 40, fill=main, outline=YEL, width=6)
    d.text((84, 816), HOOK['market'], font=fit(d, HOOK['market'], 68, 640), fill=WHITE, anchor='lm')
    d.text((84, 980), '₹' + dev(inr(HOOK['modal'])), font=F(int(214 * pulse), True), fill=YEL, anchor='lm')
    if HOOK_MOVED:
        s = dev(f"{abs(HOOK['pct']):g}") + '%'; w = d.textlength(s, font=F(84, True))
        d.rounded_rectangle([1000 - w - 122, 782, 1000, 890], 30, fill=WHITE); d.text((980, 836), s, font=F(84, True), fill=main, anchor='rm')
        tri(d, 1000 - w - 98, 812 + round(7 * math.sin(t * 6)), HOOK_UP, main, 48)
    if len(HOOK['spark']) > 1: d.text((84, 1106), 'मागील भाव ₹' + dev(inr(HOOK['spark'][-2])), font=F(46, True), fill=WHITE, anchor='lm')
    ic = icon(HOOK_CROP, 220)
    if ic: im.paste(ic, (900 - ic.width // 2, 1020 - ic.height // 2), ic)
    rest = [c for c in REP if c['crop'] != HOOK_CROP]
    lit = int((t - 1.2) / 0.9) if t >= 1.2 else -1                    # a highlight runs down the other crops
    for i, c in enumerate(rest):
        r = next((r for r in c['items'] if r['market'] == PREF.get(c['crop'])), c['items'][0]); y0 = 1172 + i * 136; on = i == lit
        d.rounded_rectangle([40, y0, 1040, y0 + 124], 26, fill=(62, 62, 68) if on else (36, 36, 40), outline=YEL if on else None, width=5)
        ic = icon(c['crop'], 104)
        if ic: im.paste(ic, (104 - ic.width // 2, y0 + 62 - ic.height // 2), ic)
        d.text((172, y0 + 42), CROPS[c['crop']][0], font=F(58, True), fill=WHITE, anchor='lm')
        d.text((172, y0 + 96), r['market'] + ('' if c['day'] == POST_DATE else ' · ' + dev(mrday(c['day']))), font=F(34), fill=(205, 205, 210), anchor='lm')
        d.text((800, y0 + 63), '₹' + dev(inr(r['modal'])), font=F(80, True), fill=YEL, anchor='rm')
        q = r['pct']
        if q is None or abs(q) < 0.05: d.text((830, y0 + 63), '' if q is None else 'स्थिर', font=F(44, True), fill=MUTED, anchor='lm')
        else:
            col = UP if q > 0 else DOWN; tri(d, 828, y0 + 49, q > 0, col, 30); d.text((868, y0 + 63), dev(f'{abs(q):g}') + '%', font=F(46, True), fill=col, anchor='lm')
    d.text((1030, 1616), 'सर्वसाधारण भाव ₹/क्विंटल · स्रोत: ' + ('Agmarknet' if AGM else 'MSAMB'), font=F(36, True), fill=(205, 205, 210), anchor='rm')   # right side: Instagram writes the views at the left
    return im
def scene_hook(dur):
    return lambda t, prog: hook_board(t)

def scene_crop(c, dur):
    name, accent, msp, note = CROPS[c['crop']]
    def fr(t, prog):
        im, d = base(prog, c['day'])
        a = ease(t / 0.45)
        d.text((60, 330 - 40 * (1 - a)), name, font=F(110, True), fill=mix(accent, BG, a))
        d.text((60, 474), 'सर्वसाधारण भाव ₹/क्विंटल', font=F(38), fill=MUTED)
        ic = icon(c['crop'], 200)
        if ic: im.paste(ic, (806, 334), ic)
        y0, rh = 560, 150
        stagger = min(0.22, (dur * 0.45) / max(1, len(c['items'])))
        for i, r in enumerate(c['items']):
            p = ease((t - 0.3 - i * stagger) / 0.4)
            if p <= 0: continue
            layer = Image.new('RGBA', (960, rh), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
            ld.rounded_rectangle([0, 8, 960, rh - 8], 26, fill=(255, 255, 255, 26))
            ld.rounded_rectangle([0, 8, 12, rh - 8], 5, fill=move_col(r['spark'][-2], r['spark'][-1]) if len(r['spark']) > 1 else MUTED)
            ld.text((34, 20), r['market'], font=F(54, True), fill=WHITE)
            v = r['variety'] if r['variety'] != '---' else ''
            rg = f"₹{dev(inr(r['lo']))} ते {dev(inr(r['hi']))}"; vt = (v[:22] + ' · ' + rg) if v else rg
            if ld.textlength(vt, font=F(30)) > 500: vt = rg
            ld.text((34, 90), vt, font=F(30), fill=MUTED)
            spark(ld, 410, 24, 120, 56, r['spark'])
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
        d.text((60, 1618), 'बदल: मागील बाजार दिवसाच्या तुलनेत · रेषा: मागील ७ बाजार दिवस', font=F(28), fill=MUTED)
        x = 60
        for s, col in (('हिरवा = भाव वाढला', UP), ('लाल = भाव घसरला', DOWN), ('राखाडी = स्थिर', MUTED)):   # key for the line colours
            d.rounded_rectangle([x, 1597, x + 34, 1605], 4, fill=col); d.text((x + 46, 1580), s, font=F(30, True), fill=col)
            x += 46 + d.textlength(s, font=F(30, True)) + 40
        d.text((60, 1650), 'स्रोत: Agmarknet, भारत सरकार' if AGM else 'स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (MSAMB)', font=F(28), fill=MUTED)
        return im
    return fr

def scene_district(dr, dur):
    accent = DIST_ACCENT.get(dr['district'], GOLD)
    rows, left = [], 12.0     # a crop heading, then its markets: each price is that bajar samiti's own
    for c in dr['items']:
        ms = c['markets'][:4 if not rows else 3]
        if len(ms) < 2 and rows: continue
        if left < 0.9 + len(ms): ms = ms[:int(left - 0.9)]
        if len(ms) < 2 and rows: break
        rows.append(('crop', c, len(c['markets']))); rows += [('market', x, None) for x in ms]; left -= 0.9 + len(ms)
    def fr(t, prog):
        im, d = base(prog, dr['day'])
        a = ease(t / 0.45)
        d.text((60, 330 - 40 * (1 - a)), dr['district'], font=F(100, True), fill=mix(accent, BG, a))
        nw = d.textlength(dr['district'], font=F(100, True))
        d.text((60 + nw + 24, 380 - 40 * (1 - a)), 'जिल्हा', font=F(56, True), fill=mix(WHITE, BG, a))
        d.text((60, 474), 'प्रत्येक बाजार समितीचा स्वतःचा भाव ₹/क्विंटल', font=F(38), fill=MUTED)
        y = 544; stagger = min(0.14, (dur * 0.45) / max(1, len(rows)))
        for i, (kind, r, n) in enumerate(rows):
            rh = 78 if kind == 'crop' else 86; p = ease((t - 0.3 - i * stagger) / 0.4)
            if p > 0:
                layer = Image.new('RGBA', (960, rh), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
                if kind == 'crop':
                    ic = icon(r['name'], 64)
                    if ic: ld.rounded_rectangle([0, 8, 70, 76], 16, fill=(240, 246, 236, 255)); layer.alpha_composite(ic, (3, 10))
                    ld.text((86, 40), r['name'], font=F(50, True), fill=accent, anchor='lm')
                    ld.text((950, 42), dev(n) + ' बाजार', font=F(32), fill=MUTED, anchor='rm')
                else:
                    ld.rounded_rectangle([0, 4, 960, rh - 4], 20, fill=(255, 255, 255, 26))
                    ld.rounded_rectangle([0, 4, 10, rh - 4], 5, fill=move_col(r['spark'][-2], r['spark'][-1]) if len(r['spark']) > 1 else MUTED)
                    ld.text((30, 43), r['market'], font=fit(ld, r['market'], 44, 400), fill=WHITE, anchor='lm')
                    spark(ld, 450, 20, 110, 46, r['spark'])
                    ld.text((790, 44), '₹' + dev(inr(r['modal'])), font=F(54, True), fill=GOLD, anchor='rm')
                    q = r['pct']
                    if q is None or abs(q) < 0.05: ld.text((818, 44), '—' if q is None else '०%', font=F(36), fill=MUTED, anchor='lm')
                    else:
                        col = UP if q > 0 else DOWN; tri(ld, 812, 33, q > 0, col, 22); ld.text((842, 44), dev(f'{abs(q):g}') + '%', font=F(36, True), fill=col, anchor='lm')
                layer.putalpha(layer.getchannel('A').point(lambda q: int(q * p)))
                im.paste(layer, (60 + int(80 * (1 - p)), y), layer)
            y += rh
        d.text((60, 1606), 'बदल: त्याच बाजाराच्या मागील बाजार दिवसाशी तुलना', font=F(28), fill=MUTED)
        d.text((60, 1642), 'स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (MSAMB), बाजार समिती निहाय', font=F(28), fill=MUTED)
        return im
    return fr

def scene_outro(dur):
    def fr(t, prog):
        im, d = base(1.0)
        a = ease(t / 0.5)
        # Santy 2026-12-18: tell viewers the real fact: committees upload rates through the day,
        # these are the rates in by the publish time (--as-of), some markets report later, so confirm before selling.
        # Santy 2026-12-18: say right after the price sections that every price is in the description/caption.
        dtxt = 'सर्व बाजारांचे सविस्तर भाव डिस्क्रिप्शनमध्ये'; dw = d.textlength(dtxt, font=F(44, True))
        d.rounded_rectangle([(W - dw) / 2 - 30, 342, (W + dw) / 2 + 30, 418], 38, fill=mix((40, 120, 60), BG, a))
        ctext(d, 352, dtxt, F(44, True), mix(WHITE, BG, a))
        ctext(d, 470, 'हे भाव ' + time_text(AS_H, AS_M), F(56, True), mix(GOLD, BG, a))
        ctext(d, 540, 'बाजार समित्यांनी पाठवलेले', F(56, True), mix(GOLD, BG, a))
        ctext(d, 625, 'काही बाजारांचे भाव त्यानंतर येतात', F(42), mix(MUTED, BG, a))
        ctext(d, 760, 'माल विकण्यापूर्वी आपल्या बाजार', F(58, True), mix(WHITE, BG, a))
        ctext(d, 835, 'समितीत आजचा भाव नक्की तपासा', F(58, True), mix(WHITE, BG, a))
        ctext(d, 960, 'तुमच्या बाजारात भाव किती? कमेंट करा', F(44), mix(MUTED, BG, a))
        b = ease((t - 0.5) / 0.5)
        ctext(d, 1090, 'फॉलो करा @shetipradhan', F(66, True), mix(GOLD, BG, b))
        for j, s in enumerate(('रोजचे बाजारभाव', 'शेतीच्या बातम्या', 'जल अभियांत्रिकी', 'नैसर्गिक संसाधन व्यवस्थापन')):   # Santy, 2026-12-27
            q = ease((t - 0.8 - j * 0.25) / 0.4); fw = d.textlength(s, font=F(50, True)); yy = 1190 + j * 80
            d.ellipse([(W - fw) / 2 - 44, yy + 32, (W - fw) / 2 - 24, yy + 52], fill=mix(GOLD, BG, q))
            ctext(d, yy, s, F(50, True), mix(WHITE, BG, q))
        return im
    return fr

# scene durations: voice clip + breathing room, or fixed
def dur_for(i, default):
    return max(default, clips[i][1] + 0.7) if clips else default
scenes = [('hook', dur_for(0, 4.5), None)]
for i, c in enumerate(REP, 1): scenes.append(('crop', dur_for(i, 5.0), c))
for i, dr in enumerate(DREP, len(REP) + 1): scenes.append(('district', dur_for(i, 7.0), dr))
scenes.append(('outro', dur_for(len(REP) + len(DREP) + 1, 3.0), None))

frames = os.path.join(OUT, 'frames'); os.makedirs(frames, exist_ok=True)
for f in glob.glob(os.path.join(frames, '*.png')): os.remove(f)
total = sum(s[1] for s in scenes); n = 0; t0 = 0.0; starts = []
jobs = []
for kind, dur, c in scenes:
    starts.append(t0)
    fn = scene_hook(dur) if kind == 'hook' else scene_outro(dur) if kind == 'outro' else \
         scene_district(c, dur) if kind == 'district' else scene_crop(c, dur)
    for k in range(int(round(dur * FPS))): jobs.append((fn, k / FPS, (t0 + k / FPS) / total)); n += 1
    t0 += dur
def draw(i):
    fn, t, prog = jobs[i]; fn(t, prog).save(os.path.join(frames, f'{i:05d}.png'), compress_level=1)
import multiprocessing as mp
with mp.get_context('fork').Pool(os.cpu_count()) as pool: pool.map(draw, range(n), chunksize=20)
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

# ---------------- cover: Santy's thumbnail with today's prices (2026-12-23) ----------------
# assets/bazarbhav/thumb_base.png is his market-yard picture with the date left blank and the boards' area free, extended from 4:5 to 9:16.
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
# Thumbnail B (Santy, 2026-12-23): his picture + a big board with the day's biggest price move, the other crops below.
# Red board = price fell, green = rose or steady. Every number is the real modal price, market and change.
def bazarbhav_cover(path):
    im = Image.open(os.path.join(ASSET_DIR, 'bazarbhav', 'thumb_base.png')).convert('RGB'); d = ImageDraw.Draw(im)
    YEL, INK, SOFT, UPC, DNC = (255, 214, 20), (8, 48, 14), (205, 225, 205), (120, 240, 130), (255, 110, 95)
    def put(x, y, s, size, col, anchor, maxw=9999):
        while d.textlength(s, font=F(size, True)) > maxw: size -= 2
        d.text((x, y), s, font=F(size, True), fill=col, anchor=anchor); return d.textlength(s, font=F(size, True))
    def board(b, r, col):
        sh = Image.new('L', im.size, 0); ImageDraw.Draw(sh).rounded_rectangle([b[0] + 4, b[1] + 10, b[2] + 4, b[3] + 12], r, fill=150)
        im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
        d.rounded_rectangle(b, r, fill=col, outline=YEL, width=6)
    put(588, 685, dev(mrdate(POST_DATE)), 68, INK, 'mm', 441)   # yellow date pill
    crop, it = headline_pick(); p = it['pct'] or 0; name = CROPS[crop][0]; moved = abs(p) >= 0.5
    board([14, 1180, 1066, 1470], 34, (170, 12, 24) if moved and p < 0 else (10, 100, 46))
    if moved:
        verb = ('घसरला', 'वाढला') if crop in ('onion', 'cotton') else ('भाव घसरले', 'भाव वाढले')
        w = put(1034, 1236, dev(f'{abs(p):g}%'), 92, YEL, 'rm'); tri(d, 1034 - w - 84, 1206, p > 0, YEL, 58)
        put(48, 1236, f"{name} {verb[p > 0]}!", 92, WHITE, 'lm', 1034 - w - 84 - 48 - 24)
    else: put(48, 1236, f"{name} भाव स्थिर", 92, WHITE, 'lm', 980)
    put(48, 1368, '₹' + dev(inr(it['modal'])), 178, YEL, 'lm', 660)
    put(1034, 1355, it['market'], 62, WHITE, 'rm', 300); put(1034, 1420, 'आजचा भाव', 40, WHITE, 'rm')
    rest = [c for c in REP if c['crop'] != crop]
    bw = (1052 - 10 * (len(rest) - 1)) / max(1, len(rest))
    for i, c in enumerate(rest):
        r = next((r for r in c['items'] if r['market'] == PREF.get(c['crop'])), c['items'][0])
        x0 = 14 + i * (bw + 10); x1 = x0 + bw; xm = (x0 + x1) / 2; q = r['pct']
        board([x0, 1482, x1, 1676], 26, (8, 40, 20))
        put(x0 + 20, 1516, CROPS[c['crop']][0], 56, WHITE, 'lm', 165)
        if q is not None and abs(q) >= 0.05:
            w = put(x1 - 18, 1518, dev(f'{abs(q):g}%'), 36, UPC if q > 0 else DNC, 'rm'); tri(d, x1 - 18 - w - 28, 1507, q > 0, UPC if q > 0 else DNC, 21)
        else: put(x1 - 18, 1518, 'स्थिर' if q is not None else '', 36, WHITE, 'rm')
        put(xm, 1580, '₹' + dev(inr(r['modal'])), 98, YEL, 'mm', bw - 44)
        put(xm, 1653, r['market'] + ('' if c['day'] == POST_DATE else f" · {dev(mrday(c['day']))}"), 32, SOFT, 'mm', bw - 30)
    s = 'सर्वसाधारण भाव ₹/क्विंटल · ' + time_text(AS_H, AS_M).replace(' वाजेपर्यंत', ' पर्यंत'); w = d.textlength(s, font=F(38, True))
    d.rounded_rectangle([540 - w / 2 - 26, 1690, 540 + w / 2 + 26, 1748], 29, fill=YEL); d.text((540, 1720), s, font=F(38, True), fill=INK, anchor='mm')
    im.save(path, quality=92)

try:
    if A.cover == 'news': hook_board(9.0).save(os.path.join(OUT, 'cover.jpg'), quality=92)   # same board as the opening
    else: bazarbhav_cover(os.path.join(OUT, 'cover.jpg'))
except Exception as e:   # never lose the day's reel over the cover: fall back to the old card cover
    print('bazarbhav cover failed, using the card cover:', e, file=sys.stderr)
    scene_crop(REP[0], 6.0)(5.0, 0.3).convert('RGB').save(os.path.join(OUT, 'cover.jpg'), quality=92)

# No human clip and no title screen (Santy, 2026-12-23): the reel opens on the news board with the day's biggest price move.

# ---------------- captions ----------------
EMO = {'onion': '🧅', 'soybean': '🫘', 'cotton': '☁️', 'tur': '🌾'}
def line(r):
    ch = '' if r['pct'] is None or abs(r['pct']) < 0.05 else (f" (▲{abs(r['pct']):g}%)" if r['pct'] > 0 else f" (▼{abs(r['pct']):g}%)")
    return f"• {r['market']}: ₹{inr(r['modal'])}{ch}"
# Title on every platform (Santy, 2026-12-23): the day's biggest real price move, then the date, e.g.
# "🧅 कांदा भाव घसरले! सोलापूर ₹1,300 | 23 डिसेंबर 2026 बाजारभाव". YouTube adds #Shorts; Instagram and Facebook captions
# open with it. Same crop and market as the thumbnail headline (headline_pick); "भाव स्थिर" if nothing moved 0.5%.
_cr, _it = headline_pick(); _p = (_it['pct'] or 0) if HOOK_MOVED else 0
_word = 'स्थिर' if abs(_p) < 0.5 else 'वाढले' if _p > 0 else 'घसरले'
TITLE = f"{EMO[_cr]} {CROPS[_cr][0]} भाव {_word}! {_it['market']} ₹{inr(_it['modal'])} | {mrdate(POST_DATE)} बाजारभाव"
yt_title = TITLE + " #Shorts"
parts = [TITLE, f"🗓️ {mrdate(POST_DATE)} | कांदा, सोयाबीन, कापूस, तूर", ""]
for c in REP:
    name, _, msp, note = CROPS[c['crop']]
    parts.append(f"{EMO[c['crop']]} {name} (सर्वसाधारण भाव ₹/क्विंटल, {mrday(c['day'])}):")
    parts += [line(r) for r in c['items']]
    if msp:
        top = c['items'][0]; diff = round((top['modal'] - msp) / msp * 100)
        parts.append(f"हमीभाव ₹{inr(msp)}{' (' + note + ')' if note else ''}: {top['market']} {abs(diff)}% {'जास्त' if diff >= 0 else 'कमी'}")
    parts.append("")
DIST_AT = len(parts)   # district lines go here; trimmed later if Instagram's 2,200 characters run out
parts += ["(कंसात: मागील बाजार दिवसाच्या तुलनेत बदल)", "",
          "⏰ बाजार समित्या भाव दिवसभरात टप्प्याटप्प्याने पाठवतात. हे " + time_text(AS_H, AS_M) + " आलेले भाव आहेत; काही बाजारांचे भाव त्यानंतर येतात.",
          "✅ माल विकण्यापूर्वी आपल्या बाजार समितीत आजचा भाव नक्की तपासा.", "",
          "👇 तुमच्या बाजारात भाव किती? कमेंट करा.", "रोजचे बाजारभाव, बातम्या आणि जल अभियांत्रिकी व नैसर्गिक संसाधन व्यवस्थापनाच्या तांत्रिक व्हिडिओंसाठी फॉलो करा @shetipradhan",
          ""]
parts += ["स्रोत: Agmarknet, भारत सरकार (agmarknet.gov.in)" if AGM else "स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (msamb.com)", ""]
ig_tags = "#शेतीप्रधान #बाजारभाव #कांदाभाव #सोयाबीनभाव #कापूसभाव #तूरभाव #महाराष्ट्र #शेतकरी #मंडीभाव #onionprice #soybeanprice #cottonprice #turprice #mandibhav #maharashtra"
def dline(c):   # one crop, every market on its own
    return f"• {c['name']}: " + ', '.join(f"{x['market']} ₹{inr(x['modal'])}" for x in c['markets'][:6])
def district_parts(n):
    out = []
    for dr in DREP:
        its = [c for c in dr['items'] if len(c['markets']) > 1][:n] or dr['items'][:n]
        out.append(f"📍 {dr['district']} जिल्हा, बाजार समिती निहाय भाव (₹/क्विंटल, {mrday(dr['day'])}):")
        out += [dline(c) for c in its]; out.append("")
    return out if n else []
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
json.dump(dict(date=POST_DATE, report_date=REPORT, voice=VOICE, source=A.source, lines=LINES,
               crops={c['crop']: c['day'] for c in REP},
               title=TITLE, instagram=ig[:2200], facebook=fb, yt_title=yt_title[:100], yt_description=yt[:4900],
               yt_tags=["शेतीप्रधान","बाजारभाव","कांदा भाव","सोयाबीन भाव","कापूस भाव","तूर भाव","onion price today","soybean price today","cotton price today","mandi bhav"]
                       + (["अहिल्यानगर बाजारभाव", "पुणे बाजारभाव"] if DREP else []),
               districts={dr['district']: dr['day'] for dr in DREP},
               duration=round(total, 2), as_of=f'{AS_H:02d}:{AS_M:02d}'), open(os.path.join(OUT, 'post.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', POST_DATE, f'{total:.1f}s', 'voice' if VOICE else 'no-voice', {c['crop']: (c['day'], len(c['items'])) for c in REP},
      {dr['district']: (dr['day'], len(dr['items'])) for dr in DREP}, f'ig={len(ig)}')
