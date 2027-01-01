# Fetch EVERY commodity in EVERY Maharashtra market (APMC) from MSAMB, sort into categories (Santy, 1 Jan 2027).
# usage: python3 -I fetch_all.py OUT_DIR [days to keep, default 10]
# Writes OUT_DIR/all_prices.csv: one row per day + commodity + market + variety + unit.
# The MSAMB view already returns several past market days, so the day-on-day change needs no stored history.
# Used for the price page. The daily reel still uses fetch_prices.py / fetch_districts.py.
import re, sys, csv, html, os, time, datetime, http.cookiejar, urllib.request, collections
BASE = "https://www.msamb.com"
OUT, DAYS = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10
CATS = {
 "डाळी व कडधान्ये": "तूर|तूर डाळ|हरभरा|हरभरा डाळ|मूग|मूग डाळ|उडीद|उडीद डाळ|मसूर|मसूर डाळ|मटकी|कुलथी|वाल|वाटाणा|चवळी बी|पावटा|डबल बी",
 "धान्य": "गहू|ज्वारी|बाजरी|मका|तांदूळ|भात - धान|नाचणी/ नागली|खपली|भगर|राजगिरा",
 "पालेभाज्या": "पालक|मेथी भाजी|शेपू|कोथिंबिर|कांदा पात|अंबाडी भाजी|आंबट चुका|चंदन बटवा|चवळी (पाला)|चाकवत|चिवचिव|तांदुळजा|तूर भाजी|हरभरा (भाजी)|हरभरा (पेंडी)|करडई (भाजी)|पुदिना|राई(मोहरी भाजी)|कढिपत्ता|आईसबर्ग|सॅलड|पोकचा|वाल भाजी",
 "भाज्या": "कांदा|बटाटा|टोमॅटो|वांगी|भेडी|फ्लॉवर|कोबी|कारली|काकडी|गवार|गाजर|घेवडा|घोसाळी (भाजी)|चवळी (शेंगा)|चायना कोबी|चेरी टोमॅटो|झुचीनी|ढेमसे|ढोबळी मिरची (पिवळी)|ढोबळी मिरची (लाल)|ढोवळी मिरची|तोंडली|दुधी भोपळा|दोडका (शिराळी)|नवलकोल|पडवळ|परवर|पावटा (भाजी)|पिकेडोर|फरशी|फरस बी|बीट|बेबी कॉर्न|ब्रोकोली|भोपळा|कोहळा|मका (कणीस)|मटार|मशरुम|मिरची (हिरवी)|मुळा|मुळाशेंगा|रताळी|लसूण|चायनिझ लसूण|वाल पापडी|वालवड|शेवगा|सलगम|सुरण|अर्वी|आले|लिंबू|पपई (भाजी)|फणस (भाजी)|केळी (कच्ची)|कैरी|भुईमुग शेंग (ओली)",
 "फळे": "अंजीर|अननस|अवाकाडो|आंबा|आवळा|कलिंगड|टरबूज|कवठ|केळी|खरबुज|चिकु|डाळींब|ड्रॅगन फ्रुट|द्राक्ष|पपई|पेअर|पेरु|प्लम|फणस|बोर|मोसंबी|रामफळ|शहाळे|संत्री|सफरचंद|सिताफळ|स्ट्रॉबेरी",
 "तेलबिया": "सोयाबिन|भुईमुग शेंग (सुकी)|शेंगदाणे|सुर्यफुल|करडई|तील|मोहरी|सरसव",
 "मसाले व सुकामेवा": "हळद/ हळकुंड|मिरची (लाल)|धने|जिरे|मेथी बी|ओवा|बडिशेप|मिरे|वेलची|दालचिनी|चिंच|आले (सुंठ)|लसूण (सुका)|काजू|बदाम|पिस्ता|बेदाणा|अंजीर (सुके)|सुपारी|नारळ",
 "फुले": "अस्टर|कागडा|कार्नेशन|गलटॅाप|गुलछडी/निशिगंध|गुलाब|गोल्डन / डि.जी|ग्लॅडीओ|चाफा|जरबेरा|जास्वंद|जिप्सि|झेंडू|तुळजापुरी|बिजली|शेवंती",
 "नगदी व इतर": "कापूस|उस|गुळ|साखर|साबुदाणा|रेशीम कोष|कडबा|तूप|बटबटी",
 "जनावरे": "गाय|म्हैस|बैल|रेडा|कालवड|बकरा|बोकड|शेळ्या",
}
CAT = {n: c for c, v in CATS.items() for n in v.split("|")}
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Referer", BASE + "/ApmcDetail/APMCPriceInformation"), ("X-Requested-With", "XMLHttpRequest")]
def get(u):
    for i in range(4):
        try: return op.open(BASE + u, timeout=90).read().decode("utf-8", "ignore")
        except Exception as e: err = e; time.sleep(4 * (i + 1))
    raise err
def num(x):
    try: return int(float(x))
    except ValueError: return ""
page = get("/ApmcDetail/APMCPriceInformation")
codes = {}
for sel in re.findall(r"<select[^>]*>(.*?)</select>", page, re.S):
    o = {html.unescape(n).strip(): v for v, n in re.findall(r'<option[^>]*value="(\w+)"[^>]*>(.*?)</option>', sel, re.S)}
    if "कांदा" in o and "गहू" in o: codes = o
if len(codes) < 100: sys.exit(f"MSAMB commodity list not found ({len(codes)})")
rows, failed = {}, []
for name, code in codes.items():
    if not re.fullmatch(r"\d+", code): continue
    try: t = get(f"/ApmcDetail/DataGridBind?commodityCode={code}&apmcCode=null")
    except Exception as e: failed.append(name); continue
    date = None
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(c) == 1 and re.match(r"\d\d/\d\d/\d{4}$", c[0]):
            d, m, y = c[0].split("/"); date = f"{y}-{m}-{d}"; continue
        if len(c) == 7 and date and c[0] and num(c[6]):
            rows[(date, name, c[0], c[1], c[2])] = dict(date=date, category=CAT.get(name, "नगदी व इतर"), commodity=name, market=c[0],
                variety=c[1].strip("-"), unit=c[2], arrival=num(c[3]), min=num(c[4]), max=num(c[5]), modal=num(c[6]))
    time.sleep(0.15)
if len(failed) > 10 or len(rows) < 500: sys.exit(f"incomplete: {len(rows)} rows, {len(failed)} commodities failed")
keep = set(sorted({k[0] for k in rows})[-DAYS:])
out = [rows[k] for k in sorted(rows) if k[0] in keep]
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "all_prices.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
last = max(keep); day = [r for r in out if r["date"] == last]
print(f"rows={len(out)} of {len(rows)}; days={sorted(keep)}; latest {last}: {len(day)} rows, {len({r['market'] for r in day})} markets, {len({r['commodity'] for r in day})} commodities")
print("markets over all days:", len({r["market"] for r in out}))
print("by category:", dict(collections.Counter(r["category"] for r in day)))
print("not in a category:", sorted(set(codes) - set(CAT)), "failed:", failed)
