# Commodity icons for the reel and the price page (Santy, 1 Jan 2027: every item shows its own picture).
# usage: python3 make_icons.py FLUENT_ICONS_JSON OUT_DIR      (needs playwright + Chrome; run only when an icon changes)
# Two sources: Microsoft Fluent Emoji (MIT) where a correct picture exists, our own drawings for everything else.
# Writes OUT_DIR/<slug>.png (160 px, transparent) and OUT_DIR/map.json {MSAMB commodity name: slug}.
import json, math, os, random, sys
SRC, OUT = sys.argv[1], sys.argv[2]
_n = 0
def hx(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def sh(c, k):   # k > 0 lighter, k < 0 darker
    return '#' + ''.join(f'{int(v + (255 - v) * k if k > 0 else v * (1 + k)):02x}' for v in hx(c))
def grad(c, hi=.45, lo=-.28):
    global _n; _n += 1
    return f'g{_n}', f'<radialGradient id="g{_n}" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="{sh(c, hi)}"/><stop offset=".5" stop-color="{c}"/><stop offset="1" stop-color="{sh(c, lo)}"/></radialGradient>'
def el(cx, cy, rx, ry, c, rot=0, **k):
    i, g = grad(c, **k); return f'{g}<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx}" ry="{ry}" transform="rotate({rot:.0f} {cx:.1f} {cy:.1f})" fill="url(#{i})"/>'
def path(d, c, **k): i, g = grad(c, **k); return f'{g}<path d="{d}" fill="url(#{i})"/>'
def line(d, c, w): return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
PILE = [(20, 78), (40, 81), (60, 81), (80, 78), (30, 62), (50, 64), (70, 62), (40, 46), (60, 46), (50, 30)]
def seeds(c, kind='round', c2=None):
    s, rnd = '', random.Random(5)
    for n, (x, y) in enumerate(PILE):
        col, r = (c2 if c2 and n % 3 == 1 else c), rnd.uniform(-40, 40)
        if kind == 'round': s += el(x, y, 12, 11.4, col)
        elif kind == 'oval': s += el(x, y, 13.5, 9.5, col, r)
        elif kind == 'bean': s += el(x, y, 14, 9, col, r) + f'<ellipse cx="{x}" cy="{y-3}" rx="4" ry="1.7" fill="#fff" opacity=".9" transform="rotate({r:.0f} {x} {y})"/>'
        elif kind == 'split': s += el(x, y, 13, 10.5, sh(col, -.22), r) + el(x, y - 1.5, 10.5, 7.6, sh(col, .18), r)
        elif kind == 'chana': s += f'<g transform="rotate({r:.0f} {x} {y})">' + path(f'M{x-12} {y} C{x-12} {y-14} {x+6} {y-15} {x+9} {y-7} L{x+15} {y-6} L{x+11} {y} C{x+12} {y+13} {x-12} {y+14} {x-12} {y}Z', col) + line(f'M{x-3} {y-9} C{x+1} {y-3} {x+1} {y+4} {x-3} {y+9}', sh(col, -.35), 1.4) + '</g>'
        elif kind == 'grain': s += el(x, y, 15, 6.5, col, r) + f'<path d="M{x-11} {y}H{x+11}" stroke="{sh(col,-.35)}" stroke-width="1.3" transform="rotate({r:.0f} {x} {y})"/>'
    return s
def small(c, r=5.2, sc=1.0):
    s, rnd = '', random.Random(3)
    for row in range(8):
        w = 42 - row * 5.2
        for k in range(int(w * 2 / (r * 1.75)) + 1):
            s += el(50 - w + k * r * 1.75 + rnd.uniform(-1, 1), 84 - row * r * 1.5, r, r * sc, c if rnd.random() > .25 else sh(c, .15), rnd.uniform(-40, 40))
    return s
def leaf(x, y, L, w, a, c):   # leaf from its base, pointing at angle a (degrees, 0 = up)
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({a:.0f})">' + path(f'M0 0 C{-w} {-L*.3} {-w*.8} {-L*.8} 0 {-L} C{w*.8} {-L*.8} {w} {-L*.3} 0 0Z', c) + line(f'M0 0V{-L*.8:.1f}', sh(c, .4), 1.3) + '</g>'
def bunch(c, kind='broad', stem=None):
    s, st = '', stem or sh(c, .35)
    A = [-44, 44, -30, 30, -15, 15, 0]
    for a in A:
        t = math.radians(a); L = 50 if abs(a) < 40 else 44; x, y = 50 + math.sin(t) * L, 78 - math.cos(t) * L
        s += line(f'M{50 + a*.1:.1f} 94 L50 78 L{x:.1f} {y:.1f}', st, 3)
        if kind == 'broad': s += leaf(50 + math.sin(t) * 20, 78 - math.cos(t) * 20, 48, 14, a, c)
        elif kind == 'tri':
            for b in (-70, 70, 0): s += leaf(x, y + 4, 19, 9, a + b, c)
            s += leaf(50 + math.sin(t) * 28, 78 - math.cos(t) * 28, 15, 7, a + 60, c)
        elif kind == 'lobed':
            for dx, dy in ((-7, 2), (7, 2), (0, -6), (-4, -12), (5, -11)): s += el(x + dx, y + dy, 7, 6.5, c)
        elif kind == 'feather':
            for q in (.45, .62, .79, .96, 1.12):
                px, py = 50 + math.sin(t) * L * q, 78 - math.cos(t) * L * q
                for b in (-45, 45):
                    u = math.radians(a + b); s += line(f'M{px:.1f} {py:.1f} l{math.sin(u)*12:.1f} {-math.cos(u)*12:.1f}', c, 2.2)
        elif kind == 'small':
            for q in (.5, .7, .9, 1.08):
                for b in (-60, 60): s += leaf(50 + math.sin(t) * L * q, 78 - math.cos(t) * L * q, 13, 5, a + b, c)
    return s + f'<rect x="40" y="76" width="20" height="7" rx="3.5" fill="#c9923e"/>'
def gourd(c, L=86, w=15, rib=None, bump=False, curve=6, neck=1.0):
    h = L / 2
    d = f'M0 {-h} C{w*neck} {-h} {w*neck} {-h*.4} {w+curve*.2} 0 C{w+curve*.3} {h*.7} {w*.6} {h} 0 {h} C{-w*.7} {h} {-w} {h*.6} {-w} 0 C{-w} {-h*.4} {-w*neck} {-h} 0 {-h}Z'
    s = '<g transform="translate(50 52) rotate(42)">' + line(f'M0 {-h+2}V{-h-7}', '#5d7a2c', 5) + path(d, c)
    if rib: s += ''.join(line(f'M{w*q*.7:.1f} {-h*.82:.1f} C{w*q*1.15:.1f} {-h*.3:.1f} {w*q*1.15:.1f} {h*.4:.1f} {w*q*.6:.1f} {h*.86:.1f}', rib, 2) for q in (-.7, 0, .7))
    if bump:
        r = random.Random(2)
        s += ''.join(el(r.uniform(-w * .75, w * .75), -h * .8 + i * h * 1.6 / 26, 2.8, 2.8, sh(c, .12)) for i in range(27))
    return s + '</g>'
def pods(c, n=5, w=6, bumps=True):
    s = ''
    for i in range(n):
        a = -30 + i * 60 / (n - 1)
        s += f'<g transform="rotate({a:.0f} 50 96)">' + line('M50 88 C44 62 44 36 51 10', sh(c, -.25), w + 1.6) + line('M49.4 87 C43.4 62 43.4 36 50.4 11', c, w - .6)
        if bumps: s += ''.join(f'<ellipse cx="{45.3 + abs(y-49)*.07:.1f}" cy="{y}" rx="1.6" ry="3.4" fill="{sh(c,.35)}"/>' for y in range(24, 82, 11))
        s += '</g>'
    return s
def tops(x=50, y=30, c='#3f9a3c'): return ''.join(leaf(x, y, 28, 8, a, c) for a in (-38, 38, 0))
def root(c, kind='round'):
    return tops(50, 36) + (el(50, 60, 28, 26, c) + path('M43 84 C47 90 49 94 50 99 C51 94 53 90 57 84Z', c) + line('M30 52 C40 46 60 46 70 52', sh(c, -.25), 1.6) if kind == 'round'
                           else path('M36 36 C36 28 64 28 64 36 C64 62 56 82 50 98 C44 82 36 62 36 36Z', c, lo=-.14))
def fruit(c, extra='', rx=35, ry=34, top=True): return el(50, 55, rx, ry, c) + extra + ((line('M50 24 C50 17 52 13 56 10', '#7a5a2c', 4) + leaf(53, 18, 24, 8, 66, '#4a9a3a')) if top else '')
def bumpy(c, rx=36, ry=34):
    s = el(50, 56, rx, ry, sh(c, -.25))
    for j, y in enumerate(range(28, 88, 11)):
        hw = rx * math.sqrt(max(0, 1 - ((y - 56) / ry) ** 2)); n = max(1, round(hw * 2 / 13))
        for k in range(n): s += el(50 - hw + (k + .5) * 2 * hw / n, y, 7.4, 6.6, c)
    return s + line('M50 24V12', '#7a5a2c', 4)
def half(c, flesh, seed, ring=True, x=50, y=56, rx=26, ry=36, rot=28, n=9, core='#00000000', sr=3.4):
    s = f'<g transform="rotate({rot} {x} {y})">' + el(x, y, rx, ry, c) + el(x, y, rx - 4, ry - 4, flesh, hi=.2, lo=-.08) + f'<ellipse cx="{x}" cy="{y}" rx="{rx*.42:.1f}" ry="{ry*.55:.1f}" fill="{core}"/>'
    for i in range(n): a = i / n * 6.283; s += el(x + math.cos(a) * rx * .28, y + math.sin(a) * ry * .42, sr, sr, seed)
    return s + '</g>'
def citrus(c, flesh):
    s = el(38, 46, 30, 29, c) + el(62, 64, 29, 29, c) + f'<circle cx="62" cy="64" r="25" fill="#fffbe6"/>'
    for i in range(8):
        a, b = math.radians(i * 45 + 4), math.radians(i * 45 + 41); s += f'<path d="M{62+math.cos((a+b)/2)*3:.1f} {64+math.sin((a+b)/2)*3:.1f} L{62+math.cos(a)*22:.1f} {64+math.sin(a)*22:.1f} A22 22 0 0 1 {62+math.cos(b)*22:.1f} {64+math.sin(b)*22:.1f}Z" fill="{flesh}"/>'
    return s
def ear(c, kind):
    s = line('M50 98 C50 80 50 60 50 40', '#8fa04a', 4) + leaf(50, 88, 40, 6, 52, '#6fa044') + leaf(50, 92, 36, 6, -54, '#6fa044')
    if kind == 'wheat':
        for i in range(6):
            y = 64 - i * 9
            for q in (-1, 1): s += line(f'M{50+q*6} {y-4} L{50+q*20} {y-30}', sh(c, .2), 1.3) + el(50 + q * 7, y, 5, 8.5, c, q * 28)
        return s + el(50, 10, 5, 8.5, c)
    r = random.Random(4)
    if kind == 'jowar': pts = [(50 + math.cos(a) * 23 * q, 34 + math.sin(a) * 29 * q) for q in (1, .7, .38, 0) for a in [k / 14 * 6.283 for k in range(14)]]; rad = 5.4
    else: pts = [(50 + x, y) for y in range(70, 6, -5) for x in (-10, -5, 0, 5, 10)]; rad = 3.7
    return s + ''.join(el(x + r.uniform(-1, 1), y + r.uniform(-1, 1), rad, rad, c if r.random() > .3 else sh(c, .2)) for x, y in pts)
def flower(c, n=12, mid='#f0b020', L=34, w=8, rings=1, mr=11):
    s = ''.join(f'<g transform="rotate({i*360/n + q*360/n/2:.1f} 50 50)">' + el(50, 50 - L * (1 - q * .28) * .62, w * (1 - q * .15), L * (1 - q * .25) * .5, sh(c, q * .14)) + '</g>' for q in range(rings) for i in range(n))
    return s + el(50, 50, mr, mr, mid)
def spike(c): return line('M50 98V20', '#5c9a3c', 4) + leaf(50, 96, 46, 6, 24, '#5c9a3c') + ''.join(el(50 + q * 9, 74 - i * 11, 9 - i * .8, 7.5 - i * .6, c, q * 25) for i in range(6) for q in (-1, 1)) + el(50, 9, 4, 6, c)
D = {}
def add(slug, names, art): D[slug] = (names.split('|'), art)
# --- pulses
add('tur', 'तूर', seeds('#b5602e', 'round', '#d8b07c')); add('tur_dal', 'तूर डाळ', seeds('#f2b21c', 'split'))
add('chana', 'हरभरा', seeds('#b9793c', 'chana')); add('chana_dal', 'हरभरा डाळ', seeds('#f5c542', 'split'))
add('moong', 'मूग', seeds('#5f9a34', 'bean')); add('moong_dal', 'मूग डाळ', seeds('#f7d95c', 'split'))
add('udid', 'उडीद', seeds('#3b3836', 'bean')); add('udid_dal', 'उडीद डाळ', seeds('#efe6cf', 'split'))
add('masoor', 'मसूर', seeds('#8a5138', 'round')); add('masoor_dal', 'मसूर डाळ', seeds('#f07f45', 'split'))
add('matki', 'मटकी', seeds('#a5713a', 'oval')); add('kulith', 'कुलथी', seeds('#9a4f35', 'oval', '#b98157')); add('vatana', 'वाटाणा', seeds('#d9cf8a', 'round'))
add('chavli_seed', 'चवळी बी', seeds('#ead7ad', 'bean')); add('val', 'वाल|पावटा|डबल बी', seeds('#e9dfc4', 'oval'))
# --- oilseeds
add('soybean', 'सोयाबिन', seeds('#e8cf86', 'round')); add('til', 'तील', small('#efe3c4', 4.6, .62)); add('mustard', 'मोहरी|सरसव', small('#7a4a24', 4.4)); add('safflower', 'करडई', seeds('#f0ebe0', 'oval'))
# --- grain
add('wheat', 'गहू|खपली', ear('#dda23a', 'wheat')); add('jowar', 'ज्वारी', ear('#efe0b0', 'jowar')); add('bajra', 'बाजरी', ear('#a9a878', 'bajra'))
add('rice', 'तांदूळ', seeds('#e2d3a6', 'grain')); add('nachni', 'नाचणी/ नागली', small('#8a3b26')); add('bhagar', 'भगर', small('#e6d8ae', 4.4)); add('rajgira', 'राजगिरा', small('#e8d3a0', 3.9))
# --- cash crops
COT = line('M50 98V72', '#7a5a34', 5) + ''.join(leaf(50, 78, 42, 10, a, '#8a6338') for a in (-88, 88, -128, 128)) + ''.join(el(x, y, r, r, '#f7f8fb', lo=-.14) for x, y, r in ((33, 50, 20), (67, 50, 20), (50, 32, 20), (50, 60, 20), (40, 40, 15), (62, 38, 15)))
add('cotton', 'कापूस', COT)
add('sugarcane', 'उस', ''.join(f'<g transform="rotate({a} 50 98)">' + line('M50 92V14', '#7f9a3a', 12) + line('M48 92V14', '#a8c25a', 5) + ''.join(line(f'M44 {y}H56', '#5f7428', 2.6) for y in (30, 48, 66, 82)) + leaf(50, 16, 24, 5, 30, '#4f9a3a') + leaf(50, 16, 24, 5, -30, '#4f9a3a') + '</g>' for a in (-20, 20, 0)))
add('gul', 'गुळ', path('M14 56 L50 40 L88 54 L88 78 L52 94 L14 80Z', '#b46a20') + path('M14 56 L50 40 L88 54 L52 70Z', '#e0a04a', hi=.25, lo=-.1) + path('M34 36 L54 27 L74 35 L74 47 L54 56 L34 48Z', '#a85f1c') + path('M34 36 L54 27 L74 35 L54 44Z', '#e5aa58', hi=.25, lo=-.1))
add('sugar', 'साखर', ''.join(path(f'M{x} {y} l17 -8 l17 8 v17 l-17 8 l-17 -8Z', '#e6ebf2', lo=-.12) + path(f'M{x} {y} l17 -8 l17 8 l-17 8Z', '#ffffff', lo=-.03) for x, y in ((14, 62), (52, 62), (33, 34))))
add('sabudana', 'साबुदाणा', small('#dfe1e0', 6.4)); add('kadba', 'कडबा', ''.join(line(f'M{50+a*.25:.0f} 94 L{50+a} 10', c, 5) for a, c in zip((-36, -27, -18, -9, 0, 9, 18, 27, 36), ('#c9a850', '#dcc070', '#b9963e') * 3)) + '<rect x="33" y="56" width="34" height="9" rx="4" fill="#8a5a2a"/>')
add('cocoon', 'रेशीम कोष', ''.join(el(x, y, 20, 13, '#f3ead0', r) for x, y, r in ((32, 66, -20), (66, 68, 24), (50, 42, 5))))
# --- leafy
add('spinach', 'पालक|चंदन बटवा|चाकवत', bunch('#2f8a35')); add('methi', 'मेथी भाजी|चिवचिव|हरभरा (भाजी)|तूर भाजी', bunch('#3f9a3a', 'tri')); add('coriander', 'कोथिंबिर|चवळी (पाला)|वाल भाजी', bunch('#45a53c', 'lobed')); add('dill', 'शेपू', bunch('#3a8f45', 'feather'))
add('pudina', 'पुदिना|कढिपत्ता', bunch('#2f8f4c', 'small')); add('ambadi', 'अंबाडी भाजी|आंबट चुका|करडई (भाजी)|राई(मोहरी भाजी)', bunch('#4c9636', 'broad', '#a8425a')); add('tandulja', 'तांदुळजा', bunch('#5a9a3c', 'broad', '#c05a7a'))
add('harbhara_pendi', 'हरभरा (पेंडी)', bunch('#5aa53c', 'small') + ''.join(el(x, y, 6, 5, '#9ccf5a') for x, y in ((28, 48), (44, 36), (60, 46), (72, 40), (52, 58))))
add('spring_onion', 'कांदा पात', ''.join(f'<g transform="rotate({a} 50 84)">' + line('M50 76 C49 50 49 30 50 8', '#3c9a3e', 7) + line('M50 82V58', '#eef4e0', 7) + el(50, 86, 7.5, 8, '#fbfbf4', lo=-.12) + '</g>' for a in (-26, 26, -13, 13, 0)) + '<rect x="33" y="60" width="34" height="6" rx="3" fill="#c9923e"/>')
add('lettuce', 'आईसबर्ग|सॅलड|पोकचा', ''.join(leaf(50, 90, 74, 24, a, c) for a, c in ((-48, '#6ab53f'), (48, '#6ab53f'), (-24, '#86c955'), (24, '#86c955'), (0, '#a5dc74'))))
# --- vegetables
add('cauliflower', 'फ्लॉवर', ''.join(leaf(50, 92, 66, 20, a, '#5aa63e') for a in (-66, 66, -40, 40)) + ''.join(el(x, y, r, r, '#fbf6e2', lo=-.16) for x, y, r in ((30, 50, 15), (70, 50, 15), (50, 34, 17), (38, 38, 13), (62, 38, 13), (50, 56, 18), (36, 62, 12), (64, 62, 12))))
add('cabbage', 'कोबी|चायना कोबी', ''.join(leaf(50, 94, 70, 26, a, '#5fae4a') for a in (-58, 58)) + el(50, 54, 36, 35, '#a4d672') + line('M50 88C50 64 50 44 50 24 M50 72C38 62 30 54 24 42 M50 72C62 62 70 54 76 42 M50 52C43 46 39 40 36 32 M50 52C57 46 61 40 64 32', '#dff2c4', 2.6))
OK = lambda x, a: f'<g transform="rotate({a} {x} 88)">' + path(f'M{x-10} 30 C{x-11} 60 {x-3} 82 {x} 96 C{x+3} 82 {x+11} 60 {x+10} 30Z', '#5aa03a') + line(f'M{x-4} 32 C{x-4} 58 {x-1} 76 {x} 88 M{x+4} 32 C{x+4} 58 {x+1} 76 {x} 88', '#8cc864', 1.8) + path(f'M{x-11} 32 C{x-11} 22 {x-4} 24 {x-3} 12 H{x+3} C{x+4} 24 {x+11} 22 {x+11} 32Z', '#3f7d2c') + '</g>'
add('okra', 'भेडी', OK(50, -32) + OK(50, 32) + OK(50, 0)); add('karela', 'कारली', gourd('#4a9a38', 84, 15, bump=True)); add('dudhi', 'दुधी भोपळा', gourd('#a3cf6a', 88, 19, neck=.62)); add('dodka', 'दोडका (शिराळी)', gourd('#4f9440', 88, 14, rib='#2f6a28')); add('ghosali', 'घोसाळी (भाजी)', gourd('#6fae48', 88, 14, rib='#8fca66')); add('padwal', 'पडवळ', gourd('#8fc27a', 94, 9, rib='#e2f2d4'))
add('tondli', 'तोंडली|परवर', ''.join(f'<g transform="translate({x} {y}) rotate({a}) scale(.56)">' + el(0, 0, 21, 44, '#4f9a3c') + line('M-8 -32C-13 -10 -13 12 -8 32 M6 -36C9 -12 9 14 6 34', '#b6dc8c', 2.6) + '</g>' for x, y, a in ((30, 54, -24), (70, 54, 24), (50, 52, 0))))
add('drumstick', 'शेवगा|मुळाशेंगा', ''.join(f'<g transform="rotate({a} 50 50)">' + line('M50 4V96', '#3f7a30', 8) + line('M49 4V96', '#7db35a', 3.4) + ''.join(line(f'M46 {y}H54', '#3f7a30', 1.4) for y in range(14, 92, 11)) + '</g>' for a in (28, 42, 56)))
add('gavar', 'गवार', pods('#5fa040', 7, 5)); add('beans', 'घेवडा|फरस बी|फरशी', pods('#4f9a3c', 5, 7.5)); add('chavli_pod', 'चवळी (शेंगा)', pods('#86b85a', 6, 4.6, False)); add('valpapdi', 'वाल पापडी|वालवड|पावटा (भाजी)', pods('#74b04a', 4, 13))
add('beet', 'बीट', root('#9c1f4c')); add('radish', 'मुळा', root('#f4f2ea', 'long')); add('turnip', 'सलगम', root('#d9a0c0')); add('navalkol', 'नवलकोल', root('#a8d47a'))
PUMP = lambda c: ''.join(el(x, 58, rx, 31, c) for x, rx in ((24, 15), (76, 15), (35, 17), (65, 17), (50, 17))) + line('M50 30C50 20 54 16 58 12', '#5f8a34', 7)
add('pumpkin', 'भोपळा', PUMP('#e8882c')); add('kohala', 'कोहळा', fruit('#b9d3a4', rx=42, ry=32)); add('dhemse', 'ढेमसे', fruit('#8cc05a', line('M50 24C38 40 38 70 50 88 M50 24C62 40 62 70 50 88 M28 36C22 52 24 68 32 78 M72 36C78 52 76 68 68 78', '#c8e6a4', 2)))
add('ratali', 'रताळी', gourd('#b8556a', 78, 18, rib='#9a4056')); add('suran', 'सुरण|अर्वी', bumpy('#9a7350', 40, 30)); add('capsicum_y', 'ढोबळी मिरची (पिवळी)', None); add('zucchini', 'झुचीनी', gourd('#3f8034', 86, 13, rib='#6fae54'))
CH = lambda x, a: f'<g transform="rotate({a} {x} 50)">' + path(f'M{x-9} 24 C{x-10} 52 {x-6} 74 {x+8} 95 C{x+4} 74 {x+10} 52 {x+9} 24Z', '#3f9a2e') + path(f'M{x-10} 27 C{x-10} 17 {x+10} 17 {x+10} 27 C{x+4} 24 {x-4} 24 {x-10} 27Z', '#6b8f2c') + line(f'M{x} 20 C{x} 13 {x+2} 9 {x+6} 5', '#6b8f2c', 4) + '</g>'
add('chilli_green', 'मिरची (हिरवी)|पिकेडोर', CH(30, 14) + CH(70, 14) + CH(50, 14))
# --- fruit
POM = el(40, 50, 31, 31, '#c81e3a') + path('M32 22 L28 8 L37 14 L42 5 L46 14 L55 9 L50 23Z', '#b01a34') + el(66, 66, 28, 28, '#d8344a') + '<circle cx="66" cy="66" r="23.5" fill="#fbe9c8"/>' + ''.join(el(66 + math.cos(a) * r, 66 + math.sin(a) * r, 4.6, 4.6, '#c4102e') for r, k in ((17, 11), (8.5, 6), (0, 1)) for a in [i / k * 6.283 for i in range(k)])
add('pomegranate', 'डाळींब', POM); add('papaya', 'पपई|पपई (भाजी)', half('#f0a028', '#f98a3a', '#2c2a26', n=12, rx=28, ry=42, core='#f7c08a')); add('guava', 'पेरु', el(36, 46, 29, 31, '#a9cf58') + half('#a9cf58', '#f59aa0', '#f6e6c0', x=64, y=64, rx=27, ry=29, rot=0, n=10, sr=2.6))
add('chikoo', 'चिकु|कवठ', el(36, 48, 28, 29, '#a8743f') + half('#a8743f', '#d99a5e', '#2b1c12', x=65, y=63, rx=28, ry=28, rot=0, n=3, sr=5)); add('sitaphal', 'सिताफळ', bumpy('#97c468')); add('ramphal', 'रामफळ', fruit('#d98a5a')); add('ber', 'बोर', ''.join(el(x, y, 17, 19, c) + line(f'M{x} {y-18}v-8', '#7a5a2c', 2.6) for x, y, c in ((30, 46, '#b9c84a'), (68, 44, '#a8622c'), (28, 76, '#9a5426'), (50, 66, '#c9d05a'), (74, 76, '#b9c84a'))))
add('mosambi', 'मोसंबी', citrus('#b9cc3c', '#f0e27a')); add('orange', 'संत्री', citrus('#f58a1c', '#fba640')); add('anjir', 'अंजीर|अंजीर (सुके)', path('M34 12 C38 24 62 40 62 62 C62 80 50 90 36 90 C20 90 8 80 8 64 C8 42 30 26 34 12Z', '#6b3a72') + half('#6b3a72', '#e8708a', '#f7dca0', x=68, y=66, rx=25, ry=25, rot=0, n=12, sr=2.2))
add('amla', 'आवळा', fruit('#c3da72', line('M50 22C40 40 40 70 50 88 M50 22C60 40 60 70 50 88 M28 32C20 48 22 66 32 80 M72 32C80 48 78 66 68 80', '#9dba4e', 1.8))); add('dragonfruit', 'ड्रॅगन फ्रुट', el(50, 56, 30, 36, '#e2357e') + ''.join(leaf(50 + x, y, 22, 6, a, '#7fbf4a') for x, y, a in ((-20, 50, -40), (20, 50, 40), (-16, 74, -46), (16, 74, 46), (0, 62, 0), (-8, 34, -18), (8, 34, 18), (0, 28, 0))))
add('jackfruit', 'फणस|फणस (भाजी)', bumpy('#b9b64a', 33, 38)); add('shahale', 'शहाळे', el(50, 60, 34, 33, '#6fb04a') + el(50, 36, 20, 8, '#f4efd8', hi=.3, lo=-.1) + line('M54 36 L66 6', '#e0384a', 5)); add('plum', 'प्लम', fruit('#7a2c5e')); add('rawbanana', 'केळी (कच्ची)', None); add('kairi', 'कैरी', fruit('#7ab648', rx=30, ry=35))
# --- spices, dry fruit
add('turmeric', 'हळद/ हळकुंड', ''.join(el(x, y, rx, ry, '#e09a1c', a) for x, y, rx, ry, a in ((50, 52, 34, 13, -28), (34, 38, 20, 9, 38), (66, 66, 20, 9, 40), (74, 40, 15, 8, -70), (30, 70, 15, 8, -60))) + line('M30 62l4 7 M42 54l4 8 M56 46l4 8 M67 38l4 7', '#a86a10', 2))
add('dhane', 'धने', seeds('#c9a35c', 'round')); add('jeere', 'जिरे|बडिशेप|ओवा', seeds('#a88a52', 'grain')); add('methi_seed', 'मेथी बी', seeds('#d6a234', 'oval')); add('pepper', 'मिरे', seeds('#4a3a34', 'round')); add('velchi', 'वेलची', seeds('#9cc06a', 'grain')); add('dalchini', 'दालचिनी', ''.join(f'<g transform="rotate({a} 50 50)">' + line('M50 8V92', '#8a4a24', 15) + line('M47 8V92', '#b97040', 6) + '</g>' for a in (30, 48, 66))); add('chinch', 'चिंच', pods('#9a5a2e', 3, 15))
add('kaju', 'काजू', ''.join(f'<g transform="translate({x} {y}) rotate({a})">' + line('M-16 8C-14 -14 14 -14 16 8', '#d9b57c', 16) + line('M-15 5C-12 -13 11 -13 14 4', '#f3dcae', 8) + '</g>' for x, y, a in ((30, 40, -20), (70, 46, 40), (48, 74, 10)))); add('badam', 'बदाम', ''.join(f'<g transform="translate({x} {y}) rotate({a})">' + path('M0 -26C16 -12 15 18 0 22C-15 18 -16 -12 0 -26Z', '#a8622e') + line('M-5 -12C-7 0 -6 8 -4 14 M5 -12C7 0 6 8 4 14', '#7f4318', 1.6) + '</g>' for x, y, a in ((30, 40, -30), (70, 42, 30), (50, 70, 80)))); add('pista', 'पिस्ता', seeds('#a9bf62', 'bean')); add('bedana', 'बेदाणा', seeds('#b98a3a', 'oval')); add('supari', 'सुपारी', seeds('#a5683a', 'round'))
# --- flowers
add('shevanti', 'शेवंती|अस्टर', flower('#f2c21c', 20, '#e0981a', 40, 5, 2, 8)); add('zendu', 'झेंडू', flower('#f58a14', 16, '#e06a0c', 42, 9, 3, 7)); add('gerbera', 'जरबेरा', flower('#e8406a', 18, '#5a2c1c', 42, 5.5, 1, 12)); add('chafa', 'चाफा', flower('#fbf3dc', 5, '#f5bb28', 42, 15, 1, 8)); add('carnation', 'कार्नेशन|बिजली|तुळजापुरी', flower('#e0609a', 13, '#c03a78', 40, 10, 3, 5)); add('nishigandh', 'गुलछडी/निशिगंध|कागडा', spike('#f4f4ea')); add('gladio', 'ग्लॅडीओ', spike('#ee6a4a')); add('gypsy', 'जिप्सि|गोल्डन / डि.जी|गलटॅाप', bunch('#7aa86a', 'feather') + ''.join(el(x, y, 4.5, 4.5, '#ffffff', lo=-.1) for x, y in ((20, 40), (32, 26), (44, 18), (58, 20), (70, 28), (80, 42), (36, 42), (52, 36), (66, 44))))
FLU = {'onion': ('onion', 'कांदा'), 'potato': ('potato', 'बटाटा'), 'tomato': ('tomato', 'टोमॅटो|चेरी टोमॅटो'), 'brinjal': ('eggplant', 'वांगी'), 'chilli_red': ('hot-pepper', 'मिरची (लाल)'), 'capsicum': ('bell-pepper', 'ढोवळी मिरची'), 'capsicum_red': ('bell-pepper#r', 'ढोबळी मिरची (लाल)'), 'capsicum_y': ('bell-pepper#y', 'ढोबळी मिरची (पिवळी)'),
 'cucumber': ('cucumber', 'काकडी'), 'carrot': ('carrot', 'गाजर'), 'ginger': ('ginger-root', 'आले|आले (सुंठ)'), 'garlic': ('garlic', 'लसूण|लसूण (सुका)|चायनिझ लसूण'), 'matar': ('pea-pod', 'मटार'), 'lemon': ('lemon', 'लिंबू'), 'maize': ('ear-of-corn', 'मका|मका (कणीस)|बेबी कॉर्न'), 'paddy': ('sheaf-of-rice', 'भात - धान'), 'mushroom': ('brown-mushroom', 'मशरुम'), 'broccoli': ('broccoli', 'ब्रोकोली'), 'groundnut': ('peanuts', 'शेंगदाणे|भुईमुग शेंग (सुकी)|भुईमुग शेंग (ओली)'),
 'sunflower': ('sunflower', 'सुर्यफुल'), 'banana': ('banana', 'केळी'), 'rawbanana': ('banana#g', 'केळी (कच्ची)'), 'grapes': ('grapes', 'द्राक्ष'), 'apple': ('red-apple', 'सफरचंद'), 'watermelon': ('watermelon', 'कलिंगड|टरबूज'), 'muskmelon': ('melon', 'खरबुज'), 'pineapple': ('pineapple', 'अननस'), 'mango': ('mango', 'आंबा'), 'strawberry': ('strawberry', 'स्ट्रॉबेरी'), 'avocado': ('avocado', 'अवाकाडो'), 'pear': ('pear', 'पेअर'), 'coconut': ('coconut', 'नारळ'),
 'rose': ('rose', 'गुलाब'), 'jaswand': ('hibiscus', 'जास्वंद'), 'ghee': ('butter', 'तूप'), 'cow': ('cow', 'गाय|कालवड'), 'buffalo': ('water-buffalo', 'म्हैस|रेडा'), 'ox': ('ox', 'बैल'), 'goat': ('goat', 'बकरा|बोकड|शेळ्या')}
HUE = {'onion': 'hue-rotate(-52deg) saturate(1.25) brightness(.86)', 'rawbanana': 'hue-rotate(45deg) saturate(.9)', 'capsicum_red': 'hue-rotate(-95deg) saturate(1.2)', 'capsicum_y': 'hue-rotate(-50deg) brightness(1.35)'}
J = json.load(open(SRC))
svgs, mp = {}, {}
for s, (names, art) in D.items():
    if art is None: continue
    svgs[s] = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{'-16 -8 132 132' if s in ('lettuce', 'cabbage', 'cauliflower') else '-3 -3 106 106'}" width="160" height="160">{art}</svg>'
    for n in names: mp[n] = s
for s, (k, names) in FLU.items():
    k = k.split('#')[0]; i = J['icons'][k]; w = i.get('width', J.get('width', 32))
    svgs[s] = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {w}" width="160" height="160" style="filter:{HUE.get(s, "none")}">{i["body"]}</svg>'
    for n in names.split('|'): mp[n] = s
from playwright.sync_api import sync_playwright
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox']); pg = b.new_page(viewport={'width': 160, 'height': 160})
    for s, v in svgs.items():
        pg.set_content(f'<body style="margin:0;background:transparent">{v}</body>'); pg.screenshot(path=os.path.join(OUT, s + '.png'), omit_background=True)
    b.close()
json.dump(mp, open(os.path.join(OUT, 'map.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
print(len(svgs), 'icons for', len(mp), 'commodities')
