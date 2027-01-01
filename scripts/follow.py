# Notes when each market first reports and when it last adds or changes a price (Santy, 1 Jan 2027: fetch early prices from whichever market is
# available, then follow the rest). usage: python3 -I follow.py before.csv after.csv reported.csv HH:MM   (India time of this fetch)
import csv, sys, os, datetime
B, A, OUT, T = sys.argv[1:5]; F = ['date', 'code', 'market', 'first_seen', 'last_change', 'prices', 'early']
DAY = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
def load(p):
    d = {}
    for r in csv.DictReader(open(p, encoding='utf-8')):
        if r['date'] == DAY: d.setdefault((r['code'], r['market']), {})[(r['commodity'], r['variety'], r['unit'])] = (r['min'], r['max'], r['modal'])
    return d
b, a = load(B), load(A); log = {}
if os.path.exists(OUT):
    for r in csv.DictReader(open(OUT, encoding='utf-8')): log[(r['date'], r['code'])] = r
first = changed = 0
for (code, name), v in a.items():
    k = (DAY, code); old = b.get((code, name))
    if k not in log: log[k] = dict(date=DAY, code=code, market=name, first_seen=T, last_change=T, prices=len(v), early=len(v)); first += 1
    elif v != old: log[k].update(last_change=T, prices=len(v)); changed += 1
with open(OUT, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, F); w.writeheader(); w.writerows(log[k] for k in sorted(log))
print(f'{DAY} {T}: {len(a)} markets have reported, {first} new, {changed} added or changed prices, {sum(map(len, a.values()))} prices')
