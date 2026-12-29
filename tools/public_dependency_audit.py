"""Dedicated CI-only audit of this PUBLIC repository's exact backend requirements.
Never use against private/user dependency lists. No installs, fixes or account credentials.
"""
import json,re,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler,ProxyHandler
from urllib.error import HTTPError
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
VERSION=re.compile(r"[0-9][A-Za-z0-9.]{0,59}")
VID=re.compile(r"[A-Za-z0-9_.:-]{1,100}")
def norm(name):return re.sub(r"[-_.]+","-",name).lower()
def pins(text):
    result={}
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith("#"):continue
        if line.count("==")!=1:raise ValueError("Only exact committed public pins supported.")
        name,version=line.split("==")
        if not NAME.fullmatch(name) or not VERSION.fullmatch(version) or norm(name) in result:raise ValueError("Unsupported or duplicate committed pin.")
        result[norm(name)]=version
    if not 1<=len(result)<=40:raise ValueError("Unsupported committed pin count.")
    return result
def review(name,version,doc):
    if not isinstance(doc,dict) or not isinstance(doc.get("info"),dict):raise ValueError("Unexpected release response.")
    info=doc["info"]
    if not isinstance(info.get("name"),str) or norm(info["name"])!=name or info.get("version")!=version:raise ValueError("Mismatched release response identity.")
    rows=doc.get("vulnerabilities")
    if not isinstance(rows,list) or len(rows)>100:raise ValueError("Missing or excessive advisory listing.")
    ids=[];withdrawn=0
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not VID.fullmatch(row["id"]) or "withdrawn" not in row:raise ValueError("Unexpected advisory listing shape.")
        if row["withdrawn"] is not None:withdrawn+=1
        else:ids.append(row["id"])
    return {"name":name,"version":version,"nonwithdrawn_advisory_ids":sorted(set(ids)),"withdrawn_entries":withdrawn}
class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Unexpected redirect from official source.")
def fetch(name,version):
    url=f"https://pypi.org/pypi/{name}/{version}/json"
    opener=build_opener(ProxyHandler({}),RefuseRedirect())
    with opener.open(Request(url,headers={"Accept":"application/json","User-Agent":"OpenLab-public-dependency-CI/1"}),timeout=20) as r:
        if r.status!=200 or r.geturl()!=url:raise ValueError("Unexpected release response.")
        raw=r.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:raise ValueError("Release response exceeds cap.")
        return json.loads(raw)
def main():
    # Fixed repository path only, no caller-specified arbitrary package/query input.
    checked=datetime.now(timezone.utc).isoformat()
    items=pins(Path("backend/requirements.txt").read_text())
    results=[];unavailable=[]
    for name,version in items.items():
        try:results.append(review(name,version,fetch(name,version)))
        except (OSError,ValueError,TypeError,KeyError,HTTPError):unavailable.append({"name":name,"version":version})
    report={"scope":"committed public backend exact pins only","checked_at_utc":checked,"source":"https://docs.pypi.org/api/json/",
             "requested_pins":len(items),"checked_pins":len(results),"unavailable":unavailable,"results":results,
             "nonwithdrawn_advisory_id_entries":sum(len(x["nonwithdrawn_advisory_ids"]) for x in results),
             "limitations":"Source snapshot only; not source-code/security audit, dependency resolution, installed software or library/OS verification. No severity claim. Unavailable checks fail closed."}
    print(json.dumps(report,indent=2))
    return 1 if unavailable or report["nonwithdrawn_advisory_id_entries"] else 0
if __name__=="__main__":raise SystemExit(main())
