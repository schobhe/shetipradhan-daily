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
 'marathwada': ('मराठवाडा', 'छत्रपती संभाजीनगर|जालना|बीड|लातूर|धाराशिव|नांदेड|परभणी|हिंगोली', 'सोयाबिन|तूर|कापूस|हरभरा|ज्वारी|गहू|मका|बाजरी|कांदा', (150, 58, 16)),
 'vidarbha': ('विदर्भ', 'अकोला|अमरावती|बुलढाणा|यवतमाळ|वाशिम|नागपूर|वर्धा|चंद्रपूर|गडचिरोली|गोंदिया|भंडारा', 'कापूस|सोयाबिन|तूर|हरभरा|भात - धान|गहू|मका|ज्वारी', (18, 78, 140)),
 'nashik': ('नाशिक व खान्देश', 'नाशिक|धुळे|नंदुरबार|जळगाव', 'कांदा|मका|कापूस|सोयाबिन|हरभरा|तूर|गहू|टोमॅटो', (128, 24, 92)),
 'pune': ('पश्चिम महाराष्ट्र', 'पुणे|अहिल्यानगर|सोलापूर|सातारा|सांगली|कोल्हापूर', 'कांदा|तूर|गहू|ज्वारी|सोयाबिन|मका|बटाटा|गुळ', (80, 44, 136)),
 'konkan': ('मुंबई व कोकण', 'मुंबई|ठाणे|पालघर|रायगड|रत्नागिरी', 'कांदा|बटाटा|टोमॅटो|तांदूळ|वांगी|भेडी|काकडी', (12, 92, 104)),
}
# one female voice per region (Santy, 1 Jan 2027), always the same one, so viewers know their region by ear; Sarvam bulbul:v4-flash, Marathi
VOICES = {'marathwada': 'rupali_mr_stories', 'vidarbha': 'neha_mr_narration', 'nashik': 'mrunal_mr_narration', 'pune': 'ritu_mr_narration', 'konkan': 'ishita_mr_conversational'}
SAY = {'सोयाबिन': 'सोयाबीन', 'भात - धान': 'धान', 'भेडी': 'भेंडी'}       # MSAMB spelling -> ours
MSP = {'सोयाबिन': 5708, 'कापूस': 8267, 'तूर': 8450}                     # same as daily_post.py: kharif 2026-27, CCEA 13 May 2026
MASC = {'कांदा', 'कापूस', 'गहू', 'मका', 'हरभरा', 'बटाटा', 'टोमॅटो', 'गुळ', 'तांदूळ'}
FRESH = 'संत्री|मोसंबी|टोमॅटो|कांदा|बटाटा|वांगी|फ्लॉवर|कोबी|मिरची (हिरवी)|भेडी|पालक|मेथी भाजी|कोथिंबिर|काकडी|गाजर|मटार|पपई|पेरु|डाळींब|द्राक्ष|लसूण|आले|शेवगा|गवार'.split('|')
ap = argparse.ArgumentParser(); ap.add_argument('region', choices=REGIONS); ap.add_argument('data'); ap.add_argument('out')
ap.add_argument('--as-of', required=True); ap.add_argument('--report-date'); ap.add_argument('--no-voice', action='store_true'); ap.add_argument('--voice', help='default: the region\'s own voice')
A = ap.parse_args(); A.voice = A.voice or VOICES[A.region]; OUT = A.out; os.makedirs(OUT, exist_ok=True)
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
ROWS = 8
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
FR = sorted(fresh[fc], key=lambda y: (y[0] not in ('संत्री', 'मोसंबी'), -y[1]['arrival']))[:9] if fc and len(fresh[fc]) >= 5 else []
SHOWN = {x['code'] for s in SC for x in s['rows']} | ({fc} if FR else set())
# headline: the biggest move among the 3 busiest markets of the region's 3 main crops (jowar, wheat and the like move with the grade sold)
cand = [(s['crop'], x) for s in SC if s['crop'] in CROPS[:3] for x in s['rows'][:3] if x['pct'] is not None and abs(x['pct']) >= 0.5]
HC, H = max(cand, key=lambda y: abs(y[1]['pct'])) if cand else (SC[0]['crop'], SC[0]['rows'][0]); MOVED, UPW = bool(cand), (H['pct'] or 0) > 0
SC.sort(key=lambda s: s['crop'] != HC)
nm = lambda c: SAY.get(c, c).split(' (')[0]
def verb(c, up, moved=True): return 'भाव स्थिर' if not moved else (('घसरला', 'वाढला') if c in MASC else ('भाव घसरले', 'भाव वाढले'))[up]
say_m = lambda x: x['market'].split(' (')[0]
# ---------------- voice ----------------
def chg(x): n = abs(round(x['pct'] or 0)); return '' if n < 1 else f", {'वाढ' if x['pct'] > 0 else 'घट'} {mrnum(n)} टक्के"
LINES = [f"{NAME} बाजारभाव, {mrday_spoken(day)}. {nm(HC)} {verb(HC, UPW, MOVED)}{'!' if MOVED else '.'} {say_m(H)} बाजारात {mrnum(H['modal'])} रुपये{chg(H)}."]
for s in SC:
    rs = [x for x in s['rows'] if not (s['crop'] == HC and x is H)][:3]
    LINES.append(f"{nm(s['crop'])}: " + ', '.join(f"{say_m(x)} {mrnum(x['modal'])}" for x in rs) + ' रुपये.')
if FR: LINES.append(f"{say_m(FR[0][1])} बाजारात: " + ', '.join(f"{nm(c)} {mrnum(x['modal'])}" for c, x in FR[:4]) + ' रुपये क्विंटल.')
LINES.append('माल विकण्यापूर्वी आपल्या बाजार समितीत भाव नक्की तपासा. तुमच्या बाजारात भाव किती? कमेंट करा. शेतीप्रधानला फॉलो करायला विसरू नका!')
clips, VOICE = [], False
if not A.no_voice:
    try:
        from sarvam_tts import synth
        os.makedirs(os.path.join(OUT, 'voice'), exist_ok=True)
        for i, t in enumerate(LINES):
            p = os.path.join(OUT, 'voice', f'{i}.wav'); open(p, 'wb').write(synth(t, A.voice, pace=1.08)); w = wave.open(p); clips.append((p, w.getnframes() / w.getframerate())); w.close()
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
def page(prog):   # every screen: region name in a full-width band of the region's colour (Santy, 1 Jan 2027), date in the header
    im, d = base(prog, day)
    d.rounded_rectangle([40, 322, 1040, 426], 26, fill=COLOR, outline=YEL, width=4); s = NAME + ' बाजारभाव'
    d.text((540, 373), s, font=fit(d, s, 80, 930), fill=WHITE, anchor='mm'); return im, d
def head(d, im, t, title, ic, sub):
    a = ease(t / 0.45); f = fit(d, title, 78, 760); d.text((60, 476), title, font=f, fill=mix(GOLD, BG, a), anchor='lm'); d.text((60, 549), sub, font=F(32), fill=MUTED, anchor='lm')
    i = icon(ic, 126) if ic else None
    if i: im.paste(i, (890, 436), i)
def foot(d):
    x = 60
    for s, c in (('हिरवा = वाढ', UP), ('लाल = घट', DOWN), ('राखाडी = स्थिर', MUTED)):
        d.rounded_rectangle([x, 1611, x + 34, 1619], 4, fill=c); d.text((x + 46, 1614), s, font=F(28, True), fill=c, anchor='lm'); x += 46 + d.textlength(s, font=F(28, True)) + 36
    d.text((60, 1656), 'बदल: त्याच बाजाराच्या मागील दिवसाशी · स्रोत: MSAMB', font=F(28), fill=MUTED, anchor='lm')
def rows_scene(title, ic, sub, rows, msp=None, top=None):
    def fr(t, prog):
        im, d = page(prog); head(d, im, t, title, ic, sub)
        area = 1016 - (88 if msp else 0); rh = min(126, area // len(rows)); y = 570
        for i, (a, b, x, pi) in enumerate(rows):
            p = ease((t - 0.25 - i * 0.14) / 0.4)
            if p > 0:
                la = Image.new('RGBA', (960, rh), (0, 0, 0, 0)); ld = ImageDraw.Draw(la); m = rh // 2
                ld.rounded_rectangle([0, 4, 960, rh - 4], 22, fill=(255, 255, 255, 26)); ld.rounded_rectangle([0, 4, 12, rh - 4], 5, fill=move_col(x['spark'][-2], x['spark'][-1]) if len(x['spark']) > 1 else MUTED)
                tx = 34
                if pi:
                    pc = icon(pi, rh - 30); tx = rh + 20
                    if pc: ld.rounded_rectangle([24, 10, rh, rh - 10], 18, fill=(240, 246, 236, 255)); la.alpha_composite(pc, (27, 15))
                ld.text((tx, m - 20), a, font=fit(ld, a, 50, 470 - tx), fill=WHITE, anchor='lm'); ld.text((tx, m + 32), b, font=(lambda z: F(z))(next(z for z in range(29, 19, -1) if ld.textlength(b, font=F(z)) < 474 - tx or z == 20)), fill=MUTED, anchor='lm')
                spark(ld, 482, m - 24, 100, 46, x['spark']); ld.text((800, m), '₹' + dev(inr(x['modal'])), font=F(60, True), fill=GOLD, anchor='rm'); change(ld, 826, m, x['pct'], 36)
                la.putalpha(la.getchannel('A').point(lambda q: int(q * p))); im.paste(la, (60 + int(80 * (1 - p)), y), la)
            y += rh
        if msp:
            n = sum(x['modal'] >= msp for _, _, x, _ in rows); d.rounded_rectangle([60, y + 8, 1020, y + 82], 22, fill=mix(WHITE, BG, 0.12))
            d.text((90, y + 46), 'हमीभाव ₹' + dev(inr(msp)) + (' (मध्यम धागा)' if msp == 8267 else ''), font=F(36, True), fill=WHITE, anchor='lm')
            s = f"{dev(n)} पैकी" if 0 else (f"{dev(len(rows))} पैकी {dev(n)} बाजार हमीभावाच्या वर"); d.text((992, y + 46), s, font=fit(d, s, 34, 480), fill=UP if n * 2 >= len(rows) else DOWN, anchor='rm')
        foot(d); return im
    return fr
def outro(t, prog):
    im, d = page(1.0); a = ease(t / .4); b = ease((t - .5) / .4)
    ctext(d, 480, 'हे भाव ' + time_text(AS_H, AS_M), F(52, True), mix(GOLD, BG, a)); ctext(d, 546, 'बाजार समित्यांनी पाठवलेले', F(52, True), mix(GOLD, BG, a)); ctext(d, 622, 'काही बाजारांचे भाव त्यानंतर येतात', F(40), mix(MUTED, BG, a))
    ctext(d, 740, 'माल विकण्यापूर्वी आपल्या बाजार', F(58, True), mix(WHITE, BG, a)); ctext(d, 814, 'समितीत आजचा भाव नक्की तपासा', F(58, True), mix(WHITE, BG, a))
    ctext(d, 950, 'तुमच्या बाजारात भाव किती?', F(64, True), mix(WHITE, BG, b)); ctext(d, 1030, 'कमेंट करा', F(64, True), mix(WHITE, BG, b)); ctext(d, 1160, 'फॉलो करा @shetipradhan', F(66, True), mix(GOLD, BG, b))
    for j, s in enumerate(('रोजचे बाजारभाव', 'शेतीच्या बातम्या', 'जल अभियांत्रिकी', 'नैसर्गिक संसाधन व्यवस्थापन')): ctext(d, 1262 + j * 70, s, F(44), mix(WHITE, BG, b))
    return im
dur = lambda i, lo: max(lo, clips[i][1] + 0.7) if clips else lo
sc = [(lambda t, p: board(t), dur(0, 4.5))]
for i, s in enumerate(SC, 1):
    rs = [(x['market'], ' · '.join(([] if x['district'] == x['market'] else [x['district'].replace('छत्रपती संभाजीनगर', 'छ. संभाजीनगर')]) + ([x['variety'][:14]] if x['variety'] and x['variety'] != 'लोकल' else []) + [f"₹{dev(inr(x['lo']))}–{dev(inr(x['hi']))}"]), x, None) for x in s['rows']]
    sc.append((rows_scene(nm(s['crop']), s['crop'], f"₹/क्विंटल · {dev(s['all'])} पैकी {dev(len(rs))} मोठे बाजार" if s['all'] > len(rs) else f"₹/क्विंटल · {dev(len(rs))} बाजार", rs, MSP.get(s['crop'])), dur(i, 6.0)))
if FR: sc.append((rows_scene(FR[0][1]['market'], None, 'बाजार समिती · भाज्या व फळे · ₹/क्विंटल', [(nm(c) if '(' not in c else 'हिरवी मिरची', f"₹{dev(inr(x['lo']))} ते {dev(inr(x['hi']))}", x, c) for c, x in FR]), dur(len(SC) + 1, 6.0)))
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
def cap(n, k):
    o = [TITLE, '', 'प्रत्येक बाजार समितीचा स्वतःचा भाव (₹/क्विंटल):', '']
    for s in SC: xs = sorted(by[s['crop']], key=lambda x: -x['arrival'])[:n]; o.append(f"▪️ {nm(s['crop'])}: " + ', '.join(f"{x['market']} ₹{inr(x['modal'])}" for x in xs)); o.append('')
    if FR: o += [f"▪️ {FR[0][1]['market']}: " + ', '.join(f"{nm(c)} ₹{inr(x['modal'])}" for c, x in FR[:k]), '']
    return '\n'.join(o + ['⏰ हे ' + time_text(AS_H, AS_M) + ' आलेले भाव आहेत; काही बाजारांचे भाव त्यानंतर येतात.', '✅ माल विकण्यापूर्वी आपल्या बाजार समितीत आजचा भाव नक्की तपासा.', '👇 तुमच्या बाजारात भाव किती? कमेंट करा.', '', 'स्रोत: महाराष्ट्र राज्य कृषी पणन मंडळ (msamb.com)', ''])
LK = "🔔 चॅनेल सबस्क्राइब करा: {}youtube.com/@shetipradhanofficial\n📸 Instagram: https://instagram.com/shetipradhan\n👍 Facebook: https://facebook.com/shetipradhanofficial\n\n"
TAGS = ' '.join('#' + x.replace(' ', '') for x in ['शेतीप्रधान', 'बाजारभाव', NAME, 'शेतकरी', 'महाराष्ट्र'] + [nm(s['crop']) + 'भाव' for s in SC[:4]] + DS[:4])
n = 30
while len(ig := cap(n, 9) + LK.format('https://') + TAGS) > 2200: n -= 1
m = 60
while len(yt := cap(m, 9) + LK.format('') + TAGS) > 4800: m -= 1
json.dump(dict(region=A.region, date=day, report_date=REPORT, voice=VOICE, speaker=A.voice if VOICE else None, lines=LINES, markets_shown=len(SHOWN), markets_reported=len(count[day]), crops={s['crop']: day for s in SC}, title=TITLE, instagram=ig, facebook=cap(m, 9) + LK.format('https://') + TAGS,
               yt_title=(TITLE + ' #Shorts')[:100], yt_description=yt, yt_tags=['शेतीप्रधान', 'बाजारभाव', NAME, 'mandi bhav', 'maharashtra mandi'] + [nm(s['crop']) + ' भाव' for s in SC], duration=round(total, 2), as_of=A.as_of, left_out=left), open(os.path.join(OUT, 'post.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', A.region, day, f'{total:.1f}s', 'voice' if VOICE else 'no-voice', f'{len(SHOWN)} of {len(count[day])} markets on screen', {s['crop']: len(s['rows']) for s in SC}, f'ig={len(ig)}')
