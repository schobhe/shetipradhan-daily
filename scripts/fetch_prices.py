# Fetch onion, soybean, cotton and tur APMC prices from MSAMB and merge into a history CSV.
# usage: python3 -I fetch_prices.py <existing.csv or -> <out.csv>
import re, sys, csv, html, http.cookiejar, urllib.request
BASE = "https://www.msamb.com"
CROPS = {"onion": "08035", "soybean": "04017", "cotton": "01001", "tur": "03020"}
KEEP = {  # (crop, market, variety)
 ("onion","लासलगाव","लाल"),("onion","पिंपळगाव बसवंत","पोळ"),("onion","पुणे","लोकल"),
 ("onion","सोलापूर","लाल"),("onion","अहिल्यानगर","लाल"),("onion","नाशिक","पोळ"),
 ("soybean","लातूर","पिवळा"),("soybean","अकोला","पिवळा"),("soybean","अमरावती","लोकल"),
 ("soybean","हिंगोली","लोकल"),("soybean","मालेगाव (वाशिम)","---"),("soybean","नागपूर","लोकल"),
 ("cotton","राळेगाव","---"),("cotton","हिंगणघाट","मध्यम स्टेपल"),("cotton","मनवत","लोकल"),
 ("cotton","सावनेर","---"),("cotton","घाटंजी","एल. आर.ए - मध्यम स्टेपल"),("cotton","आर्वी","एच-४ - मध्यम स्टेपल"),
 ("tur","अकोला","लाल"),("tur","मलकापूर","लाल"),("tur","कारंजा","---"),
 ("tur","खामगाव","लाल"),("tur","जालना","पांढरा"),("tur","लातूर","लाल")}
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Referer", BASE + "/ApmcDetail/APMCPriceInformation")]
op.open(BASE + "/ApmcDetail/APMCPriceInformation", timeout=90).read()
def num(x):
    try: return int(float(x))
    except: return ""
rows = {}
if sys.argv[1] != "-":
    for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
        rows[(r["date"], r["crop"], r["market"])] = r
new = 0
for crop, code in CROPS.items():
    req = urllib.request.Request(BASE + f"/ApmcDetail/DataGridBind?commodityCode={code}&apmcCode=null",
                                 headers={"X-Requested-With": "XMLHttpRequest"})
    t = op.open(req, timeout=120).read().decode("utf-8", "ignore")
    if not t.strip(): sys.exit(f"empty response for {crop}")
    date = None
    for tr in re.findall(r"<tr>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(c) == 1 and re.match(r"\d\d/\d\d/\d{4}$", c[0]):
            d, m, y = c[0].split("/"); date = f"{y}-{m}-{d}"; continue
        if len(c) == 7 and date and (crop, c[0], c[1]) in KEEP:
            k = (date, crop, c[0])
            if k not in rows: new += 1
            rows[k] = dict(date=date, crop=crop, market=c[0], variety=c[1], arrival=num(c[3]),
                           min=num(c[4]), max=num(c[5]), modal=num(c[6]))
F = ["date","crop","market","variety","arrival","min","max","modal"]
with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, F); w.writeheader()
    for k in sorted(rows): w.writerow({x: rows[k][x] for x in F})
print(f"rows={len(rows)} new={new} latest={max(k[0] for k in rows)}")
