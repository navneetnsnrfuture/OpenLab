import json,tempfile,unittest
from pathlib import Path
from tools.aws_offer import load_offer,extract_offer,PriceError
SKU="FIXTURESYNTHETIC"
SOURCE="https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSLambda/current/us-east-1/index.json"
def fixture():
    return {"offerCode":"AWSLambda","version":"20260101000000","publicationDate":"2026-01-01T00:00:00Z","products":{SKU:{"sku":SKU,"attributes":{"regionCode":"us-east-1","usagetype":"Fixture-Usage","operation":"Synthetic"}}},"terms":{"OnDemand":{SKU:{"fixtureterm":{"sku":SKU,"effectiveDate":"2026-01-01T00:00:00Z","priceDimensions":{"fixture.rate":{"rateCode":"fixture.rate","unit":"Requests","beginRange":"0","endRange":"Inf","pricePerUnit":{"USD":"0.0000002"},"appliesTo":[]}}}}}}}
def extract(obj,**kwargs):
    args={"service":"AWSLambda","region":"us-east-1","sku":SKU,"currency":"USD","source":SOURCE,"as_of":"2026-01-01"}
    args.update(kwargs)
    return extract_offer(obj,"0"*64,**args)
class OfferTests(unittest.TestCase):
    def test_exact_sku_region_rate_candidate(self):
        r=extract(fixture());self.assertEqual(r["single_flat_dimension_candidate"]["rate_per_unit"],"0.0000002");self.assertTrue(r["source_declared_not_verified"]);self.assertEqual(r["attributes"]["usagetype"],"Fixture-Usage")
    def test_tier_references_not_collapsed(self):
        f=fixture();term=f["terms"]["OnDemand"][SKU]["fixtureterm"]["priceDimensions"]
        term["fixture.rate"]["endRange"]="1000";term["tier.second"]={**term["fixture.rate"],"rateCode":"tier.second","beginRange":"1000","endRange":"Inf"}
        r=extract(f);self.assertEqual(len(r["dimensions"]),2);self.assertIsNone(r["single_flat_dimension_candidate"])
    def test_region_currency_source_date_reject(self):
        for options in ({"region":"us-west-2"},{"currency":"EUR"},{"source":SOURCE+"?secret=x"},{"source":"https://example.org/offer"},{"as_of":"2025-01-01"},{"sku":"MISSINGSKU"},):
            with self.assertRaises(PriceError): extract(fixture(),**options)
    def test_input_file_digest_and_duplicate_guard(self):
        with tempfile.TemporaryDirectory() as folder:
            f=Path(folder)/"offer.json";f.write_text(json.dumps(fixture()))
            obj,digest=load_offer(f);self.assertEqual(len(digest),64);self.assertEqual(extract(obj)["sku"],SKU)
            f.write_text('{"a":1,"a":2}')
            with self.assertRaises(PriceError): load_offer(f)
