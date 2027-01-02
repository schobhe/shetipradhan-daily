# Shared drawing, Marathi number and date helpers for the region reels (region_post.py). Same look as daily_post.py, copied from it on 1 Jan 2027.
import os, sys, json, math, datetime
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SKILL = os.environ.get('REEL_SKILL') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vendor', 'reelkit')
FB = os.path.join(SKILL, 'assets', 'Mukta-Bold.ttf'); FX = os.path.join(SKILL, 'assets', 'Mukta-ExtraBold.ttf')
LOGO = Image.open(os.path.join(SKILL, 'assets', 'logo.png')).convert('RGBA')
W, H, FPS = 1080, 1920, 30
BG, BG2 = (16, 48, 24), (30, 86, 40)
GOLD, WHITE, MUTED = (247, 196, 38), (255, 255, 255), (196, 222, 194)
UP, DOWN = (84, 240, 112), (255, 100, 86)
MONTHS = ['जानेवारी','फेब्रुवारी','मार्च','एप्रिल','मे','जून','जुलै','ऑगस्ट','सप्टेंबर','ऑक्टोबर','नोव्हेंबर','डिसेंबर']
DEV = str.maketrans('0123456789', '०१२३४५६७८९')
def dev(s): return str(s).translate(DEV)
def inr(v):
    s = str(int(v)); head, tail = s[:-3], s[-3:]
    while len(head) > 2: tail = head[-2:] + ',' + tail; head = head[:-2]
    return (head + ',' + tail) if head else tail
def mrdate(iso): y, m, d = map(int, iso.split('-')); return f'{d} {MONTHS[m-1]} {y}'
def wday(iso): return ['सोमवार', 'मंगळवार', 'बुधवार', 'गुरुवार', 'शुक्रवार', 'शनिवार', 'रविवार'][datetime.date.fromisoformat(iso).weekday()]
def mrday(iso): y, m, d = map(int, iso.split('-')); return f'{d} {MONTHS[m-1]}'
_fc = {}
def F(size, bold=False):
    k = (size, bold)
    if k not in _fc: _fc[k] = ImageFont.truetype(FX if bold else FB, size, layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def mix(c1, c2, a): return tuple(int(c1[i] * a + c2[i] * (1 - a)) for i in range(3))

NAMES = {'जावळा-बाजार': 'जवळा बाजार', 'अहमहपूर': 'अहमदपूर', 'आरमेरी -देसाइगंज': 'देसाईगंज', 'कन्न्ड': 'कन्नड', 'मुल': 'मूल', 'वाशीम': 'वाशिम', 'आंबेजोबाई': 'अंबाजोगाई', 'मंगरुळपीर': 'मंगरूळपीर',
         'चांदूर-रल्वे.': 'चांदूर रेल्वे', 'धामणगाव -रेल्वे': 'धामणगाव रेल्वे', 'परळी-वैजनाथ': 'परळी वैजनाथ', 'नादगाव खांडेश्वर': 'नांदगाव खंडेश्वर', 'पोम्भुर्नी': 'पोंभुर्णा', 'चिमुर': 'चिमूर', 'ब्रम्हपूरी': 'ब्रह्मपुरी',
         'बसमत': 'वसमत', 'मनवत': 'मानवत', 'सेलु': 'सेलू', 'हादगाव': 'हदगाव', 'आखाडाबाळापूर': 'आखाडा बाळापूर', 'झरीझामिणी': 'झरी जामणी', 'कर्जत (अहमहदनगर)': 'कर्जत', 'मुंबई - फ्रुट मार्केट': 'मुंबई फळ बाजार',
         'मुंबई - कांदा बटाटा मार्केट': 'मुंबई कांदा बटाटा', 'अमरावती- फळ आणि भाजीपाला': 'अमरावती भाजीपाला', 'सांगली -फळे भाजीपाला': 'सांगली भाजीपाला'}   # MSAMB spelling -> usual spelling
def short_market(m, code):   # sub-market first, its bajar samiti in brackets: 'जुन्नर -ओतूर' -> 'ओतूर (जुन्नर)'
    if m in NAMES: return NAMES[m]
    p = [x.strip() for x in m.replace('पिंपळगाव(ब)', 'पिंपळगाव').split('-') if x.strip()]
    if len(p) > 1: return f"{' '.join(p[1:]).strip('() ')} ({NAMES.get(p[0], p[0])})"
    return p[0] + (' उपबाजार' if len(code) > 3 else '')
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
BGIMG = Image.new('RGB', (W, H)); _d = ImageDraw.Draw(BGIMG)
for y in range(H): _d.line([(0, y), (W, y)], fill=mix(BG2, BG, y / H))
glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse([-300, -500, W + 300, 700], fill=60)
BGIMG = Image.composite(Image.new('RGB', (W, H), (60, 120, 60)), BGIMG, glow.filter(ImageFilter.GaussianBlur(160)))
LOGO_S = LOGO.resize((124, 124), Image.LANCZOS)
SUB = ["बाजारभाव"]   # small line under the page name; the region reel puts its region here
def base(progress, day):
    im = BGIMG.copy(); d = ImageDraw.Draw(im)
    # Big date on every screen while the prices are read (Santy, 2027-01-01): the day the prices on this screen belong to.
    ds = dev(mrdate(day)); d.rounded_rectangle([520, 200, 1020, 308], 24, fill=(255, 214, 20))
    d.text((770, 255), ds, font=fit(d, ds, 72, 456), fill=(12, 12, 14), anchor='mm')
    im.paste(LOGO_S, (60, 188), LOGO_S)
    d.text((200, 196), 'शेतीप्रधान', font=F(50, True), fill=GOLD)
    d.text((200, 256), SUB[0], font=F(32), fill=MUTED)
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
