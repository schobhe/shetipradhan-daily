# Fetch MSAMB district-wise prices (all commodities) for the districts in DISTRICTS and merge into a history CSV.
# usage: python3 -I fetch_districts.py <existing.csv or -> <out.csv>
# MSAMB "जिल्हा - शेतमाल निहाय" view: one row per commodity + variety per day for the district (no market names).
import re, sys, csv, html, json, http.cookiejar, urllib.request
BASE = "https://www.msamb.com"
DISTRICTS = {"16": "अहिल्यानगर", "21": "पुणे"}   # Santy, 2026-12-18
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Referer", BASE + "/ApmcDetail/APMCPriceInformation"),
                 ("X-Requested-With", "XMLHttpRequest")]
op.open(BASE + "/ApmcDetail/APMCPriceInformation", timeout=90).read()
known = {d["DistrictCode"]: d["DistrictNameM"] for d in json.loads(op.open(BASE + "/ApmcDetail/GetDistrictCommodityWisePriceInfo", timeout=60).read())}
for code, name in DISTRICTS.items():
    if known.get(code) != name: sys.exit(f"MSAMB district code {code} is now {known.get(code)!r}, expected {name}")
def num(x):
    try: return int(float(x))
    except: return ""
rows = {}
if sys.argv[1] != "-":
    for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
        rows[(r["date"], r["district"], r["commodity"], r["variety"])] = r
new = 0
got = {}
for code, name in DISTRICTS.items():
    t = op.open(BASE + f"/ApmcDetail/GetArrivalPriceInfoByCommodityWise?commodityCode=null&apmcCode={code}", timeout=120).read().decode("utf-8", "ignore")
    if not t.strip(): sys.exit(f"empty response for {name}")
    date = None
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(c) == 1 and re.match(r"\d\d/\d\d/\d{4}$", c[0]):
            d, m, y = c[0].split("/"); date = f"{y}-{m}-{d}"; continue
        if len(c) == 7 and date and c[0] and num(c[6]) != "":
            got.setdefault((date, name, c[0], c[1], c[2]), []).append((num(c[3]) or 0, num(c[4]), num(c[5]), num(c[6])))
# The view lists each market's row without naming the market, so one commodity + variety can appear several
# times a day: combine them into one district row (total arrival, lowest min, highest max, arrival-weighted modal).
for (date, name, com, var, unit), xs in got.items():
    k = (date, name, com, var)
    if k not in rows: new += 1
    arr = sum(x[0] for x in xs)
    modal = round(sum(x[0] * x[3] for x in xs) / arr) if arr else round(sum(x[3] for x in xs) / len(xs))
    rows[k] = dict(date=date, district=name, commodity=com, variety=var, unit=unit, arrival=arr,
                   min=min((x[1] for x in xs if x[1] != ""), default=""), max=max((x[2] for x in xs if x[2] != ""), default=""), modal=modal)
F = ["date", "district", "commodity", "variety", "unit", "arrival", "min", "max", "modal"]
with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, F); w.writeheader()
    for k in sorted(rows): w.writerow({x: rows[k][x] for x in F})
print(f"rows={len(rows)} new={new} latest={max(k[0] for k in rows)}")
