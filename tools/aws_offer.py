"""Read explicit exact OnDemand SKU dimensions from a trusted downloaded AWS public offer JSON.
No account, SDK, network request, price guarantee or eligibility inference. Source URL is declared metadata.
"""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

MAX = 32 * 1024 * 1024
MAX_DIMENSIONS = 100
SKU = re.compile(r"^[A-Z0-9]{8,32}$")
SERVICE = re.compile(r"^[A-Za-z0-9]{3,64}$")
REGION = re.compile(r"^[a-z]{2}(?:-[a-z0-9]+){1,4}-[0-9]{1,2}$")
CURRENCY = re.compile(r"^[A-Z]{3}$")
RATE = re.compile(r"^(?:0|[1-9]\d{0,20})(?:\.\d{1,20})?$")
PUBLIC_HOST = "pricing.us-east-1.amazonaws.com"
class PriceError(ValueError): pass

def reject_duplicates(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise PriceError("Duplicate field in price offer JSON.")
        result[k]=v
    return result

def load_offer(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX: raise PriceError("Use a regular standalone downloaded JSON file within 32 MiB.")
    with p.open("rb") as stream: raw=stream.read(MAX+1)
    if len(raw)>MAX: raise PriceError("AWS offer file exceeds 32 MiB.")
    try: obj=json.loads(raw.decode("utf-8"),object_pairs_hook=reject_duplicates,parse_constant=lambda _:(_ for _ in ()).throw(PriceError("Invalid numeric value in offer JSON.")))
    except (UnicodeError,json.JSONDecodeError,RecursionError): raise PriceError("Malformed price offer JSON.") from None
    if not isinstance(obj,dict): raise PriceError("Invalid AWS offer document.")
    return obj,hashlib.sha256(raw).hexdigest()

def source_url(value,service,region):
    try: u=urlsplit(value)
    except ValueError: raise PriceError("Invalid public price source URL.") from None
    if u.scheme!="https" or u.netloc!=PUBLIC_HOST or u.query or u.fragment or u.username or u.password:
        raise PriceError("Use exact official regional AWS price list HTTPS URL.")
    match=re.fullmatch(r"/offers/v1\.0/aws/([A-Za-z0-9]{3,64})/(current|[0-9]{8,20})/([a-z0-9-]+)/index\.json",u.path)
    if not match or match[1]!=service or match[3]!=region: raise PriceError("Source URL service/region must match explicit selection.")
    return match[2]

def checked_day(value):
    try: d=date.fromisoformat(value)
    except (ValueError,TypeError): raise PriceError("Use ISO checked date YYYY-MM-DD.") from None
    if d.isoformat()!=value or d>datetime.now(timezone.utc).date(): raise PriceError("Use a valid nonfuture checked date.")
    return value

def source_timestamp(v):
    try: d=datetime.fromisoformat(v.replace("Z","+00:00"))
    except (ValueError,AttributeError): raise PriceError("Invalid or missing publication/effective date.") from None
    if not isinstance(v,str) or not v.endswith("Z") or d.tzinfo is None or d>datetime.now(timezone.utc): raise PriceError("Invalid/future UTC publication/effective date.")
    return v

def number(s):
    if not isinstance(s,str) or not RATE.fullmatch(s): raise PriceError("Unsupported price amount lexical format.")
    try: return format(Decimal(s),"f")
    except InvalidOperation: raise PriceError("Invalid rate amount.") from None

def short(s,label):
    if not isinstance(s,str) or len(s)>160 or not s.strip() or any(ord(c)<32 for c in s): raise PriceError("Invalid bounded "+label+".")
    return s

def extract_offer(offer,digest,*,service,region,sku,currency,source,as_of):
    if not SERVICE.fullmatch(service) or not REGION.fullmatch(region) or not SKU.fullmatch(sku) or not CURRENCY.fullmatch(currency):
        raise PriceError("Use explicit supported service, region, SKU and currency formats.")
    version_path=source_url(source,service,region)
    checked_day(as_of)
    if offer.get("offerCode")!=service: raise PriceError("Offer service does not match selection.")
    version=short(offer.get("version"),"offer version")
    if version_path!="current" and version_path!=version: raise PriceError("Declared version URL does not match file version.")
    publication=source_timestamp(offer.get("publicationDate"))
    if publication[:10]>as_of: raise PriceError("Checked date cannot precede offer publication.")
    products=offer.get("products")
    if not isinstance(products,dict) or sku not in products: raise PriceError("Exact SKU absent from offer.")
    product=products[sku]
    if not isinstance(product,dict) or product.get("sku")!=sku or not isinstance(product.get("attributes"),dict): raise PriceError("Invalid SKU product data.")
    attrs=product["attributes"]
    if attrs.get("regionCode")!=region: raise PriceError("Product regionCode is absent or does not match; global or other-region products unsupported.")
    terms=offer.get("terms")
    ondemand=terms.get("OnDemand") if isinstance(terms,dict) else None
    selected=ondemand.get(sku) if isinstance(ondemand,dict) else None
    if not isinstance(selected,dict) or not selected: raise PriceError("No OnDemand terms for exact SKU.")
    rows=[]
    for term in selected.values():
        if not isinstance(term,dict) or term.get("sku")!=sku or not isinstance(term.get("priceDimensions"),dict): raise PriceError("Invalid SKU OnDemand term.")
        effective=source_timestamp(term.get("effectiveDate"))
        if effective[:10]>as_of: raise PriceError("Checked date cannot precede term effective date.")
        for rate_code,v in term["priceDimensions"].items():
            if len(rows)>=MAX_DIMENSIONS: raise PriceError("Too many price dimensions; inspect source separately.")
            if not isinstance(v,dict) or v.get("rateCode")!=rate_code: raise PriceError("Invalid dimension identity.")
            price=v.get("pricePerUnit")
            if not isinstance(price,dict) or currency not in price: raise PriceError("Requested currency not present in every dimension; do not infer conversion.")
            start=number(v.get("beginRange"))
            end=v.get("endRange")
            if end!="Inf":
                end=number(end)
                if Decimal(end)<Decimal(start): raise PriceError("Invalid price range.")
            applies=v.get("appliesTo")
            if applies is not None and (not isinstance(applies,list) or len(applies)>50 or any(not isinstance(x,str) for x in applies)): raise PriceError("Unsupported dimension applicability.")
            rows.append({"rate_code":short(rate_code,"rate code"),"unit":short(v.get("unit"),"unit"),"begin_range":start,"end_range":end,
                "rate_per_unit":number(price[currency]),"effective_date":effective,"has_specific_applicability":bool(applies)})
    if not rows: raise PriceError("No exact rate dimensions.")
    unique_flat=len(rows)==1 and Decimal(rows[0]["begin_range"])==0 and rows[0]["end_range"]=="Inf" and not rows[0]["has_specific_applicability"]
    public_attrs={k:short(attrs[k],"attribute") for k in ("instanceType","operatingSystem","tenancy","usagetype","operation","location","servicecode","storageClass") if k in attrs and isinstance(attrs[k],str) and attrs[k].strip()}
    return {"kind":"aws_public_offer_ondemand_reference","service":service,"region":region,"sku":sku,"currency":currency,
        "source_url":source,"source_declared_not_verified":True,"sha256_local_file":digest,"offer_version":version,"publication_date":publication,"checked_date":as_of,
        "attributes":public_attrs,"dimensions":rows,"single_flat_dimension_candidate":rows[0] if unique_flat else None,
        "limitations":["Local file only; source URL is operator-declared, hash identifies local bytes not verified download authenticity.",
        "Exact SKU/region/currency OnDemand price dimensions; no blending tiers, Savings Plans, Reserved, Spot, free-tier, credits, taxes, negotiated prices or actual bill estimate.",
        "Single flat dimension is candidate unit price only. Verify usage type/operation, term details, service pricing page, regional commercial conditions, quantity and equivalent workload before entering into OpenLab calculator.",
        "No network, AWS credentials, provider account request or mutation."]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file",required=True)
    parser.add_argument("--service",required=True)
    parser.add_argument("--region",required=True)
    parser.add_argument("--sku",required=True)
    parser.add_argument("--currency",default="USD")
    parser.add_argument("--source",required=True)
    parser.add_argument("--as-of",required=True)
    args=parser.parse_args()
    try:
        offer,digest=load_offer(args.file)
        report=extract_offer(offer,digest,service=args.service,region=args.region,sku=args.sku,currency=args.currency,source=args.source,as_of=args.as_of)
    except (PriceError,OSError,ValueError,TypeError):
        print("Offer validation failed. Verify explicit service, SKU, region, source, terms and bounded file locally. Input data not echoed.")
        return 1
    print(json.dumps(report,indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
