import json
import subprocess
import sys
import unittest

from tools.slo_budget_review import InvalidEvidence, MAX_BYTES, MAX_COUNT, review


def data(windows, target=999000, confirmed=True):
    return {"schema_version": 1, "target_success_ppm": target,
            "disjoint_scope_confirmed": confirmed, "windows": windows}


def row(total, success):
    return {"total_requests": total, "successful_requests": success}


def inspect(windows, target=999000, confirmed=True):
    return review(json.dumps(data(windows, target, confirmed)).encode())


class SloBudgetReviewTests(unittest.TestCase):
    def test_weighted_aggregate_not_average_of_percentages(self):
        result = inspect([row(100, 98), row(9900, 9892)])
        self.assertEqual(result["status"], "computed")
        agg = result["aggregate"]
        self.assertEqual(agg["total_requests"], 10000)
        self.assertEqual(agg["unsuccessful_requests"], 10)
        self.assertEqual(agg["maximum_unsuccessful_requests_at_target"], 10)
        self.assertEqual(agg["target_review"], "within_target")
        self.assertEqual(agg["observed_burn_rate_fraction"], {"numerator":10000000,"denominator":10000000})

    def test_integer_boundary_and_excess(self):
        agg = inspect([row(999, 998)])["aggregate"]
        self.assertEqual(agg["maximum_unsuccessful_requests_at_target"], 0)
        self.assertEqual(agg["target_review"], "below_target")
        self.assertEqual(agg["excess_unsuccessful_requests"], 1)
        self.assertEqual(inspect([row(2000, 1999)])["aggregate"]["remaining_unsuccessful_request_budget"], 1)

    def test_missing_and_empty_never_pass(self):
        a = inspect([row(100, 100), row(100, None), row(None, None), row(0, 0)])
        self.assertEqual(a["status"], "missing_evidence")
        self.assertEqual(a["missing_evidence_windows"], 2)
        self.assertEqual(a["zero_request_windows"], 1)
        self.assertIsNone(a["aggregate"])
        self.assertEqual(inspect([row(0, 0)])["status"], "zero_requests")
        self.assertIsNone(inspect([row(0, 0)])["aggregate"])

    def test_perfect_target_and_large_exact_counts(self):
        a = inspect([row(MAX_COUNT, MAX_COUNT - 1)], target=1000000)["aggregate"]
        self.assertEqual(a["target_review"], "below_target")
        self.assertIsNone(a["observed_burn_rate_fraction"])
        self.assertEqual(a["excess_unsuccessful_requests"], 1)
        b = inspect([row(MAX_COUNT, MAX_COUNT)] * 512)["aggregate"]
        self.assertEqual(b["total_requests"], MAX_COUNT * 512)
        self.assertEqual(b["target_review"], "within_target")

    def test_invalid_shape_values_and_privacy(self):
        malformed = [data([row(1, 2)]), data([row(True, 1)]), data([row(1, -1)]),
                     data([row(MAX_COUNT + 1, 0)]), data([row(1, 1)], target=0),
                     data([row(1, 1)], target=1000001), data([row(1, 1)], confirmed=False),
                     data([]), data([row(0, 0)] * 513),
                     data([{"total_requests":1, "successful_requests":1,"service":"secret"}])]
        for payload in malformed:
            with self.subTest(payload=str(payload)[:100]), self.assertRaises(InvalidEvidence):
                review(json.dumps(payload).encode())
        for raw in [b'{"schema_version":1,"schema_version":1}', b'{"n":1.0}', b'{"n":1e3}',
                    b'{"n":-0}', b'{"n":NaN}', b'\xff', b'['*(MAX_BYTES+1)]:
            with self.assertRaises(InvalidEvidence):
                review(raw)

    def test_cli_success_and_fail_closed(self):
        command = [sys.executable, "tools/slo_budget_review.py"]
        ok = subprocess.run(command, input=json.dumps(data([row(100, 100)])).encode(),
                            capture_output=True)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)["aggregate"]["target_review"], "within_target")
        bad = subprocess.run(command, input=b'{"secret":"private_token_value"}',capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, b"")
        self.assertNotIn(b"private_token_value", bad.stderr)


if __name__ == "__main__":
    unittest.main()
