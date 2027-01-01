import re,html,json,http.cookiejar,urllib.request
B="https://www.msamb.com"
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders=[("User-Agent","Mozilla/5.0"),("Referer",B+"/ApmcDetail/APMCPriceInformation"),("X-Requested-With","XMLHttpRequest")]
def g(u):
    try: return op.open(B+u,timeout=60).read().decode("utf-8","ignore")
    except Exception as e: return "ERR "+str(e)
g("/ApmcDetail/APMCPriceInformation")
j=g("/Scripts/Utility/ArrivalPriceInfo.js")
import sys
print(len(j)); print(re.sub(r"[ \t]+"," ",j)[:15000])
