import unittest,json,tempfile
from decimal import Decimal
from pathlib import Path
from tools.gcp_catalog import extract,read_page,CatalogError
SERVICE="6F81-5844-456A"
SKU="D041-B8A1-6E0B"
TIME="2026-01-01T00:00:00Z"
SOURCE="https://cloudbilling.googleapis.com/v1/services/"+SERVICE+"/skus"
def fixture():
    return {"skus":[{"skuId":SKU,"name":"services/"+SERVICE+"/skus/"+SKU,"serviceProviderName":"Google","serviceRegions":["us-central1"],"description":"Synthetic service reference","category":{"usageType":"OnDemand"},"pricingInfo":[{"effectiveTime":TIME,"pricingExpression":{"usageUnit":"GBy","displayQuantity":Decimal("1000"),"baseUnit":"By","baseUnitConversionFactor":Decimal("1073741824"),"tieredRates":[{"startUsageAmount":Decimal(0),"unitPrice":{"currencyCode":"USD","units":"0","nanos":Decimal(100000)}}]}}]}]}
def ref(doc,**kwargs):
    x={"service":SERVICE,"sku":SKU,"region":"us-central1","currency":"USD","effective_time":TIME,"source":SOURCE,"as_of":"2026-01-01"};x.update(kwargs);return extract(doc,"0"*64,**x)
class CatalogTests(unittest.TestCase):
    def test_money_nanos_and_display_not_multiplier(self):
        r=ref(fixture());self.assertEqual(r["tiers"][0]["unit_price"],"0.0001");self.assertEqual(r["display_quantity"],"1000");self.assertIsNotNone(r["single_tier_reference_candidate"])
    def test_tiers_and_aggregation_not_collapsed(self):
        f=fixture();p=f["skus"][0]["pricingInfo"][0];p["aggregationInfo"]={"aggregationLevel":"ACCOUNT"};p["pricingExpression"]["tieredRates"].append({"startUsageAmount":Decimal("20"),"unitPrice":{"currencyCode":"USD","units":"1","nanos":Decimal(1)}});r=ref(f);self.assertIsNone(r["single_tier_reference_candidate"]);self.assertEqual(r["tiers"][1]["unit_price"],"1.000000001")
    def test_scope_and_key_refusal(self):
        for x in ({"region":"europe-west1"},{"currency":"INR"},{"source":SOURCE+"?key=private"},{"effective_time":"2025-01-01T00:00:00Z"}):
            with self.assertRaises(CatalogError):ref(fixture(),**x)
    def test_file_hash_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"page.json";p.write_text('{"skus":[],"nextPageToken":"unneeded"}');doc,digest=read_page(p);self.assertEqual(len(digest),64)
            p.write_text('{"skus":[],"skus":[]}');
            with self.assertRaises(CatalogError):read_page(p)
