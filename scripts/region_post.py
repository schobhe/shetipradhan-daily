# Region price reel (Santy, 1 Jan 2027: every region's farmers should find their own markets). One reel per region: the region's main
# crops, each bajar samiti with its OWN price (never an average), then one big vegetable and fruit market of the region.
# usage: python3 region_post.py REGION all_markets.csv OUT_DIR --as-of HH:MM [--report-date YYYY-MM-DD] [--no-voice]
# REGION: marathwada | vidarbha | nashik | pune | konkan.  Writes video.mp4, cover.jpg, post.json like daily_post.py.
import csv, sys, os, json, glob, argparse, datetime, subprocess, wave, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bhav_lib import *
import bhav_lib as L
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
REGIONS = {   # key: (name, name as spoken, districts, crops in order, cover colour)
 'marathwada': ('मराठवाडा', 'छत्रपती संभाजीनगर|जालना|बीड|लातूर|धाराशिव|नांदेड|परभणी|हिंगोली', 'सोयाबिन|तूर|कापूस|हरभरा|ज्वारी|गहू|मका|बाजरी|कांदा', (196, 78, 0)),
 'vidarbha': ('विदर्भ', 'अकोला|अमरावती|बुलढाणा|यवतमाळ|वाशिम|नागपूर|वर्धा|चंद्रपूर|गडचिरोली|गोंदिया|भंडारा', 'कापूस|सोयाबिन|तूर|हरभरा|भात - धान|गहू|मका|ज्वारी', (16, 84, 168)),
 'nashik': ('नाशिक व खान्देश', 'नाशिक|धुळे|नंदुरबार|जळगाव', 'कांदा|मका|कापूस|सोयाबिन|हरभरा|तूर|गहू|टोमॅटो', (198, 28, 112)),
 'pune': ('पश्चिम महाराष्ट्र', 'पुणे|अहिल्यानगर|सोलापूर|सातारा|सांगली|कोल्हापूर', 'कांदा|तूर|गहू|ज्वारी|सोयाबिन|मका|बटाटा|गुळ', (84, 42, 142)),
 'konkan': ('मुंबई व कोकण', 'मुंबई|ठाणे|पालघर|रायगड|रत्नागिरी', 'कांदा|बटाटा|टोमॅटो|तांदूळ|वांगी|भेडी|काकडी', (0, 108, 112)),
}
# one female voice per region (Santy, 1 Jan 2027), always the same one, so viewers know their region by ear; Sarvam bulbul:v4-flash, Marathi
VOICES = {'marathwada': 'rupali_mr_stories', 'vidarbha': 'neha_mr_narration', 'nashik': 'mrunal_mr_narration', 'pune': 'ritu_mr_narration', 'konkan': 'ishita_mr_conversational'}
# regions that are really posted every day; only these are named to viewers. Add a region here on the day it starts.
LIVE = ['nashik', 'pune', 'konkan', 'marathwada', 'vidarbha']
# Viewers are told to remember their region's colour (Santy, 1 Jan 2027), so never change these. Each has an easy Marathi name and is clearly
# different from the others; red, green and grey stay free for the prices and yellow for the date.
HUE = {'marathwada': 'केशरी', 'vidarbha': 'निळा', 'nashik': 'गुलाबी', 'pune': 'जांभळा', 'konkan': 'मोरपंखी'}
SAY = {'सोयाबिन': 'सोयाबीन', 'भात - धान': 'धान', 'भेडी': 'भेंडी'}       # MSAMB spelling -> ours
MSP = {'सोयाबिन': 5708, 'कापूस': 8267, 'तूर': 8450}                     # same as daily_post.py: kharif 2026-27, CCEA 13 May 2026
MASC = {'कांदा', 'कापूस', 'गहू', 'मका', 'हरभरा', 'बटाटा', 'टोमॅटो', 'गुळ', 'तांदूळ'}
FRESH = 'संत्री|मोसंबी|टोमॅटो|कांदा|बटाटा|वांगी|फ्लॉवर|कोबी|मिरची (हिरवी)|भेडी|पालक|मेथी भाजी|कोथिंबिर|काकडी|गाजर|मटार|पपई|पेरु|डाळींब|द्राक्ष|लसूण|आले|शेवगा|गवार'.split('|')
ap = argparse.ArgumentParser(); ap.add_argument('region', choices=REGIONS); ap.add_argument('data'); ap.add_argument('out')
ap.add_argument('--as-of', required=True); ap.add_argument('--report-date'); ap.add_argument('--ground', choices=['light', 'white', 'dark'], default='light', help='page background: a light shade of the region colour (default), for comparison also white and dark'); ap.add_argument('--all-regions', action='store_true', help='test only: name all five regions'); ap.add_argument('--no-voice', action='store_true'); ap.add_argument('--voice', help='default: the region\'s own voice')
A = ap.parse_args(); A.voice = A.voice or VOICES[A.region]; LIVE = list(REGIONS) if A.all_regions else LIVE; OUT = A.out; os.makedirs(OUT, exist_ok=True)
NAME, DS, CROPS, COLOR = REGIONS[A.region]; DS, CROPS = DS.split('|'), CROPS.split('|')
L.SUB[0] = 'रोजचे बाजारभाव'
now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=5, minutes=30)
REPORT = A.report_date or now.date().isoformat(); AS_H, AS_M = map(int, A.as_of.split(':'))
if REPORT >= now.date().isoformat() and AS_H * 60 + AS_M > now.hour * 60 + now.minute: sys.exit(f'--as-of {A.as_of} is still to come')
YEL, INK = (255, 214, 20), (12, 12, 14)
# ---------------- data ----------------
MD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'market_districts.json'), encoding='utf-8'))
hist = collections.defaultdict(list)
for r in csv.DictReader(open(A.data, encoding='utf-8')):
    if r['date'] <= REPORT and r['unit'] == 'क्विंटल' and r['modal'] and MD.get(r['code'], {}).get('district') in DS:
        hist[(r['commodity'], r['code'], r['variety'])].append(r)
count = collections.defaultdict(set)
for h in hist.values():
    for r in h: count[r['date']].add(r['code'])
day = next((d for d in sorted(count, reverse=True) if len(count[d]) >= 8), None)
if not day: sys.exit('fewer than 8 markets reported')
best = {}; left = []
for (com, code, var), h in hist.items():
    h.sort(key=lambda r: r['date']); h = [r for r in h if r['date'] <= day]
    if not h or h[-1]['date'] != day: continue
    v = [int(r['modal']) for r in h]; m, r = v[-1], h[-1]; lo, hi = int(r['min'] or m), int(r['max'] or m); past = sorted(v[-7:-1]); mid = past[len(past) // 2] if past else m
    if not lo <= m <= hi or not 0.5 <= m / mid <= 2: left.append(f"{r['market']} {com} {m} (usually {mid})"); continue
    x = dict(market=short_market(r['market'], code), district=MD[code]['district'], variety=var, modal=m, lo=lo, hi=hi, arrival=int(r['arrival'] or 0), spark=v[-7:],
             pct=round((m - v[-2]) / v[-2] * 100, 1) if len(v) > 1 else None, code=code)
    if (com, code) not in best or x['arrival'] > best[(com, code)]['arrival']: best[(com, code)] = x   # a market's busiest variety
if left: print('left out, looks like wrong entries:', '; '.join(left), file=sys.stderr)
by = collections.defaultdict(list)
for (com, code), x in best.items(): by[com].append(x)
ROWS = 7
def pick(xs):   # the busiest markets, but at most 3 from one district, so that every part of the region is seen
    xs = sorted(xs, key=lambda x: -x['arrival']); out, n = [], collections.Counter()
    for x in xs:
        if n[x['district']] < 3 and len(out) < ROWS: out.append(x); n[x['district']] += 1
    return out + [x for x in xs if x not in out][:ROWS - len(out)]
SC = [dict(crop=c, all=len(by[c]), rows=sorted(pick(by[c]), key=lambda x: -x['arrival'])) for c in CROPS if len(by[c]) >= 3][:5]
if len(SC) < 3: sys.exit('fewer than 3 crops with 3 markets')
fresh = collections.defaultdict(list)
for (com, code), x in best.items():
    if com in FRESH: fresh[code].append((com, x))
fc = max(fresh, key=lambda c: (min(len(fresh[c]), 9), sum(x['arrival'] for _, x in fresh[c])), default=None)
FR = sorted(fresh[fc], key=lambda y: (y[0] not in ('संत्री', 'मोसंबी'), -y[1]['arrival']))[:8] if fc and len(fresh[fc]) >= 5 else []
SHOWN = {x['code'] for s in SC for x in s['rows']} | ({fc} if FR else set())
# headline: the biggest move among the 3 busiest markets of the region's 3 main crops (jowar, wheat and the like move with the grade sold)
cand = [(s['crop'], x) for s in SC if s['crop'] in CROPS[:3] for x in s['rows'][:3] if x['pct'] is not None and abs(x['pct']) >= 0.5]
HC, H = max(cand, key=lambda y: abs(y[1]['pct'])) if cand else (SC[0]['crop'], SC[0]['rows'][0]); MOVED, UPW = bool(cand), (H['pct'] or 0) > 0
SC.sort(key=lambda s: s['crop'] != HC)
nm = lambda c: SAY.get(c, c).split(' (')[0]
def verb(c, up, moved=True): return 'भाव स्थिर' if not moved else (('घसरला', 'वाढला') if c in MASC else ('भाव घसरले', 'भाव वाढले'))[up]
say_m = lambda x: x['market'].split(' (')[0]
# ---------------- voice ----------------
# Spoken like a person, not read out like a table (Santy, 1 Jan 2027). TO = the crop with -ला (to it), so -चे gives "its price".
TO = {'सोयाबिन': 'सोयाबीन', 'तूर': 'तुरी', 'कापूस': 'कापसा', 'हरभरा': 'हरभऱ्या', 'ज्वारी': 'ज्वारी', 'गहू': 'गव्हा', 'मका': 'मक्या', 'बाजरी': 'बाजरी', 'कांदा': 'कांद्या', 'भात - धान': 'धाना', 'टोमॅटो': 'टोमॅटो',
      'बटाटा': 'बटाट्या', 'गुळ': 'गुळा', 'तांदूळ': 'तांदळा', 'वांगी': 'वांग्या', 'भेडी': 'भेंडी', 'काकडी': 'काकडी'}
IN = {'marathwada': 'मराठवाड्यात', 'vidarbha': 'विदर्भात', 'nashik': 'नाशिक आणि खान्देशात', 'pune': 'पश्चिम महाराष्ट्रात', 'konkan': 'मुंबई आणि कोकणात'}[A.region]
def hook_say():
    n = abs(round(H['pct'] or 0)); s = f"{IN} {TO[HC]}चे भाव {('वाढले!' if UPW else 'घसरले!') if MOVED else 'स्थिर आहेत.'} {say_m(H)} बाजारात {TO[HC]}ला {mrnum(H['modal'])} रुपये भाव मिळाला"
    return s + (f", मागच्या वेळेपेक्षा {mrnum(n)} टक्के {'जास्त' if UPW else 'कमी'}" if MOVED and n else '') + f". पाहूया {mrday_spoken(day)}चे बाजारभाव."
def crop_say(k, s):
    rs = [x for x in s['rows'] if not (s['crop'] == HC and x is H)][:3]; c = s['crop']
    lead = ['', f'आता पाहूया {nm(c)}. ', f'यानंतर {nm(c)}. ', f'{nm(c)} पाहूया. ', f'आणि आता {nm(c)}. '][k]
    t = lead + f"{say_m(rs[0])} बाजारात {TO[c]}ला {mrnum(rs[0]['modal'])} रुपये भाव मिळाला."
    if len(rs) > 2: t += f" {say_m(rs[1])} इथे {mrnum(rs[1]['modal'])}, तर {say_m(rs[2])} इथे {mrnum(rs[2]['modal'])} रुपये."
    m = MSP.get(c); above = m and sum(x['modal'] >= m for x in s['rows'])
    return t + (' हे सगळे भाव हमीभावापेक्षा जास्त आहेत.' if m and above == len(s['rows']) else ' हे सगळे भाव हमीभावापेक्षा कमी आहेत.' if m and above == 0 else '')
LINES = [hook_say()] + [crop_say(k, s) for k, s in enumerate(SC)]
if FR: q = [f"{nm(c)} {mrnum(x['modal'])}" for c, x in FR[:4]]; LINES.append(f"आता {say_m(FR[0][1])} बाजारातल्या भाज्या आणि फळं. " + ', '.join(q[:-1]) + f" आणि {q[-1]} रुपये क्विंटल.")
# tell viewers about the other region videos, by name (Santy, 1 Jan 2027)
if len(LIVE) > 1: q = [REGIONS[r][0].replace(' व ', ' ') + ' ' + HUE[r] for r in LIVE]; LINES.append(f"तुमच्या विभागाचा रंग लक्षात ठेवा. {', '.join(q[:-1])} आणि {q[-1]}. प्रत्येक विभागाचा वेगळा व्हिडिओ रोज आमच्या पेजवर पाहा.")
LINES.append('माल विकण्यापूर्वी आपल्या बाजार समितीत भाव नक्की तपासा. तुमच्या बाजारात काय भाव मिळाला? कमेंटमध्ये नक्की सांगा. आणि शेतीप्रधानला फॉलो करायला विसरू नका!')
clips, VOICE = [], False
if not A.no_voice:   # a few screens per recording, so the tone flows from one to the next; then cut at the sentence ends
    try:
        from sarvam_tts import synth
        import natural_voice as nv, numpy as np
        os.makedirs(os.path.join(OUT, 'voice'), exist_ok=True); h = (len(LINES) + 1) // 2
        for g in (LINES[:h], LINES[h:]):
            P, sr = nv.record(' '.join(g), synth, A.voice)
            for t in g:
                S = nv.sentences(t); y, _ = nv.join(P[:len(S)], S, sr); P = P[len(S):]; p = os.path.join(OUT, 'voice', f'{len(clips)}.wav')
                w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.clip(y, -32767, 32767).astype(np.int16).tobytes()); w.close(); clips.append((p, len(y) / sr))
        VOICE = True
    except Exception as e: print('voice unavailable, music only:', e, file=sys.stderr); clips = []
# ---------------- drawing ----------------
def change(d, x, y, q, size=40):
    if q is None or abs(q) < 0.05: d.text((x, y), '—' if q is None else '०%', font=F(size - 2), fill=MUTED, anchor='lm')
    else: c = UP if q > 0 else DOWN; tri(d, x - 6, y - 12, q > 0, c, 24); d.text((x + 26, y), dev(f'{abs(q):g}') + '%', font=F(size, True), fill=c, anchor='lm')
def board(t):
    """Opening and cover: region and date are the two biggest things, so viewers find their region and day in the profile grid."""
    main = ((0, 122, 52) if UPW else (196, 12, 32)) if MOVED else (176, 104, 0)
    im = Image.new('RGB', (W, H_), INK); d = ImageDraw.Draw(im); d.rectangle([0, 0, W, 740], fill=COLOR)
    lg = LOGO.resize((140, 140), Image.LANCZOS); im.paste(lg, (56, 244), lg)
    d.text((216, 316), 'शेतीप्रधान', font=F(66, True), fill=YEL, anchor='lm'); d.text((1024, 316), 'बाजारभाव', font=F(92, True), fill=WHITE, anchor='rm')
    ds = dev(mrdate(day)); d.rounded_rectangle([40, 400, 1040, 562], 30, fill=YEL); d.text((540, 480), ds, font=fit(d, ds, 142, 940), fill=INK, anchor='mm')
    d.text((540, 664), NAME, font=fit(d, NAME, 168, 960), fill=WHITE, anchor='mm')
    pulse = 1 + 0.05 * max(0.0, 1 - abs((t % 1.6) - 0.3) / 0.3)
    d.rounded_rectangle([40, 776, 1040, 1150], 40, fill=main, outline=YEL, width=6)
    hl = f"{nm(HC)} {verb(HC, UPW, MOVED)}{'!' if MOVED else ''}"
    if MOVED:
        s = dev(f"{abs(H['pct']):g}") + '%'; w = d.textlength(s, font=F(76, True)); d.rounded_rectangle([1004 - w - 108, 796, 1004, 894], 28, fill=WHITE)
        d.text((986, 845), s, font=F(76, True), fill=main, anchor='rm'); tri(d, 1004 - w - 88, 824 + round(6 * math.sin(t * 6)), UPW, main, 42)
    d.text((80, 846), hl, font=fit(d, hl, 92, 590), fill=WHITE, anchor='lm')
    d.text((80, 996), '₹' + dev(inr(H['modal'])), font=F(int(184 * pulse), True), fill=YEL, anchor='lm')
    d.text((80, 1104), H['market'] + ' बाजार', font=fit(d, H['market'] + ' बाजार', 58, 660), fill=WHITE, anchor='lm')
    ic = icon(HC, 210)
    if ic: im.paste(ic, (800, 922), ic)
    for i, s in enumerate([s for s in SC if s['crop'] != HC][:3]):
        x = s['rows'][0]; y = 1172 + i * 136; d.rounded_rectangle([40, y, 1040, y + 124], 26, fill=(36, 36, 40)); ic = icon(s['crop'], 104)
        if ic: im.paste(ic, (52, y + 10), ic)
        d.text((172, y + 42), nm(s['crop']), font=F(58, True), fill=WHITE, anchor='lm'); d.text((172, y + 96), x['market'], font=F(34), fill=(205, 205, 210), anchor='lm')
        d.text((800, y + 63), '₹' + dev(inr(x['modal'])), font=F(80, True), fill=YEL, anchor='rm'); change(d, 834, y + 63, x['pct'], 46)
    d.text((56, 1616), 'प्रत्येक बाजाराचा स्वतःचा भाव ₹/क्विंटल · स्रोत: MSAMB', font=F(34, True), fill=(205, 205, 210), anchor='lm')
    return im
H_ = L.H
# Bright screens (1 Jan 2027): white ground, region colour on top, large dark text, so prices can be read on a small phone in sunlight.
GOOD, BAD, FLAT, TXT, SOFT, LINE = (10, 128, 58), (200, 20, 40), (92, 104, 98), (16, 30, 22), (70, 86, 76), (214, 224, 217)
tone = lambda a, b: GOOD if b > a else BAD if b < a else FLAT
# The page is a light shade of the region's colour, so the whole screen belongs to the region, while prices stay dark on light (Santy asked, 1 Jan 2027).
GROUND = (255, 255, 255) if A.ground == 'white' else mix(COLOR, WHITE, .13) if A.ground == 'light' else mix(COLOR, (0, 0, 0), .42)
BOX = mix(COLOR, WHITE, .04) if A.ground == 'light' else (232, 241, 234) if A.ground == 'white' else mix(COLOR, (0, 0, 0), .7); LINE = mix(COLOR, WHITE, .32) if A.ground != 'white' else LINE
if A.ground == 'dark': TXT, SOFT, GOOD, BAD, FLAT = WHITE, (222, 228, 236), (20, 150, 72), (226, 44, 60), (120, 130, 126)
def page(prog):   # every screen: date and region name large on top (Santy, 1 Jan 2027)
    im = Image.new('RGB', (W, H_), GROUND); d = ImageDraw.Draw(im); d.rectangle([0, 0, W, 452], fill=COLOR)
    d.rounded_rectangle([60, 176, 1020, 183], 3, fill=mix(WHITE, COLOR, .35)); d.rounded_rectangle([60, 176, 60 + int(960 * prog), 183], 3, fill=YEL)
    im.paste(LOGO_S, (56, 196), LOGO_S); d.text((196, 234), 'शेतीप्रधान', font=F(52, True), fill=YEL, anchor='lm'); d.text((196, 290), 'बाजारभाव', font=F(44, True), fill=WHITE, anchor='lm')
    ds = dev(mrdate(day)); d.rounded_rectangle([472, 204, 1024, 318], 24, fill=YEL); d.text((748, 261), ds, font=fit(d, ds, 80, 512), fill=INK, anchor='mm')
    d.text((540, 384), NAME, font=fit(d, NAME, 104, 960), fill=WHITE, anchor='mm'); return im, d
def line(d, x, y, w, h, v):
    if len(v) < 2: return
    lo, g = min(v), (max(v) - min(v)) or 1; p = [(x + i * w / (len(v) - 1), y + h - (q - lo) / g * h) for i, q in enumerate(v)]
    for k in range(1, len(p)):
        c = tone(v[k - 1], v[k]); d.line([p[k - 1], p[k]], fill=c, width=7)
        for a, b in (p[k - 1], p[k]): d.ellipse([a - 3.5, b - 3.5, a + 3.5, b + 3.5], fill=c)
    a, b = p[-1]; c = tone(v[-2], v[-1]); d.ellipse([a - 10, b - 10, a + 10, b + 10], fill=c)
def shrink(d, t, size, maxw, lo=24):
    while size > lo and d.textlength(t, font=F(size)) > maxw: size -= 1
    return F(size)
def rows_scene(title, ic, sub, rows, msp=None, top=None):
    def fr(t, prog):
        im, d = page(prog); a = ease(t / .4); f = fit(d, title, 96, 560 if ic else 860); d.text((56, 524), title, font=f, fill=mix(TXT, GROUND, a), anchor='lm')
        x0 = 56 + d.textlength(title, font=f) + 26; i = icon(ic, 128) if ic else None
        if i: im.paste(i, (900, 458), i)
        if ic: d.text((x0, 532), sub, font=shrink(d, sub, 36, 880 - x0), fill=SOFT, anchor='lm')
        area = 990 - (92 if msp else 0); rh = min(142, area // len(rows)); y = 592
        for k, (m, b, x, pi) in enumerate(rows):
            p = ease((t - .2 - k * .12) / .35)
            if p > 0:
                la = Image.new('RGB', (1000, rh), GROUND); ld = ImageDraw.Draw(la); ld.rectangle([0, 0, 1000, 2], fill=LINE); c = rh // 2 + 1; tx = 16
                if pi:
                    z = rh - 12; pc = icon(pi, z); tx = z + 18
                    if pc: la.paste(pc, (4, 7), pc)
                ld.text((tx, c - 19), m, font=fit(ld, m, 58, 430 - tx), fill=TXT, anchor='lm'); ld.text((tx, c + 36), b, font=shrink(ld, b, 32, 446 - tx), fill=SOFT, anchor='lm')
                line(ld, 456, c - 24, 92, 48, x['spark']); ld.text((792, c), '₹' + dev(inr(x['modal'])), font=F(66, True), fill=TXT, anchor='rm'); q = x['pct']
                if q is not None:
                    col = FLAT if abs(q) < .05 else GOOD if q > 0 else BAD; ld.rounded_rectangle([812, c - 36, 996, c + 36], 16, fill=col)
                    if abs(q) < .05: ld.text((904, c), 'स्थिर', font=F(40, True), fill=WHITE, anchor='mm')
                    else: u = dev(f'{abs(q):g}') + '%'; w = ld.textlength(u, font=F(40, True)); tri(ld, 904 - (w + 36) / 2, c - 13, q > 0, WHITE, 26); ld.text((904 + (w + 36) / 2, c), u, font=F(40, True), fill=WHITE, anchor='rm')
                im.paste(la, (40 + int(90 * (1 - p)), y), la.convert('L').point(lambda _: int(255 * p)))
            y += rh
        if msp:
            n = sum(x['modal'] >= msp for _, _, x, _ in rows); d.rounded_rectangle([40, y + 8, 1040, y + 84], 20, fill=BOX); d.text((64, y + 47), 'हमीभाव ₹' + dev(inr(msp)) + (' (मध्यम धागा)' if msp == 8267 else ''), font=F(38, True), fill=TXT, anchor='lm')
            z = f"{dev(len(rows))} पैकी {dev(n)} बाजार हमीभावाच्या वर"; d.text((1016, y + 47), z, font=fit(d, z, 36, 500), fill=GOOD if n * 2 >= len(rows) else BAD, anchor='rm')
        d.text((56, 1632), 'हिरवा = वाढ, लाल = घट (त्याच बाजाराच्या मागील दिवसाशी). ₹/क्विंटल. स्रोत: MSAMB', font=F(28), fill=SOFT, anchor='lm'); return im
    return fr
def regions(t, prog):
    im, d = page(prog); a = ease(t / .4); ctext(d, 478, 'तुमच्या विभागाचा रंग', F(76, True), mix(TXT, GROUND, a)); ctext(d, 568, 'लक्षात ठेवा!', F(76, True), mix(TXT, GROUND, a))
    for k, r in enumerate(LIVE):
        p = ease((t - .3 - k * .4) / .4); y = 696 + k * 162; x = 60 - int(80 * (1 - p))
        if p <= 0: continue
        d.rounded_rectangle([x, y, x + 960, y + 142], 30, fill=mix(REGIONS[r][3], GROUND, p), outline=YEL if r == A.region else None, width=9); nm_ = REGIONS[r][0]
        d.text((x + 40, y + 72), nm_, font=fit(d, nm_, 76, 560), fill=WHITE, anchor='lm'); d.text((x + 920, y + 72), HUE[r], font=F(64, True), fill=WHITE, anchor='rm')
    ctext(d, 1516, 'रोज आपल्या विभागाचा व्हिडिओ पाहा', F(50, True), mix(TXT, GROUND, a)); ctext(d, 1584, '@shetipradhan', F(42, True), mix(SOFT, GROUND, a)); return im
def outro(t, prog):
    im, d = page(1.0); a = ease(t / .4); b = ease((t - .5) / .4); T = lambda y, z, size, c, q: ctext(d, y, z, F(size, True), mix(c, GROUND, q))
    T(510, 'माल विकण्यापूर्वी आपल्या बाजार', 62, TXT, a); T(590, 'समितीत आजचा भाव नक्की तपासा', 62, TXT, a); T(710, 'हे भाव ' + time_text(AS_H, AS_M) + ' आलेले आहेत.', 42, SOFT, a); T(766, 'काही बाजारांचे भाव त्यानंतर येतात.', 42, SOFT, a)
    d.rounded_rectangle([60, 880, 1020, 1100], 36, fill=mix(BOX, GROUND, b)); T(900, 'तुमच्या बाजारात भाव किती?', 68, TXT, b); T(988, 'कमेंट करा', 68, GOOD, b)
    d.rounded_rectangle([110, 1160, 970, 1284], 40, fill=mix(YEL, GROUND, b)); T(1172, 'फॉलो करा @shetipradhan', 66, INK, b)
    for k, z in enumerate(('रोजचे बाजारभाव', 'शेतीच्या बातम्या', 'जल अभियांत्रिकी', 'नैसर्गिक संसाधन व्यवस्थापन')): T(1320 + k * 66, z, 44, SOFT, b)
    return im
dur = lambda i, lo: max(lo, clips[i][1] + 0.7) if clips else lo
sc = [(lambda t, p: board(t), dur(0, 4.5))]
for i, s in enumerate(SC, 1):
    rs = [(x['market'], ', '.join(([] if x['district'] == x['market'] else [x['district'].replace('छत्रपती संभाजीनगर', 'छ. संभाजीनगर')]) + ([x['variety']] if x['variety'] and x['variety'] != 'लोकल' and len(x['variety']) < 8 else []) + [f"₹{dev(inr(x['lo']))}–{dev(inr(x['hi']))}"]), x, None) for x in s['rows']]
    sc.append((rows_scene(nm(s['crop']), s['crop'], f"{dev(s['all'])} पैकी {dev(len(rs))} मोठे बाजार" if s['all'] > len(rs) else f"{dev(len(rs))} बाजार", rs, MSP.get(s['crop'])), dur(i, 6.0)))
if FR: sc.append((rows_scene(FR[0][1]['market'] + ': भाज्या व फळे', None, '', [(nm(c) if '(' not in c else 'हिरवी मिरची', f"₹{dev(inr(x['lo']))} ते {dev(inr(x['hi']))}", x, c) for c, x in FR]), dur(len(SC) + 1, 6.0)))
if len(LIVE) > 1: sc.append((regions, dur(len(sc), 5.0)))
sc.append((outro, dur(len(sc), 4.0)))
fd = os.path.join(OUT, 'frames'); os.makedirs(fd, exist_ok=True)
for f in glob.glob(fd + '/*'): os.remove(f)
total = sum(x for _, x in sc); jobs, starts, t0 = [], [], 0.0
for fn, du in sc:
    starts.append(t0); jobs += [(fn, k / FPS, (t0 + k / FPS) / total) for k in range(round(du * FPS))]; t0 += du
def draw(i): fn, t, p = jobs[i]; fn(t, p).save(f'{fd}/{i:05d}.png', compress_level=1)
import multiprocessing as mp
with mp.get_context('fork').Pool(os.cpu_count()) as pool: pool.map(draw, range(len(jobs)), chunksize=20)
total = len(jobs) / FPS
if total > 175: sys.exit(f'{total:.0f} s is too long for a Short')
import audio, numpy as np
from scipy.io import wavfile
mpath = os.path.join(OUT, 'music.wav'); audio.make_music({'starts': starts, 'total': total, 'body': total - 0.8, 'moods': ['intro'] + ['groove'] * (len(sc) - 2) + ['bright']}, mpath, bpm=96); inp = ['-i', mpath]
fade = f'afade=t=in:d=0.5,afade=t=out:st={total - 1.2:.2f}:d=1.2'
if clips:
    SR = 44100; vt = np.zeros(int(total * SR) + SR)
    for (p, _), st in zip(clips, starts):
        q = p + '.44k.wav'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', p, '-ar', str(SR), '-ac', '1', q], check=True); x = wavfile.read(q)[1].astype(np.float32) / 32768; j = int((st + 0.35) * SR); vt[j:j + len(x)] += x[:len(vt) - j]
    vp = os.path.join(OUT, 'voice.wav'); wavfile.write(vp, SR, (np.clip(vt, -1, 1) * 32767).astype(np.int16)); inp += ['-i', vp]
    af = f'[1:a]volume=0.35,{fade}[m];[2:a]aformat=channel_layouts=stereo,volume=1.6[v];[v]asplit[v1][v2];[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];[md][v2]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]'
else: af = f'[1:a]{fade},loudnorm=I=-14:TP=-1.5[a]'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', fd + '/%05d.png', *inp, '-filter_complex', af, '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', os.path.join(OUT, 'video.mp4')], check=True)
for f in glob.glob(fd + '/*'): os.remove(f)
board(9.0).save(os.path.join(OUT, 'cover.jpg'), quality=92)
# ---------------- captions ----------------
TITLE = f"{NAME} बाजारभाव | {mrdate(day)} | {nm(HC)} {say_m(H)} ₹{inr(H['modal'])}"
LK = "🔔 चॅनेल सबस्क्राइब करा: {}youtube.com/@shetipradhanofficial\n📸 Instagram: https://instagram.com/shetipradhan\n👍 Facebook: https://facebook.com/shetipradhanofficial\n\n"
TAGS = ' '.join('#' + x.replace(' ', '') for x in ['शेतीप्रधान', 'बाजारभाव', NAME, 'शेतकरी', 'महाराष्ट्र'] + [nm(s['crop']) + 'भाव' for s in SC[:4]] + DS[:4])
# Every price of the region goes in the description, as many as each platform takes (Santy, 1 Jan 2027): main crops first, then the rest.
ORDER = [s['crop'] for s in SC] + sorted((c for c in by if c not in {s['crop'] for s in SC}), key=lambda c: (-len(by[c]), -sum(x['arrival'] for x in by[c])))
def caption(limit, links):
    top = [TITLE, '', 'प्रत्येक बाजार समितीचा स्वतःचा भाव (₹/क्विंटल):', '']
    end = ['', '⏰ हे ' + time_text(AS_H, AS_M) + ' आलेले भाव आहेत; काही बाजारांचे भाव त्यानंतर येतात.', '✅ माल विकण्यापूर्वी आपल्या बाजार समितीत आजचा भाव नक्की तपासा.', '👇 तुमच्या बाजारात भाव किती? कमेंट करा.'] + (['📍 विभागवार रोजचे व्हिडिओ: ' + ', '.join(f'{REGIONS[r][0]} ({HUE[r]})' for r in LIVE)] if len(LIVE) > 1 else []) + ['', 'स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (msamb.com)', '']
    left_ = limit - len('\n'.join(top + end)) - len(links) - len(TAGS) - 2; mid_, n = [], 0
    for c in ORDER:
        xs = sorted(by[c], key=lambda x: -x['arrival'])[:16 if limit < 3000 else 999]; t = f"▪️ {SAY.get(c, c)}: "; m = 0
        for x in xs:
            a = ('' if not m else ', ') + f"{x['market']} {inr(x['modal'])}"
            if len(t) + len(a) + 1 > left_: break
            t += a; m += 1
        if m: mid_.append(t); left_ -= len(t) + 1; n += m
        if m < len(xs): break
    return '\n'.join(top + mid_ + end) + links + TAGS, n
ig, n_ig = caption(2200, LK.format('https://')); yt, n_yt = caption(4900, LK.format('')); fb, n_fb = caption(20000, LK.format('https://')); fbs, _ = caption(3800, LK.format('https://')); ALL = sum(map(len, by.values()))
json.dump(dict(region=A.region, date=day, report_date=REPORT, voice=VOICE, speaker=A.voice if VOICE else None, lines=LINES, markets_shown=len(SHOWN), markets_reported=len(count[day]), crops={s['crop']: day for s in SC}, title=TITLE, instagram=ig, facebook=fb, facebook_short=fbs, prices_total=ALL, prices_in_text=dict(instagram=n_ig, youtube=n_yt, facebook=n_fb),
               yt_title=(TITLE + ' #Shorts')[:100], yt_description=yt, yt_tags=['शेतीप्रधान', 'बाजारभाव', NAME, 'mandi bhav', 'maharashtra mandi'] + [nm(s['crop']) + ' भाव' for s in SC], duration=round(total, 2), as_of=A.as_of, left_out=left), open(os.path.join(OUT, 'post.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', A.region, day, f'{total:.1f}s', 'voice' if VOICE else 'no-voice', f'{len(SHOWN)} of {len(count[day])} markets on screen', {s['crop']: len(s['rows']) for s in SC}, f'prices {ALL}: instagram {n_ig}, youtube {n_yt}, facebook {n_fb}', len(ig), len(yt), len(fb))
