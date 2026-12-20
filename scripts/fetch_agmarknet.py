# Fetch today's Maharashtra onion, soybean, cotton and tur mandi prices from data.gov.in (Agmarknet,
# "Current Daily Price of Various Commodities from Various Markets (Mandi)") and merge them into a history CSV.
# usage: python3 -I fetch_agmarknet.py <existing.csv or -> <out.csv>
# Key: env DATA_GOV_IN_API_KEY (data.gov.in reads it only from the URL). Without it, the public demo key is used,
# which returns at most 10 rows a request, so it pages through. The dataset holds only the latest day(s), and has
# no arrivals; run it every day to build up history.
import csv, json, os, sys, time, datetime, urllib.parse, urllib.request
URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
DEMO_KEY = "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b"  # published by data.gov.in for trying the API
KEY = os.environ.get("DATA_GOV_IN_API_KEY", "").strip() or DEMO_KEY
PAGE = 10 if KEY == DEMO_KEY else 500
STATE = "Maharashtra"
# crop -> (search term, exact commodity names to keep); the API's commodity filter matches loosely
CROPS = {"onion": ("Onion", {"Onion"}),
         "soybean": ("Soyabean", {"Soyabean"}),
         "cotton": ("Cotton", {"Cotton"}),
         "tur": ("Tur", {"Red gram/Arhar/Tur(whole)", "Arhar (Tur/Red Gram)(Whole)"})}
FIELDS = ["date", "crop", "district", "market", "variety", "grade", "min", "max", "modal"]

def get(params):
    q = urllib.parse.urlencode({"api-key": KEY, "format": "json", **params})
    for i in range(6):
        try:
            # data.gov.in leaves Python's default User-Agent unanswered
            req = urllib.request.Request(URL + "?" + q, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
            d = json.load(urllib.request.urlopen(req, timeout=90))
            if "records" in d: return d
            err = d.get("error") or d.get("message")
        except Exception as e:
            err = e
        print(f"data.gov.in: {err}; retry {i + 1}", file=sys.stderr)
        time.sleep(10 * (i + 1))
    sys.exit("data.gov.in did not answer")

def num(x):
    try: return int(float(x))
    except (TypeError, ValueError): return ""

rows = {}
if sys.argv[1] != "-":
    for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
        rows[(r["date"], r["crop"], r["market"], r["variety"], r["grade"])] = r
new = 0; latest = {}
for crop, (term, names) in CROPS.items():
    off, total = 0, None
    while total is None or off < total:
        d = get({"limit": PAGE, "offset": off, "filters[state.keyword]": STATE, "filters[commodity]": term})
        total = int(d.get("total") or 0); off += PAGE
        time.sleep(1.5 if KEY == DEMO_KEY else 0.3)  # the demo key answers 429 to rapid calls
        for r in d["records"]:
            if r.get("commodity") not in names: continue
            dd, mm, yy = r["arrival_date"].split("/")
            date = f"{yy}-{mm}-{dd}"; datetime.date.fromisoformat(date)
            row = dict(date=date, crop=crop, district=r["district"].strip(), market=r["market"].strip(),
                       variety=r["variety"].strip(), grade=r["grade"].strip(),
                       min=num(r["min_price"]), max=num(r["max_price"]), modal=num(r["modal_price"]))
            k = (date, crop, row["market"], row["variety"], row["grade"])
            if k not in rows: new += 1
            rows[k] = row; latest[crop] = max(latest.get(crop, ""), date)
        if not d["records"]: break
out = sorted(rows.values(), key=lambda r: (r["date"], r["crop"], r["district"], r["market"], r["variety"], r["grade"]))
with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore"); w.writeheader(); w.writerows(out)
print(f"agmarknet: {new} new rows, {len(out)} total; latest " + ", ".join(f"{c} {d}" for c, d in latest.items())
      + ("" if KEY != DEMO_KEY else " (demo key)"))
