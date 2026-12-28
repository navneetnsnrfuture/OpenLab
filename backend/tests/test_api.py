import csv
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.engine import parse_billing, BillingError
from backend.main import create_app, BODY_LIMIT
from backend.ledger import save_snapshot, load_snapshot

TOKEN = "synthetic-local-api-token-test-0123456789"
AUTH = {"X-OpenCostLab-Token": TOKEN}
HEADER = "date,provider,service,resource_id,region,currency,cost"
CSV = HEADER + "\n2026-02-01,AWS,EC2,example-1,us-east-1,USD,1.234567891234\n2026-02-01,AWS,Credit,example-2,us-east-1,USD,-0.234567891234\n2026-02-01,Example,Storage,example-3,India,INR,9.90\n"


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app(TOKEN, ["testserver"]), base_url="http://testserver")

    def post(self, path, data, **kwargs):
        return self.client.post("/v1/" + path, json=data, headers=AUTH | kwargs.pop("headers", {}), **kwargs)

    def line(self, **updates):
        return {"name": "Test compute", "quantity": "3", "unit_price": "0.10",
                "source_url": "https://example.org/pricing", "region": "test-region",
                "as_of": "2026-02-01", "unit": "hours"} | updates

    def test_health_and_auth(self):
        r = self.client.get("/health")
        self.assertEqual(r.json(), {"status": "ok"})
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(self.client.post("/v1/calculate", json={}).status_code, 401)
        self.assertEqual(self.post("calculate", {}, headers={"X-OpenCostLab-Token": "bad"}).status_code, 401)
        with patch.dict(os.environ, {"OCL_API_TOKEN": ""}):
            with self.assertRaises(RuntimeError):
                create_app()
        with self.assertRaises(RuntimeError):
            create_app(TOKEN, ["*"])

    def test_csrf_and_rebinding(self):
        for headers, status in [
            ({"Origin": "https://attacker.example"}, 403),
            ({"Origin": "null"}, 403),
            ({"Sec-Fetch-Site": "same-origin"}, 403),
            ({"Host": "attacker.example"}, 400),
            ({"Host": "testserver:99999"}, 400),
            ({"Host": "testserver:" + "9" * 5000}, 400),
        ]:
            with self.subTest(headers=headers):
                self.assertEqual(self.post("calculate", {}, headers=headers).status_code, status)
        r = self.client.options("/v1/calculate", headers={"Origin": "https://evil.example",
                               "Access-Control-Request-Method": "POST"})
        self.assertNotIn("access-control-allow-origin", r.headers)

    def test_content_type_and_body_limit(self):
        url = "/v1/calculate"
        self.assertEqual(self.client.post(url, data={"x": "x"}, headers=AUTH).status_code, 415)
        self.assertEqual(self.client.post(url, content=b"{" + b"x" * BODY_LIMIT,
                         headers=AUTH | {"Content-Type": "application/json"}).status_code, 413)
        # Iterator request has chunked transfer and no advertised Content-Length.
        self.assertEqual(self.client.post(url, content=iter([b"x" * BODY_LIMIT, b"x"]),
                         headers=AUTH | {"Content-Type": "application/json"}).status_code, 413)
        for raw in ('{"cost":1,"cost":2}', '{"nan":NaN}', '{', '[]', r'{"name":"\ud800"}', '{"nested":' + '[' * 20 + '0' + ']' * 20 + '}'):
            self.assertEqual(self.client.post(url, content=raw, headers=AUTH | {"Content-Type":"application/json"}).status_code, 400)

    def test_calculate_exact_money_profit_and_provenance(self):
        payload = {"currency": "USD", "lines": [self.line(), self.line(quantity="1", unit_price="0.2")],
                   "users": 3, "revenue": "1.00"}
        response = self.post("calculate", payload)
        self.assertEqual(response.status_code, 200, response.text)
        r = response.json()
        self.assertEqual(r["total"], "0.5")
        self.assertEqual(r["lines"][0]["cost"], "0.3")
        self.assertEqual(r["lines"][0]["source_url"], payload["lines"][0]["source_url"])
        self.assertEqual(r["cost_per_user"], "0.166667")
        self.assertEqual(r["profit"], "0.5")
        self.assertEqual(r["margin_percent"], "50")
        self.assertEqual(r["kind"], "estimate_manual_rates")

    def test_zero_unknown_and_large_decimal(self):
        data = {"currency": "INR", "lines": [self.line(quantity="0", unit_price="0")], "users": 0, "revenue": "0"}
        r = self.post("calculate", data).json()
        self.assertEqual(r["total"], "0")
        self.assertIsNone(r["cost_per_user"])
        self.assertIsNone(r["margin_percent"])
        self.assertEqual(r["profit"], "0")
        r = self.post("calculate", {"currency": "USD", "lines":[self.line(quantity="99999999999999.999999999999",unit_price="0.000000000001")]}).json()
        self.assertEqual(r["total"], "99.999999999999999999999999")
        self.assertIsNone(r["profit"])

    def test_validation_no_echo(self):
        base = {"currency":"USD", "lines":[self.line()]}
        for altered in [
            {"currency":"usd"}, {"users":-1}, {"users":True}, {"revenue":1.2}, {"currency":"<script>"},
            {"extra":"SECRET-NOT-REFLECTED"}, {"lines":[]},
            {"lines":[self.line(unit_price="NaN")]}, {"lines":[self.line(unit_price="1e5")]},
            {"lines":[self.line(unit_price="-1")]}, {"lines":[self.line(quantity=1)]},
            {"lines":[self.line(as_of="2026-02-30")]},
            {"lines":[self.line(source_url="https://name:SECRET-NOT-REFLECTED@example.org/p")]},
            {"lines":[self.line(source_url="file:///etc/passwd")]},
        ]:
            with self.subTest(altered=altered):
                r = self.post("calculate", base | altered)
                self.assertEqual(r.status_code, 422, r.text)
                self.assertNotIn("SECRET-NOT-REFLECTED", r.text)

    def test_billing_totals_and_credits(self):
        r = self.post("billing/import", {"csv": CSV})
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        self.assertEqual(data["totals"], {"INR":"9.9","USD":"1"})
        self.assertEqual(data["row_count"], 3)
        self.assertEqual(data["records"][0]["cost"], "1.234567891234")
        self.assertIsNone(data["records"][0]["usage"])

    def test_malformed_billing(self):
        for bad_csv in [
            HEADER + ",cost\n",
            HEADER + "\n2026-02-30,AWS,EC2,r,US,USD,1",
            HEADER + "\n2026-02-01,AWS,EC2,r,US,USD,1,extra",
            HEADER + '\n2026-02-01,AWS,"Unclosed,r,US,USD,1',
            HEADER + "\n2026-02-01,AWS,EC2,r,US,USD,=2+2",
            HEADER + "\n2026-02-01,AWS,EC2,r,US,USD,1e9",
            HEADER,
            HEADER + "\n" + "\n".join(["2026-02-01,AWS,EC2,id,US,USD,1"] * 10001),
            HEADER + ",usage\n2026-02-01,AWS,EC2,id,US,USD,1,2",
        ]:
            with self.subTest(csv=bad_csv[:100]):
                self.assertEqual(self.post("billing/import", {"csv":bad_csv}).status_code, 422)

    def test_export_csv_formula_safety(self):
        input_csv = HEADER + "\n2026-02-01,AWS,EC2,\"=HYPERLINK(\"\"https://evil.example\"\")\",US,USD,-1\n"
        records = self.post("billing/import", {"csv":input_csv}).json()["records"]
        r = self.post("billing/export", {"records": records})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.headers["content-type"].startswith("text/csv"))
        parsed = list(csv.DictReader(io.StringIO(r.text)))
        self.assertTrue(parsed[0]["resource_id"].startswith("'="))
        self.assertEqual(parsed[0]["cost"], "-1")

    def test_scenario(self):
        data = {"currency":"USD","fixed_monthly_cost":"20","variable_monthly_cost":"80",
                "current_hours":"744","proposed_hours":"372"}
        r = self.post("scenario", data).json()
        self.assertEqual((r["current_total"],r["proposed_total"],r["savings"],r["savings_percent"]), ("100","60","40","40"))
        self.assertEqual(self.post("scenario", data | {"proposed_hours":"0"}).json()["proposed_total"], "20")
        self.assertEqual(self.post("scenario", data | {"current_hours":"0"}).status_code, 422)
        self.assertEqual(self.post("scenario", data | {"proposed_hours":"745"}).status_code, 422)
        r = self.post("scenario", data | {"fixed_monthly_cost":"0","variable_monthly_cost":"0"}).json()
        self.assertIsNone(r["savings_percent"])

    def test_recommendation_unknown_peak_and_idle(self):
        data = {"currency":"USD","monthly_cost":"42","resource_type":"VM",
                "cpu_avg_percent":"10","cpu_peak_percent":"25","ram_avg_percent":"20","ram_peak_percent":"40","monthly_hours":"100"}
        r = self.post("recommend", data).json()["recommendations"]
        self.assertEqual(r[0]["title"], "Evaluate a smaller capacity tier")
        self.assertTrue(all(item["estimated_savings"] is None for item in r))
        self.assertIn("Collect", self.post("recommend", data | {"ram_peak_percent":None}).json()["recommendations"][0]["title"])
        self.assertIn("peak", self.post("recommend", data | {"cpu_peak_percent":"99"}).json()["recommendations"][0]["title"])
        all_zero = {f"{metric}_{stat}_percent":"0" for metric in ("cpu","ram") for stat in ("avg","peak")}
        self.assertIn("zero", self.post("recommend", data | all_zero).json()["recommendations"][0]["title"])
        self.assertEqual(self.post("recommend", data | {"cpu_peak_percent":"5"}).status_code, 422)
        self.assertEqual(self.post("recommend", data | {"ram_peak_percent":"101"}).status_code, 422)

    def test_architecture(self):
        data = {"workload":"local telemetry analytics", "currency":"USD", "budget_monthly":"0",
                "realtime":True, "offline":True, "database_preference":"DuckDB"}
        r = self.post("architecture", data)
        self.assertEqual(r.status_code, 200, r.text)
        names = [x["technology"] for x in r.json()["recommendations"]]
        self.assertIn("SQLite + local service", names)
        self.assertIn("WebSocket + durable database", names)
        self.assertIn("DuckDB / ClickHouse", names)
        self.assertIn("Local or existing capacity", names)

    def test_sqlite_optional_snapshot_and_existing_guard(self):
        records = parse_billing(CSV)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snapshot.sqlite"
            save_snapshot(path, records)
            self.assertEqual(load_snapshot(path)["totals"], {"INR":"9.9","USD":"1"})
            with self.assertRaises(FileExistsError):
                save_snapshot(path, records)
            if os.name == "posix":
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            # Unknown path read-only does not create anything.
            with self.assertRaises(Exception):
                load_snapshot(Path(tmp)/"missing.sqlite")
            self.assertFalse((Path(tmp)/"missing.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
