import json
from pathlib import Path
import subprocess
import sys
import unittest

from tools.quota_pacing_review import review, InvalidEvidence, MAX_BYTES, MAX_VALUE


def data(rows, elapsed=10, duration=30, **overrides):
    value = dict(schema_version=1, scope_and_units_confirmed=True,
                 elapsed_seconds=elapsed, period_seconds=duration, metrics=rows)
    value.update(overrides)
    return json.dumps(value).encode()


class QuotaPacingTests(unittest.TestCase):
    def test_independent_meters_and_exact_fraction(self):
        r = review(data([dict(allowance=100, consumed=35),
                         dict(allowance=10_000, consumed=200)], elapsed=7, duration=30))
        self.assertNotIn("aggregate", r)
        self.assertEqual(r["elapsed_fraction"], {"numerator": 7, "denominator": 30})
        a, b = r["metrics"]
        self.assertEqual(a["remaining"], 65)
        self.assertEqual(a["linear_scenario"], {"consumption_at_period_end": {"numerator":150,"denominator":1},"comparison_to_allowance":"above"})
        self.assertEqual(b["linear_scenario"]["consumption_at_period_end"], {"numerator":6000,"denominator":7})
        self.assertEqual(b["linear_scenario"]["comparison_to_allowance"], "below")

    def test_missing_and_zero_evidence(self):
        a,b,c,d=review(data([dict(allowance=None, consumed=2),dict(allowance=0,consumed=2),
                              dict(allowance=0,consumed=0),dict(allowance=100,consumed=None)]))["metrics"]
        self.assertEqual(a["status"], "missing_evidence")
        self.assertIsNone(a["linear_scenario"])
        self.assertEqual(b["status"], "exceeded")
        self.assertEqual(b["overage"], 2)
        self.assertIsNone(b["consumption_fraction"])
        self.assertEqual(c["status"],"exhausted")
        self.assertIsNone(d["remaining"])

    def test_boundary_timing(self):
        row = [dict(allowance=100,consumed=100)]
        self.assertIsNone(review(data(row,elapsed=0))["metrics"][0]["linear_scenario"])
        self.assertEqual(review(data(row,elapsed=30))["metrics"][0]["linear_scenario"]["comparison_to_allowance"],"equal")
        r=review(data([dict(allowance=MAX_VALUE,consumed=MAX_VALUE)],elapsed=1,duration=366*86400))
        self.assertEqual(r["metrics"][0]["linear_scenario"]["consumption_at_period_end"]["numerator"],MAX_VALUE*366*86400)

    def test_strict_shape_types_bounds(self):
        row=[dict(allowance=100,consumed=10)]
        for raw in [
            data(row,scope_and_units_confirmed=False),data(row,elapsed=31),
            data(row,duration=0),data(row,duration=366*86400+1),
            data([dict(allowance=True,consumed=10)]),data([dict(allowance=1.2,consumed=0)]),
            data([dict(allowance=MAX_VALUE+1,consumed=1)]),data([dict(allowance=-1,consumed=0)]),
            data([dict(allowance=100,consumed=10,account="private")]),data([]),
            data(row*513), data(row,schema_version=True),
            data(row).replace(b'"schema_version": 1',b'"schema_version":1,"schema_version":1'),
            b' '* (MAX_BYTES+1), b'{"x":NaN}',
        ]:
            with self.subTest(raw=raw[:80]):
                with self.assertRaises(InvalidEvidence): review(raw)

    def test_cli_output_and_failure_no_input_echo(self):
        cmd=[sys.executable,str(Path(__file__).resolve().parents[1]/"tools/quota_pacing_review.py")]
        ok=subprocess.run(cmd,input=data([dict(allowance=100,consumed=70)]),capture_output=True)
        self.assertEqual(ok.returncode,0)
        self.assertEqual(json.loads(ok.stdout)["metrics"][0]["remaining"],30)
        secret=b'{"private":"DO_NOT_ECHO"}'
        bad=subprocess.run(cmd,input=secret,capture_output=True)
        self.assertEqual(bad.returncode,2)
        self.assertFalse(bad.stdout)
        self.assertNotIn(b"DO_NOT_ECHO",bad.stderr)

    def test_unknown_not_assumed_free_and_no_meter_labels(self):
        r=review(data([dict(allowance=None,consumed=0),dict(allowance=50,consumed=0)]))
        self.assertEqual(r["metrics"][0]["status"],"missing_evidence")
        self.assertEqual(r["metrics"][1]["linear_scenario"]["consumption_at_period_end"],{"numerator":0,"denominator":1})
        self.assertEqual(set(r["metrics"][1]),{"metric_index","status","remaining","overage","consumption_fraction","linear_scenario"})


if __name__ == "__main__":
    unittest.main()
