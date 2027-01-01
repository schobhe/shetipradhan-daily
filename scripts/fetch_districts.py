# Fetch MSAMB prices for every bajar samiti (APMC and sub-market) in the districts below and merge them into a history CSV.
# usage: python3 -I fetch_districts.py <existing.csv or -> <out.csv>
# Santy, 1 Jan 2027: never a district average. Each row is one market's own price, and a market is only ever compared with itself,
# because prices differ between taluka markets of the same district. MSAMB's "बाजार समिती निहाय" view gives one market per request.
# The market lists were checked against MSAMB's own district totals (28-30 Dec 2026).
import re, sys, csv, html, json, http.cookiejar, urllib.request
from concurrent.futures import ThreadPoolExecutor
BASE = "https://www.msamb.com"
DISTRICTS = {
 "अहिल्यानगर": "007 030 141 14102 14101 091 09101 089 093 09301 143 142 290 042 04201 098 09801 094 095 09501 060".split(),
 "पुणे": "022 02201 02202 02204 02205 103 067 06701 033 03302 03303 03301 03304 159 15901 15903 15902 160 16001 004 00402 00401 158 068 06801 161 16101 16103".split(),
}
F = ["date", "district", "code", "market", "commodity", "variety", "unit", "arrival", "min", "max", "modal"]
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Referer", BASE + "/ApmcDetail/APMCPriceInformation"),
                 ("X-Requested-With", "XMLHttpRequest")]
op.open(BASE + "/ApmcDetail/APMCPriceInformation", timeout=90).read()
names = {a["ApmcCode"]: a["ApmcNameM"].strip() for a in json.loads(op.open(BASE + "/ApmcDetail/GetApmcForArrivalPriceInfo", timeout=60).read())}
def num(x):
    try: return int(float(x))
    except ValueError: return ""
def get(job):
    dist, code = job
    for _ in range(3):
        try: return job, op.open(BASE + f"/ApmcDetail/DataGridBind?commodityCode=null&apmcCode={code}", timeout=40).read().decode("utf-8", "ignore")
        except Exception as e: err = e
    print(f"{names.get(code, code)} failed: {err}", file=sys.stderr); return job, None
rows = {}
if sys.argv[1] != "-":
    for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
        if r.get("market"): rows[(r["date"], r["code"], r["commodity"], r["variety"], r["unit"])] = r   # the old averages are not kept
jobs = [(d, c) for d, cs in DISTRICTS.items() for c in cs if c in names]
new = bad = 0
with ThreadPoolExecutor(4) as ex:
    for (dist, code), t in ex.map(get, jobs):
        if t is None: bad += 1; continue
        date = None
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
            c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
            if len(c) == 1 and re.match(r"\d\d/\d\d/\d{4}$", c[0]):
                d, m, y = c[0].split("/"); date = f"{y}-{m}-{d}"; continue
            if len(c) == 7 and date and c[0] and num(c[6]):
                k = (date, code, c[0], c[1].strip("-"), c[2])
                if k not in rows: new += 1
                rows[k] = dict(zip(F, [date, dist, code, names[code], c[0], c[1].strip("-"), c[2], num(c[3]), num(c[4]), num(c[5]), num(c[6])]))
if bad > len(jobs) // 3 or not rows: sys.exit(f"{bad} of {len(jobs)} markets failed")
keep = set(sorted({k[0] for k in rows})[-60:])
out = [rows[k] for k in sorted(rows) if k[0] in keep]
with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, F); w.writeheader(); w.writerows({x: r[x] for x in F} for r in out)
print(f"rows={len(out)} new={new} latest={max(keep)} markets={len({r['code'] for r in out})} failed={bad}")
