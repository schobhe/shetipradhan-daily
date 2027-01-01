# Backup prices for a day when MSAMB gives none (Santy, 1 Jan 2027: "please add"). Turns the Agmarknet record (fetch_agmarknet.py) into the
# price file daily_post.py reads, for onion, soybean, cotton and tur. Every price, past days too, is Agmarknet's own, so a change always
# compares a market with itself in the same source. Never save the result as docs/prices.csv: the price page is MSAMB only.
# usage: python3 -I agmarknet_prices.py history/agmarknet_daily.csv docs/prices.csv out.csv YYYY-MM-DD
#        exit 1 (no file) unless at least 3 crops have 3 markets or more on that day; then there is no reel, as on a closed day
import csv, sys, collections
AGM, OLD, OUT, DAY = sys.argv[1:5]
RANGE = {'onion': (300, 15000), 'soybean': (3000, 12000), 'cotton': (4000, 15000), 'tur': (4000, 15000)}
M = {   # crop: {Agmarknet market: our name}; the markets of the normal reel first, then a few more in case some are missing. Names checked against MSAMB prices.
 'onion': {'APMC Lasalgaon': 'लासलगाव', 'APMC Pimpalgaon Baswant': 'पिंपळगाव बसवंत', 'APMC Pune': 'पुणे', 'APMC Solapur': 'सोलापूर', 'APMC Nasik': 'नाशिक',
           'Lasalgaon(Vinchur)': 'विंचूर', 'Lasalgaon(Niphad)': 'निफाड', 'APMC Yeola': 'येवला', 'APMC Satana': 'सटाणा'},
 'soybean': {'APMC  Latur': 'लातूर', 'APMC Akola': 'अकोला', 'APMC Amarawati': 'अमरावती', 'APMC Hingoli': 'हिंगोली', 'APMC Malegaon(Washim)': 'मालेगाव (वाशिम)', 'APMC Nagpur': 'नागपूर',
             'APMC Karanja': 'कारंजा', 'APMC Solapur': 'सोलापूर'},
 'cotton': {'APMC Ralegaon': 'राळेगाव', 'APMC Hinganghat': 'हिंगणघाट', 'APMC Manwat': 'मानवत', 'APMC Savner': 'सावनेर', 'APMC Ghatanji': 'घाटंजी', 'APMC Arvi': 'आर्वी',
            'APMC Amarawati': 'अमरावती', 'APMC Hingoli': 'हिंगोली'},
 'tur': {'APMC Akola': 'अकोला', 'APMC Malkapur': 'मलकापूर', 'APMC Karanja': 'कारंजा', 'APMC Khamgaon': 'खामगाव', 'APMC  Latur': 'लातूर',
         'APMC Amarawati': 'अमरावती', 'APMC Nagpur': 'नागपूर', 'APMC Solapur': 'सोलापूर'}}
size = {}   # Agmarknet gives no arrivals; each market's last known arrival only decides the order
for r in csv.DictReader(open(OLD, encoding='utf-8')):
    if r['arrival']: size[(r['crop'], r['market'].replace('मनवत', 'मानवत'))] = int(r['arrival'])
best = {}
for r in csv.DictReader(open(AGM, encoding='utf-8')):
    n = M.get(r['crop'], {}).get(r['market'])
    if not n or not r['modal'] or r['date'] > DAY: continue
    m, lo, hi = int(r['modal']), int(r['min'] or r['modal']), int(r['max'] or r['modal'])
    if not lo <= m <= hi or not RANGE[r['crop']][0] <= m <= RANGE[r['crop']][1] or r['grade'] == 'Non-FAQ' or r['variety'] == 'White': continue   # fair average quality only, as MSAMB's main price
    best[(r['date'], r['crop'], n)] = (lo, hi, m)
past = collections.defaultdict(list)
for (d, c, n), v in sorted(best.items()):
    if d < DAY: past[(c, n)].append(v[2])
for (d, c, n), v in list(best.items()):   # likely typing mistakes today: below half or above double the market's usual price
    h = sorted(past[(c, n)][-6:])
    if d == DAY and h and not .5 <= v[2] / h[len(h) // 2] <= 2: print(f'left out, looks like a wrong entry: {c} {n} {v[2]}', file=sys.stderr); del best[(d, c, n)]
today = collections.Counter(c for d, c, _ in best if d == DAY); ok = [c for c, k in today.items() if k >= 3]
print('Agmarknet', DAY, dict(today))
if len(ok) < 3: sys.exit('Agmarknet does not have 3 crops with 3 markets for ' + DAY)
with open(OUT, 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f); w.writerow(['date', 'crop', 'market', 'variety', 'arrival', 'min', 'max', 'modal'])
    for (d, c, n), (lo, hi, m) in sorted(best.items()): w.writerow([d, c, n, '', size.get((c, n), 0), lo, hi, m])
