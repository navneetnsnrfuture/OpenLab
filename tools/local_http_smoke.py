"""Authorized local loopback HTTP smoke check; no remote targets, credentials, redirect following or body."""
from __future__ import annotations
import argparse,http.client,json,re,time
from decimal import Decimal
class SmokeError(ValueError):pass
def validate(port,path,method,allow_get):
    if type(port) is not int or not 1024<=port<=65535:raise SmokeError("Explicit loopback development port 1024–65535 required.")
    if not isinstance(path,str) or not re.fullmatch(r"/[A-Za-z0-9._~/-]{0,200}",path) or path.startswith("//") or ".." in path or "//" in path:
        raise SmokeError("Use simple local test path without query, encoded characters, fragments or traversal.")
    if method=="HEAD" and allow_get is not False:raise SmokeError("GET acknowledgment is only for GET.")
    if method not in {"HEAD","GET"} or method=="GET" and allow_get is not True:raise SmokeError("Only HEAD or explicitly acknowledged GET is supported.")
def smoke(port,path,method="HEAD",allow_get=False):
    validate(port,path,method,allow_get)
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
    started=time.monotonic()
    try:
        conn.request(method,path,headers={"User-Agent":"OpenLab-local-smoke/1","Accept":"*/*","Connection":"close"})
        response=conn.getresponse()
        elapsed=Decimal(str((time.monotonic()-started)*1000)).quantize(Decimal("0.001"))
        fields={k.lower() for k,_ in response.getheaders()}
        # Do not read response body or emit header values/location/cookies.
        return {"kind":"local_loopback_http_smoke","method":method,"observed_status":response.status,"elapsed_to_headers_ms":str(elapsed),
            "redirect_not_followed":300<=response.status<=399,"header_presence":{k:k in fields for k in ("content-type","content-security-policy","x-content-type-options","referrer-policy","x-frame-options")},
            "response_body_read":False,"credentials_sent":False,
            "limitations":["One explicit authorized local development request to 127.0.0.1 only. No DNS, port scanning, remote endpoint, redirect follow, credentials or header/body disclosure.",
            "Elapsed time to response headers is one observed local sample, not performance/uptime/availability/security guarantee. Header presence not policy correctness.",
            "HEAD is default; optional GET requires explicit operator confirmation for a safe test endpoint. Do not use against unknown or state-changing paths. No POST/PUT/DELETE/PATCH or automatic scheduling."]}
    except (OSError,http.client.HTTPException,ValueError):
        raise SmokeError("Local test request failed or timed out; no response data emitted.") from None
    finally:conn.close()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,required=True);p.add_argument("--path",default="/")
    p.add_argument("--method",choices=("HEAD","GET"),default="HEAD");p.add_argument("--allow-get",action="store_true")
    a=p.parse_args()
    try:r=smoke(a.port,a.path,a.method,a.allow_get)
    except SmokeError:
        print("Local smoke test refused or failed. Check explicit local test server, port, safe path and request method.")
        return 1
    print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
