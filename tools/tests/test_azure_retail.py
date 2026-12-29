import unittest,tempfile,json
from pathlib import Path
from decimal import Decimal
from tools.azure_retail import read_page,extract,PriceError
METER="000a794b-bdb0-58be-a0cd-0c3a0f222923"
SOURCE="https://prices.azure.com/api/retail/prices?$filter=serviceName%20eq%20%27Virtual%20Machines%27%20and%20armRegionName%20eq%20%27eastus%27"
def item():
    return {"meterId":METER,"serviceName":"Virtual Machines","armRegionName":"eastus","armSkuName":"Standard_B1s","currencyCode":"USD","type":"Consumption","isPrimaryMeterRegion":True,"productName":"Synthetic VM","skuName":"B1s","meterName":"B1s","unitOfMeasure":"1 Hour","retailPrice":Decimal("0.012345"),"unitPrice":Decimal("0.012345"),"tierMinimumUnits":Decimal("0"),"effectiveStartDate":"2026-01-01T00:00:00Z"}
def ref(doc,**kwargs):
    a={"service":"Virtual Machines","region":"eastus","sku":"Standard_B1s","meter":METER,"currency":"USD","source":SOURCE,"as_of":"2026-01-01"};a.update(kwargs);return extract(doc,"0"*64,**a)
class RetailTests(unittest.TestCase):
    def test_exact_single_page_and_uncombined(self):
        r=ref({"Items":[item()],"NextPageLink":None});self.assertEqual(r["single_page_candidate"]["retail_price"],"0.012345")
        self.assertIsNone(ref({"Items":[item()],"NextPageLink":"https://example.org/private"})["single_page_candidate"])
        two={**item(),"tierMinimumUnits":Decimal("100"),"retailPrice":Decimal("0.01")}
        self.assertIsNone(ref({"Items":[item(),two]})["single_page_candidate"])
    def test_wrong_meter_region_type_and_source(self):
        for opts in ({"region":"westus"},{"currency":"EUR"},{"source":"https://example.org/prices"},{"source":SOURCE+"&token=secret"},{"as_of":"2025-01-01"}):
            with self.assertRaises(PriceError):ref({"Items":[item()]},**opts)
        for row in ({**item(),"isPrimaryMeterRegion":False},{**item(),"type":"Reservation"},{**item(),"meterName":"B1s Spot"}):
            with self.assertRaises(PriceError):ref({"Items":[row]})
    def test_json_exact_decimals_duplicate_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"page.json";p.write_text('{"Items":[{"retailPrice":0.1234567890123456789}]}');doc,digest=read_page(p);self.assertEqual(doc["Items"][0]["retailPrice"],Decimal("0.1234567890123456789"));self.assertEqual(len(digest),64);p.write_text('{"Items":[],"Items":[]}');
            with self.assertRaises(PriceError):read_page(p)
