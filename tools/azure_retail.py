"""Offline Azure Retail Prices single-page reference; no account/SDK/network in CLI."""
from __future__ import annotations
import argparse,hashlib,json,re
from pathlib import Path
from datetime import date,datetime,timezone
from decimal import Decimal
from urllib.parse import urlsplit,parse_qs,urlencode
from uuid import UUID
MAX=4*1024*1024
MAX_ITEMS=1000
class PriceError(ValueError):pass
def pairs(items):
    r={}
    for k,v in items:
        if k in r: raise PriceError("Duplicate JSON field.")
        r[k]=v
    return r
def read_page(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX: raise PriceError("Use explicit regular downloaded JSON page up to 4 MiB.")
    with p.open("rb") as f: raw=f.read(MAX+1)
    if len(raw)>MAX: raise PriceError("Page too large.")
    try: doc=json.loads(raw.decode("utf-8"),parse_float=Decimal,parse_int=Decimal,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(PriceError("Invalid number.")))
    except (UnicodeError,json.JSONDecodeError,RecursionError): raise PriceError("Malformed retail page JSON.") from None
    return doc,hashlib.sha256(raw).hexdigest()
def bounded(s,label):
    if not isinstance(s,str) or not s.strip() or len(s)>180 or any(ord(c)<32 for c in s):raise PriceError("Invalid "+label+".")
    return s
def decimal(v):
    if not isinstance(v,Decimal) or not v.is_finite() or v<0 or len(v.as_tuple().digits)>25 or abs(v.as_tuple().exponent)>20 or v.adjusted()>20:
        raise PriceError("Unsupported numeric retail rate.")
    return format(v,"f")
def checked_day(s):
    try:d=date.fromisoformat(s)
    except (ValueError,TypeError):raise PriceError("Use YYYY-MM-DD checked date.") from None
    if d.isoformat()!=s or d>datetime.now(timezone.utc).date():raise PriceError("Invalid/future checked date.")
    return s
def effective(s,checked):
    if not isinstance(s,str) or not s.endswith("Z"):raise PriceError("Unsupported effective date.")
    try:d=datetime.fromisoformat(s.replace("Z","+00:00"))
    except ValueError:raise PriceError("Invalid effective date.") from None
    if d.date().isoformat()>checked:raise PriceError("Effective date after checked date.")
    return s
def official_source(value):
    if not isinstance(value,str) or len(value)>1000:raise PriceError("Invalid source URL.")
    try:
        u=urlsplit(value)
        qs=parse_qs(u.query,strict_parsing=True,keep_blank_values=True,max_num_fields=10)
    except ValueError:raise PriceError("Invalid retail URL.") from None
    if u.scheme!="https" or u.netloc!="prices.azure.com" or u.path!="/api/retail/prices" or u.fragment or not set(qs)<={"currencyCode","$filter","api-version","$skip"} or any(len(values)!=1 for values in qs.values()):
        raise PriceError("Use exact public Azure retail endpoint with recognized query parameters only.")
    if "$filter" in qs and not re.fullmatch(r"(?:serviceName|armRegionName|armSkuName|priceType|meterId|productName|skuName|serviceFamily) eq '[A-Za-z0-9 _./()-]{1,100}'(?: and (?:serviceName|armRegionName|armSkuName|priceType|meterId|productName|skuName|serviceFamily) eq '[A-Za-z0-9 _./()-]{1,100}')*",qs["$filter"][0]):
        raise PriceError("Unsupported public retail filter shape.")
    if "currencyCode" in qs and not re.fullmatch(r"(?:[A-Z]{3}|'[A-Z]{3}')",qs["currencyCode"][0]):raise PriceError("Invalid currency query.")
    if "api-version" in qs and not re.fullmatch(r"20\d{2}-\d{2}-\d{2}(?:-preview)?",qs["api-version"][0]):raise PriceError("Invalid API version.")
    if "$skip" in qs and not re.fullmatch(r"\d{1,8}",qs["$skip"][0]):raise PriceError("Invalid skip.")
    return "https://prices.azure.com/api/retail/prices"+("?"+urlencode([(k,v[0]) for k,v in qs.items()]) if qs else "")
def extract(doc,digest,*,service,region,sku,meter,currency,source,as_of):
    if not re.fullmatch(r"[A-Za-z0-9 _.-]{2,100}",service) or not re.fullmatch(r"[a-z0-9]{2,40}",region) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",sku) or not re.fullmatch(r"[A-Z]{3}",currency):raise PriceError("Invalid explicit service/region/ARM SKU/currency.")
    try:
        if str(UUID(meter))!=meter:raise ValueError()
    except (ValueError,AttributeError):raise PriceError("Exact lowercase meter UUID required.") from None
    source=official_source(source);checked_day(as_of)
    if not isinstance(doc,dict) or not isinstance(doc.get("Items"),list) or len(doc["Items"])>MAX_ITEMS:raise PriceError("Expected a single bounded Azure Items page.")
    nextpage=bool(doc.get("NextPageLink"))
    rates=[]
    for row in doc["Items"]:
        if not isinstance(row,dict) or row.get("meterId")!=meter or row.get("serviceName")!=service or row.get("armRegionName")!=region or row.get("armSkuName")!=sku or row.get("currencyCode")!=currency or row.get("type")!="Consumption" or row.get("isPrimaryMeterRegion") is not True:continue
        labels={key:bounded(row.get(key),key) for key in ("productName","skuName","meterName","unitOfMeasure")}
        if re.search(r"\b(?:spot|low priority|devtest|reservation|reserved)\b"," ".join(labels.values()),re.I):continue
        rates.append({**labels,"retail_price":decimal(row.get("retailPrice")),"unit_price":decimal(row.get("unitPrice")),"tier_minimum_units":decimal(row.get("tierMinimumUnits")),"effective_start_date":effective(row.get("effectiveStartDate"),as_of)})
    if not rates or len(rates)>100:raise PriceError("No supported exact primary regular Consumption meter within this page, or too many matches.")
    flat=len(rates)==1 and Decimal(rates[0]["tier_minimum_units"])==0 and not nextpage
    return {"kind":"azure_public_retail_reference","source_url":source,"source_declared_not_verified":True,"sha256_local_page":digest,"as_of":as_of,"service":service,"arm_region":region,"arm_sku":sku,"meter_id":meter,"currency":currency,"rates":rates,"page_has_more":nextpage,"single_page_candidate":rates[0] if flat else None,
    "limitations":["Local single page, operator-declared source; hash identifies bytes not authenticity. Never fetch NextPageLink or account/SDK.","Exact selected primary-meter regular Consumption matches only. No spot/reserved/devtest/credits/free eligibility or negotiated prices; tier minimums and distinct records preserved. Multiple pages/matches never imply flat rate.","Even single-page candidate is only the selected meter unit; other required license/OS/storage/transfer/service components may be billed separately. Verify actual pricing/eligibility and equivalent workload. No guarantee or account bill."]}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("file","service","region","sku","meter","source","as-of"):p.add_argument("--"+k,required=True)
    p.add_argument("--currency",default="USD");a=p.parse_args()
    try:
        doc,digest=read_page(a.file);r=extract(doc,digest,service=a.service,region=a.region,sku=a.sku,meter=a.meter,currency=a.currency,source=a.source,as_of=a.as_of)
    except (PriceError,OSError,ValueError,TypeError):
        print("Retail reference validation failed. Verify exact official page and selection locally; input not echoed.")
        return 1
    print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
