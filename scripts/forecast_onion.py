# Onion 1-week-ahead price forecast: walk-forward backtest and today's forecast.
# usage: python3 forecast_onion.py history/onion_agmarknet.csv [docs/prices.csv]
# Target: average modal price (arrival-weighted over varieties) over the next 5-9 calendar days,
# as a log change from today's price. Model: ridge regression pooled over markets, retrained
# walk-forward on past data only. Baseline: "next week = today". Range: 10th-90th percentile of past errors.
import csv, sys, math, datetime as dt, collections
import numpy as np

MARKETS = {'APMC Lasalgaon': 'लासलगाव', 'APMC Pimpalgaon Baswant': 'पिंपळगाव बसवंत', 'APMC Nasik': 'नाशिक',
           'APMC Pune': 'पुणे', 'APMC Solapur': 'सोलापूर', 'APMC Ahilyanagar': 'अहिल्यानगर'}
H_LO, H_HI, MIN_TRAIN = 5, 9, 90

rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
D = lambda s: dt.date.fromisoformat(s)
px = collections.defaultdict(lambda: [0.0, 0.0])          # (market, date) -> [sum p*a, sum a]
state = collections.defaultdict(float)                     # date -> statewide arrivals (t)
for r in rows:
    if not r['modal'] or not r['arrival_t']: continue
    p, a, d = float(r['modal']), float(r['arrival_t']), D(r['date'])
    state[d] += a
    if r['market'] in MARKETS and p > 0 and a > 0:
        px[(r['market'], d)][0] += p * a; px[(r['market'], d)][1] += a
series = collections.defaultdict(list)                     # market -> [(date, price, arrivals)]
for (m, d), (pa, a) in px.items(): series[m].append((d, pa / a, a))
for m in series: series[m].sort()

def window(vals, d, lo, hi):  # values with lo <= (date - d).days <= hi
    return [v for (x, v) in vals if lo <= (x - d).days <= hi]

sdays = sorted(state.items())
def feats(m, i):
    s = series[m]; d, p, a = s[i]
    P = [(x, v) for x, v, _ in s]; A = [(x, w) for x, _, w in s]
    w1 = window(P, d, -7, -5); w4 = window(P, d, -28, -1)
    a1 = window(A, d, -6, 0); a4 = window(A, d, -34, -7)
    s1 = window(sdays, d, -6, 0); s4 = window(sdays, d, -34, -7)
    if not (w1 and len(w4) >= 8 and a1 and a4 and s1 and s4): return None
    return [1.0,
            math.log(p / np.mean(w1)),                 # 1-week momentum
            math.log(p / np.mean(w4)),                 # distance from 4-week mean
            math.log(np.mean(a1) / np.mean(a4)),       # market arrivals: this week vs previous 4
            math.log(np.mean(s1) / np.mean(s4))]       # statewide arrivals: same

data = []  # (date, market, x, y, price_today, actual)
for m, s in series.items():
    P = [(x, v) for x, v, _ in s]
    for i in range(len(s)):
        x = feats(m, i)
        if x is None: continue
        d, p, _ = s[i]
        fut = window(P, d, H_LO, H_HI)
        y = math.log(np.mean(fut) / p) if fut else None
        data.append((d, m, x, y, p, np.mean(fut) if fut else None))
data.sort(key=lambda t: t[0])

def fit(tr, lam=3.0):
    X = np.array([t[2] for t in tr]); Y = np.array([t[3] for t in tr])
    I = np.eye(X.shape[1]); I[0, 0] = 0
    return np.linalg.solve(X.T @ X + lam * len(tr) / 100 * I, X.T @ Y)

start = data[0][0] + dt.timedelta(days=MIN_TRAIN)
res = collections.defaultdict(list)  # market -> (abs err model, abs err naive, dir hit or None, in-range)
resid_hist = []
for d in sorted({t[0] for t in data if t[0] >= start and t[3] is not None}):
    tr = [t for t in data if t[3] is not None and (d - t[0]).days > H_HI]   # only targets fully known by d
    if len(tr) < 100: continue
    b = fit(tr)
    errs = [t[3] - float(np.dot(t[2], b)) for t in tr[-400:]]
    lo, hi = np.percentile(errs, 10), np.percentile(errs, 90)
    for t in (t for t in data if t[0] == d and t[3] is not None):
        pred = float(np.dot(t[2], b)); act = t[3]
        dir_hit = None if abs(act) < 0.03 else ((pred > 0) == (act > 0))
        res[t[1]].append((abs(math.exp(pred) - math.exp(act)), abs(1 - math.exp(act)), dir_hit, lo <= act - pred <= hi))

print(f"Backtest {start} .. {data[-1][0]}: 1-week-ahead average price, error as % of price")
print(f"{'market':26s} {'days':>4s} {'model':>6s} {'naive':>6s} {'direction':>9s} {'80% range hit':>13s}")
tot = [[], [], [], []]
for m in MARKETS:
    r = res.get(m, [])
    if not r: continue
    dh = [h for _, _, h, _ in r if h is not None]
    print(f"{m:26s} {len(r):4d} {100*np.mean([a for a,_,_,_ in r]):5.1f}% {100*np.mean([b for _,b,_,_ in r]):5.1f}% "
          f"{100*np.mean(dh) if dh else float('nan'):7.0f}%  {100*np.mean([c for *_,c in r]):11.0f}%")
    for k, j in enumerate([0, 1]): tot[k] += [x[j] for x in r]
    tot[2] += dh; tot[3] += [c for *_, c in r]
print(f"{'ALL':26s} {len(tot[0]):4d} {100*np.mean(tot[0]):5.1f}% {100*np.mean(tot[1]):5.1f}% {100*np.mean(tot[2]):7.0f}%  {100*np.mean(tot[3]):11.0f}%")

# today's forecast from all known targets
b = fit([t for t in data if t[3] is not None])
errs = [t[3] - float(np.dot(t[2], b)) for t in data if t[3] is not None][-400:]
lo, hi = np.percentile(errs, 10), np.percentile(errs, 90)
print("\ncoefficients [const, momentum1w, vs4w, mkt_arrivals, state_arrivals]:", np.round(b, 3))
print("\nNext-week forecast from the latest day of each market:")
for m in MARKETS:
    last = [t for t in data if t[1] == m]
    if not last: continue
    d, _, x, _, p, _ = last[-1]; pred = float(np.dot(x, b))
    print(f"  {m:26s} {d}  now ₹{p:,.0f}  -> ₹{p*math.exp(pred):,.0f}  (range ₹{p*math.exp(pred+lo):,.0f}–₹{p*math.exp(pred+hi):,.0f}, {100*(math.exp(pred)-1):+.1f}%)")
