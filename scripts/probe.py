import re,html,json,http.cookiejar,urllib.request
B="https://www.msamb.com"
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders=[("User-Agent","Mozilla/5.0"),("Referer",B+"/ApmcDetail/APMCPriceInformation"),("X-Requested-With","XMLHttpRequest")]
def g(u):
    try: return op.open(B+u,timeout=60).read().decode("utf-8","ignore")
    except Exception as e: return "ERR "+str(e)
g("/ApmcDetail/APMCPriceInformation")
j=g("/Scripts/Utility/ArrivalPriceInfo.js")
k=j.find("drpArrival", j.find("DataGridBind") if "DataGridBind" in j else 0)
for m in re.finditer(r'url: *"(/ApmcDetail/[^"]+)"',j): print("U",re.sub(r"\s+"," ",j[max(0,m.start()-260):m.end()+160])) if "drp" in j[max(0,m.start()-500):m.start()] and ("Code" in j[m.start():m.end()+160]) else None
A=json.loads(g("/ApmcDetail/GetApmcForArrivalPriceInfo")); print("N",len(A)); print("KEYS",A[0])
print("LIST"," ; ".join(f"{a['ApmcCode']}={a['ApmcNameM']}" for a in A))
