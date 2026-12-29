"""Offline Google Cloud public Catalog SKU response reader. No API key or network."""
from __future__ import annotations
import argparse,hashlib,json,re
from pathlib import Path
from datetime import date,datetime,timezone
from decimal import Decimal
MAX=4*1024*1024
ID=re.compile(r"^[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$")
REGION=re.compile(r"^[a-z][a-z0-9-]{1,39}$")
class CatalogError(ValueError):pass
def pairs(items):
    out={}
    for k,v in items:
        if k in out:raise CatalogError("Duplicate catalog field.")
        out[k]=v
    return out
def read_page(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX:raise CatalogError("Use regular local sanitized file up to 4 MiB.")
    with p.open("rb") as f:raw=f.read(MAX+1)
    if len(raw)>MAX:raise CatalogError("Page too large.")
    try:doc=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_float=Decimal,parse_int=Decimal,parse_constant=lambda _:(_ for _ in ()).throw(CatalogError("Invalid number.")))
    except (UnicodeError,json.JSONDecodeError,RecursionError):raise CatalogError("Malformed catalog page JSON.") from None
    return doc,hashlib.sha256(raw).hexdigest()
def text(v,label,max_length=256):
    if not isinstance(v,str) or not v.strip() or len(v)>max_length or any(ord(c)<32 for c in v):raise CatalogError("Invalid "+label+".")
    return v
def number(v,label):
    if not isinstance(v,Decimal) or not v.is_finite() or v<0 or abs(v.as_tuple().exponent)>20 or len(v.as_tuple().digits)>25 or v.adjusted()>20:raise CatalogError("Unsupported "+label+".")
    return format(v,"f")
def money(v,currency):
    if not isinstance(v,dict) or v.get("currencyCode")!=currency:raise CatalogError("Requested currency missing or differs.")
    units=v.get("units","0")
    nanos=v.get("nanos",Decimal(0))
    if not isinstance(units,str) or not re.fullmatch(r"(?:0|[1-9]\d{0,18})",units) or not isinstance(nanos,Decimal) or nanos!=nanos.to_integral_value() or nanos<0 or nanos>999999999:raise CatalogError("Unsupported Money units/nanos; negative/malformed rate.")
    result=Decimal(units)+nanos/Decimal(1000000000)
    return format(result,"f")
def timestamp(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z",s):raise CatalogError("Use exact RFC3339 effective timestamp with Z.")
    try:d=datetime.fromisoformat(s.replace("Z","+00:00"))
    except ValueError:raise CatalogError("Invalid effective date.") from None
    if d>datetime.now(timezone.utc):raise CatalogError("Future pricing timestamp.")
    return s
def extract(doc,digest,*,service,sku,region,currency,effective_time,source,as_of):
    if not ID.fullmatch(service) or not ID.fullmatch(sku) or not REGION.fullmatch(region) or not re.fullmatch(r"[A-Z]{3}",currency):raise CatalogError("Explicit public service/SKU IDs, exact service region and currency required.")
    expected="https://cloudbilling.googleapis.com/v1/services/"+service+"/skus"
    if source!=expected:raise CatalogError("Use exact public catalog endpoint without query, API key or token.")
    try:checked=date.fromisoformat(as_of)
    except (ValueError,TypeError):raise CatalogError("Use valid checked date.") from None
    if checked.isoformat()!=as_of or checked>datetime.now(timezone.utc).date() or timestamp(effective_time)[:10]>as_of:raise CatalogError("Invalid checked/effective date.")
    if not isinstance(doc,dict) or not isinstance(doc.get("skus"),list) or len(doc["skus"])>5000:raise CatalogError("Expected bounded public service SKU response page.")
    matches=[x for x in doc["skus"] if isinstance(x,dict) and x.get("skuId")==sku and x.get("name")=="services/"+service+"/skus/"+sku]
    if len(matches)!=1:raise CatalogError("Exact unique SKU absent from this page.")
    sku_row=matches[0]
    if sku_row.get("serviceProviderName")!="Google":raise CatalogError("Only first-party Google SKU accepted.")
    if not isinstance(sku_row.get("serviceRegions"),list) or len(sku_row["serviceRegions"])>200 or region not in sku_row["serviceRegions"]:raise CatalogError("Selected exact service region absent.")
    infos=sku_row.get("pricingInfo")
    if not isinstance(infos,list) or len(infos)>50:raise CatalogError("Unsupported price info history.")
    chosen=[p for p in infos if isinstance(p,dict) and p.get("effectiveTime")==effective_time]
    if len(chosen)!=1:raise CatalogError("Choose exact unique effective time from source.")
    info=chosen[0];expr=info.get("pricingExpression")
    if not isinstance(expr,dict):raise CatalogError("Missing pricing expression.")
    unit=text(expr.get("usageUnit"),"usage unit",50);tiers=expr.get("tieredRates")
    if not isinstance(tiers,list) or not 1<=len(tiers)<=100:raise CatalogError("Invalid or excessive rate tiers.")
    rows=[];last=None
    for t in tiers:
        if not isinstance(t,dict):raise CatalogError("Malformed tier.")
        start=number(t.get("startUsageAmount",Decimal(0)),"tier start")
        if last is not None and Decimal(start)<=last:raise CatalogError("Tier starts must strictly increase.")
        last=Decimal(start)
        rows.append({"start_usage_amount":start,"unit_price":money(t.get("unitPrice"),currency)})
    cat=sku_row.get("category")
    if not isinstance(cat,dict):raise CatalogError("Missing SKU category.")
    category={k:text(cat[k],"category",120) for k in ("serviceDisplayName","resourceFamily","resourceGroup","usageType") if k in cat}
    aggregate=bool(info.get("aggregationInfo"))
    return {"kind":"gcp_public_catalog_reference","service_id":service,"sku_id":sku,"region":region,"currency":currency,"effective_time":effective_time,"as_of":as_of,
        "source_url":source,"source_declared_not_verified":True,"sha256_local_page":digest,"other_pages_indicated":bool(doc.get("nextPageToken")),"description":text(sku_row.get("description"),"description"),"category":category,
        "usage_unit":unit,"display_quantity":number(expr["displayQuantity"],"display quantity") if "displayQuantity" in expr else None,"base_unit":text(expr["baseUnit"],"base unit",50) if "baseUnit" in expr else None,
        "base_unit_conversion_factor":number(expr["baseUnitConversionFactor"],"conversion factor") if "baseUnitConversionFactor" in expr else None,"aggregation_info_present":aggregate,"tiers":rows,
        "single_tier_reference_candidate":rows[0] if len(rows)==1 and Decimal(rows[0]["start_usage_amount"])==0 and category.get("usageType")=="OnDemand" and not aggregate else None,
        "limitations":["Operator-supplied public Cloud Billing Catalog response page only. Source URL excludes API keys and query parameters; local hash not authenticity verification. Do not provide account/private pricing response or pagination credentials.",
        "Exact service, public first-party SKU, selected offered region, explicit effective timestamp, currency and tier metadata. Display quantity is a display recommendation, not price multiplier; no currency conversion, aggregation or tier calculation performed.",
        "Single tier candidate only for OnDemand label, zero start, no aggregation info; still verify current published pricing, eligibility, units, usage/region and other charges. No free tier, custom account rates, discounts, taxes or guarantee.",
        "No provider API request, API key, OAuth, network or account access in this CLI. Actual source access requires operator authorization; only synthetic schema fixtures verified."]}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("file","service","sku","region","effective-time","source","as-of"):p.add_argument("--"+k,required=True)
    p.add_argument("--currency",default="USD");a=p.parse_args()
    try:
        doc,digest=read_page(a.file);r=extract(doc,digest,service=a.service,sku=a.sku,region=a.region,currency=a.currency,effective_time=a.effective_time,source=a.source,as_of=a.as_of)
    except (CatalogError,OSError,ValueError,TypeError):
        print("Catalog reference validation failed. Verify sanitized source page and exact selection locally; input not echoed.")
        return 1
    print(json.dumps(r,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
