import unittest
from fastapi.testclient import TestClient

from backend.main import create_app

TOKEN = "synthetic-local-api-token-test-1234567890"
AUTH = {"X-OpenCostLab-Token": TOKEN}


def line(day="2026-01-01", cost="10", currency="USD", **changes):
    return {"date": day, "provider":"AWS", "service":"Compute", "resource_id":"demo-id",
            "region":"example-1", "currency":currency, "cost":cost,
            "source":"synthetic test export"} | changes


class IntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app(TOKEN, ["testserver"]), base_url="http://testserver")

    def post(self, endpoint, payload):
        return self.client.post("/v1/billing/"+endpoint, json=payload, headers=AUTH)

    def test_gross_share_credits_and_separate_currencies(self):
        records = [
            line(cost="1.234567891234"),
            line(cost="2.765432108766"),
            line(cost="-1", service="Credit"),
            line(cost="6", provider="Example", service="Storage", region="other"),
            line(cost="0", service="Free tier"),
            line(cost="40", currency="INR"),
            line(cost="0", currency="EUR"),
        ]
        r = self.post("intelligence", {"records":records})
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        currencies = {x["currency"]: x for x in data["currencies"]}
        usd = currencies["USD"]
        self.assertEqual((usd["total"], usd["positive_cost"], usd["credits"]), ("9", "10", "-1"))
        self.assertEqual(currencies["INR"]["total"], "40")
        self.assertEqual(currencies["EUR"]["total"], "0")
        self.assertEqual(usd["by_provider"][0]["name"], "Example")
        self.assertEqual(usd["hotspots"][0]["share_percent"], "60")
        self.assertEqual(usd["hotspots"][1]["share_percent"], "40")
        self.assertTrue(all(h["positive_cost"] != "0" for h in usd["hotspots"]))
        self.assertEqual(currencies["EUR"]["hotspots"], [])
        self.assertIsNone(currencies["EUR"]["by_provider"][0]["share_percent"])
        self.assertEqual(data["data_quality"]["currency_count"], 3)

    def test_missing_months_and_zero_month_distinguished(self):
        records = [
            line("2026-01-05","0"), line("2026-02-01","10"), line("2026-03-01","-2"),
            line("2026-04-01","4"), line("2026-06-01","5"), line("2026-07-01","10"),
            line("2026-02-01","100","INR"),
        ]
        r = self.post("intelligence", {"records":records,"expected_months":["2025-12","2026-08"]})
        self.assertEqual(r.status_code,200,r.text)
        data=r.json()
        usd=next(c for c in data["currencies"] if c["currency"] == "USD")
        by_month={m["month"]:m for m in usd["months"]}
        self.assertEqual(data["data_quality"]["missing_months"], ["2025-12","2026-05","2026-08"])
        self.assertEqual(by_month["2026-01"]["cost"],"0")
        self.assertEqual(by_month["2026-01"]["coverage"],"unverified")
        self.assertIsNone(by_month["2026-05"]["cost"])
        self.assertEqual(by_month["2026-05"]["coverage"],"missing")
        self.assertEqual(by_month["2026-02"]["change"],"10")
        self.assertIsNone(by_month["2026-02"]["change_percent"])
        self.assertEqual(by_month["2026-03"]["change"],"-12")
        self.assertEqual(by_month["2026-03"]["change_percent"],"-120")
        self.assertEqual(by_month["2026-04"]["change"],"6")
        self.assertIsNone(by_month["2026-04"]["change_percent"])
        self.assertIsNone(by_month["2026-06"]["change"])
        self.assertEqual(by_month["2026-07"]["change_percent"],"100")
        inr=next(c for c in data["currencies"] if c["currency"]=="INR")
        self.assertIn("2026-01",inr["missing_months"])

    def test_budget_warning_threshold_and_unknown_currency(self):
        records=[line("2026-01-01","79.99"),line("2026-02-01","80"),
                 line("2026-03-01","100"),line("2026-04-01","100.01"),
                 line("2026-06-01","-2"),line("2026-01-02","0","INR")]
        budgets=[{"currency":"USD","monthly_limit":"100"},
                 {"currency":"INR","monthly_limit":"0"},
                 {"currency":"EUR","monthly_limit":"200","warning_percent":"90"}]
        r=self.post("intelligence",{"records":records,"budgets":budgets})
        self.assertEqual(r.status_code,200,r.text)
        currencies={c["currency"]:c for c in r.json()["currencies"]}
        usd=currencies["USD"]
        self.assertEqual([m["budget_status"] for m in usd["months"]],
                         ["within","near_limit","at_limit","over","unknown","within"])
        self.assertEqual(usd["months"][1]["budget_used_percent"],"80")
        self.assertEqual(usd["months"][5]["budget_used_percent"],"-2")
        self.assertEqual(currencies["INR"]["months"][0]["budget_status"],"at_limit")
        self.assertIsNone(currencies["INR"]["months"][0]["budget_used_percent"])
        self.assertIsNone(currencies["EUR"]["total"])
        self.assertEqual(currencies["EUR"]["record_count"],0)
        self.assertTrue(all(m["budget_status"]=="unknown" for m in currencies["EUR"]["months"]))

    def test_duplicate_provenance_and_group_limit(self):
        a=line(cost="1",source=None)
        records=[a,a]+[line(cost=str(i+1),service=f"Service-{i}",resource_id=f"r-{i}") for i in range(105)]
        r=self.post("intelligence",{"records":records})
        self.assertEqual(r.status_code,200,r.text)
        d=r.json()
        self.assertEqual(d["data_quality"]["duplicate_rows"],1)
        self.assertEqual(d["data_quality"]["missing_source_rows"],2)
        usd=d["currencies"][0]
        self.assertEqual(usd["total"],str(2+sum(range(1,106))))
        self.assertEqual(len(usd["by_service"]),100)
        self.assertEqual(usd["group_counts"]["by_service"],106)
        self.assertEqual(len(usd["hotspots"]),20)
        self.assertIn("by_service",usd["truncated"])
        self.assertIn("hotspots",usd["truncated"])
        self.assertEqual(usd["sources"][0]["record_count"],105)

    def test_invalid_scopes_and_security(self):
        base={"records":[line()]}
        for change in [
            {"expected_months":["2026-13"]},{"expected_months":["0000-01"]},
            {"expected_months":["2026-01","2026-01"]},{"expected_months":["1900-01"]},
            {"budgets":[{"currency":"USD","monthly_limit":"10"},{"currency":"USD","monthly_limit":"11"}]},
            {"budgets":[{"currency":"USD","monthly_limit":"10","warning_percent":"101"}]},
            {"budgets":[{"currency":"USD","monthly_limit":"10","warning_percent":"0"}]},
            {"budgets":[{"currency":"USD","monthly_limit":10}]},
            {"records":[line(cost="=2+2")]},{"records":[]},{"records":[line()],"unknown":"private-value"},
        ]:
            r=self.post("intelligence",base|change)
            self.assertEqual(r.status_code,422,r.text)
            self.assertNotIn("private-value",r.text)
        self.assertEqual(self.client.post("/v1/billing/intelligence",json=base).status_code,401)


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app(TOKEN, ["testserver"]), base_url="http://testserver")
        self.csv = "Date,Service,Price,Location,Id,Curr,Description\n02/03/2026,Storage,1.25,EU,res-1,EUR,Synthetic data\n02/03/2026,Credit,-0.25,EU,res-1,EUR,Synthetic data"
        self.mapping={"date":{"column":"Date"},"provider":{"constant":"Example"},
                      "service":{"column":"Service"},"resource_id":{"column":"Id"},
                      "region":{"column":"Location"},"currency":{"column":"Curr"},
                      "cost":{"column":"Price"},"source":{"column":"Description"}}

    def post(self, endpoint, payload):
        return self.client.post("/v1/billing/"+endpoint, json=payload, headers=AUTH)

    def test_long_mapping_and_provenance(self):
        r=self.post("map",{"csv":self.csv,"mapping":self.mapping,"date_format":"DD/MM/YYYY"})
        self.assertEqual(r.status_code,200,r.text)
        d=r.json()
        self.assertEqual(d["kind"],"user_mapped_billing")
        self.assertEqual(d["totals"],{"EUR":"1"})
        self.assertEqual(d["records"][0]["date"],"2026-03-02")
        self.assertEqual(d["records"][1]["cost"],"-0.25")
        self.assertEqual(d["mapping_provenance"]["mapping"]["provider"]["constant"],"Example")
        self.assertEqual(d["mapping_provenance"]["date_granularity"],"day")
        self.assertIn("mapping_is_user_supplied",d["mapping_provenance"])
        export=self.post("export",{"records":d["records"]})
        self.assertEqual(export.status_code,200)

    def test_mapping_rejects_guesses_and_malformed(self):
        base={"csv":self.csv,"mapping":self.mapping,"date_format":"DD/MM/YYYY"}
        for change in [
            {"mapping":self.mapping|{"cost":{"constant":"1","column":"Price"}}},
            {"mapping":self.mapping|{"cost":{"column":"Unknown"}}},
            {"mapping":{k:v for k,v in self.mapping.items() if k!="region"}},
            {"mapping":self.mapping|{"usage":{"constant":"1"}}},
            {"mapping":self.mapping|{"unknown":{"constant":"private-value"}}},
            {"csv":self.csv.replace("Date,Service","Date,Date")},
            {"csv":self.csv.replace("1.25","=2+2")},
            {"csv":self.csv.replace("02/03/2026","31/02/2026")},
            {"csv":self.csv.replace("Storage","\"Storage")},
            {"csv":self.csv+"\nTotal,Storage,1.00,EU,res-1,EUR,Total"},
            {"date_format":"YYYY-MM-DD"},
        ]:
            r=self.post("map",base|change)
            self.assertEqual(r.status_code,422,r.text)
            self.assertNotIn("private-value",r.text)

    def wide(self):
        return {"csv":"Time,Compute($),Storage($),Total($)\n2026-01,1.234567891234,2.765432108766,4\n2026-02,-1,0,-1",
                "date_column":"Time","provider":"AWS","currency":"USD","date_format":"YYYY-MM",
                "source":"Synthetic Cost Explorer-like table, not live report",
                "cost_columns":[
                    {"column":"Compute($)","service":"Compute","region":"not provided","resource_id":"aggregate"},
                    {"column":"Storage($)","service":"Storage","region":"not provided","resource_id":"aggregate"},
                ]}

    def test_wide_mapping_selects_only_explicit_cost_columns(self):
        r=self.post("map-wide",self.wide())
        self.assertEqual(r.status_code,200,r.text)
        d=r.json()
        self.assertEqual(d["row_count"],4)
        self.assertEqual(d["totals"],{"USD":"3"})
        self.assertEqual(d["records"][0]["date"],"2026-01-01")
        self.assertEqual(d["mapping_provenance"]["date_granularity"],"month_start")
        self.assertEqual([x["service"] for x in d["records"]],["Compute","Storage","Compute","Storage"])

    def test_wide_reject_empty_cost_and_overflow(self):
        base=self.wide()
        for changes in [
            {"csv":base["csv"].replace("-1,0,-1","-1,,-1")},
            {"csv":base["csv"]+"\nTotal,3,0,3"},
            {"cost_columns":base["cost_columns"]+[base["cost_columns"][0]]},
            {"cost_columns":[base["cost_columns"][0]|{"column":"Time"}]},
            {"cost_columns":[base["cost_columns"][0]|{"column":"missing"}]},
        ]:
            r=self.post("map-wide",base|changes)
            self.assertEqual(r.status_code,422,r.text)
        # 5,001 time rows × two selected cost columns is >10,000 normalized records.
        r=self.post("map-wide",base|{"csv":"Time,Compute($),Storage($),Total($)\n"+"\n".join(["2026-01,1,2,3"]*5001)})
        self.assertEqual(r.status_code,422,r.text)


if __name__ == "__main__":
    unittest.main()
