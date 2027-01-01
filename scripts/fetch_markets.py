# Fetch every bajar samiti and sub-market in Maharashtra (MSAMB, one request per market) into a history CSV, for the region reels.
# usage: python3 -I fetch_markets.py <existing.csv or -> <out.csv> [--map market_districts.json]
# --map also works out each market's district: MSAMB's district view lists the same rows without the market name, so a market belongs
# to the district whose rows match its own (date, commodity, variety, arrival, low, high, rate). Run with --map only when markets are added.
# Santy, 1 Jan 2027: each row is one market's own price, never an average.
import re, sys, csv, html, json, collections, http.cookiejar, urllib.request
from concurrent.futures import ThreadPoolExecutor
BASE = "https://www.msamb.com"; DAYS = 30
F = ["date", "code", "market", "commodity", "variety", "unit", "arrival", "min", "max", "modal"]
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Referer", BASE + "/ApmcDetail/APMCPriceInformation"), ("X-Requested-With", "XMLHttpRequest")]
def get(u):
    err = None
    for _ in range(3):
        try: return op.open(BASE + u, timeout=45).read().decode("utf-8", "ignore")
        except Exception as e: err = e
    print("failed:", u, err, file=sys.stderr); return None
def num(x):
    try: return int(float(x))
    except ValueError: return ""
def table(t):
    date = None
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t or "", re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(c) == 1 and re.match(r"\d\d/\d\d/\d{4}$", c[0]): d, m, y = c[0].split("/"); date = f"{y}-{m}-{d}"
        elif len(c) == 7 and date and c[0] and num(c[6]): yield date, c[0], c[1].strip("-"), c[2], num(c[3]), num(c[4]), num(c[5]), num(c[6])
get("/ApmcDetail/APMCPriceInformation")
names = {a["ApmcCode"]: a["ApmcNameM"].strip() for a in json.loads(get("/ApmcDetail/GetApmcForArrivalPriceInfo"))}
rows = {}
if sys.argv[1] != "-":
    for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")): rows[(r["date"], r["code"], r["commodity"], r["variety"], r["unit"])] = r
bad = new = 0; mine = collections.defaultdict(list)
with ThreadPoolExecutor(5) as ex:
    for code, t in zip(names, ex.map(lambda c: get(f"/ApmcDetail/DataGridBind?commodityCode=null&apmcCode={c}"), names)):
        if t is None: bad += 1; continue
        for v in table(t):
            k = (v[0], code, v[1], v[2], v[3]); new += k not in rows; mine[code].append(v)
            rows[k] = dict(zip(F, [v[0], code, names[code], *v[1:]]))
if bad > len(names) // 5 or len(rows) < 1000: sys.exit(f"incomplete: {bad} of {len(names)} markets failed, {len(rows)} rows")
keep = set(sorted({k[0] for k in rows})[-DAYS:]); out = [rows[k] for k in sorted(rows) if k[0] in keep]
with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, F); w.writeheader(); w.writerows({x: r[x] for x in F} for r in out)
last = max(keep); print(f"rows={len(out)} new={new} latest={last} markets that day={len({r['code'] for r in out if r['date'] == last})} failed={bad}")
if "--map" in sys.argv:
    dist = json.loads(get("/ApmcDetail/GetDistrictCommodityWisePriceInfo")); own = {}
    for d in dist: own[d["DistrictNameM"]] = set(table(get(f"/ApmcDetail/GetArrivalPriceInfoByCommodityWise?commodityCode=null&apmcCode={d['DistrictCode']}")))
    res = {}
    for code, n in names.items():
        s = sorted(((sum(v in rs for v in mine[code]), d) for d, rs in own.items()), reverse=True)
        res[code] = dict(market=n, district=s[0][1] if mine[code] and s[0][0] else None, match=s[0][0], rows=len(mine[code]), second=s[1][0])
    json.dump(res, open(sys.argv[sys.argv.index("--map") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("mapped", sum(bool(x["district"]) for x in res.values()), "of", len(res), {d: len(r) for d, r in own.items()})
