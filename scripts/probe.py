import re,html,json,http.cookiejar,urllib.request
B="https://www.msamb.com"
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders=[("User-Agent","Mozilla/5.0"),("Referer",B+"/ApmcDetail/APMCPriceInformation"),("X-Requested-With","XMLHttpRequest")]
def g(u):
    try: return op.open(B+u,timeout=60).read().decode("utf-8","ignore")
    except Exception as e: return "ERR "+str(e)
p=g("/ApmcDetail/APMCPriceInformation")
print("URLS",sorted(set(re.findall(r"['\"](/?ApmcDetail/[^'\"]+)",p))))
for s in re.findall(r"<script[^>]*src=\"([^\"]+)\"",p): print("SRC",s)
for m in re.finditer(r"(\$\.(?:ajax|get|getJSON|post)|\.load)\(",p): print("AJAX",re.sub(r"\s+"," ",p[m.start():m.start()+420]))
for u in ("/ApmcDetail/GetDistrictCommodityWisePriceInfo","/ApmcDetail/GetAPMCCommodityWisePriceInfo","/ApmcDetail/GetApmcCommodityWisePriceInfo"): print("JSON",u,g(u)[:1500].replace("\n"," "))
