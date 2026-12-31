import json
import subprocess
import sys
import unittest

from tools.subscription_renewal_review import InvalidEvidence, MAX_BYTES, review


def row(amount=1200, period=12, next_date="2027-01-01", enabled=True):
    return dict(renewal_enabled=enabled, charge_minor_units=amount,
                period_months=period, next_charge_date=next_date)


def evidence(rows, **overrides):
    value = dict(schema_version=1, currency="INR", as_of="2026-12-31",
                 lookahead_days=30, unique_scope_confirmed=True, subscriptions=rows)
    value.update(overrides)
    return json.dumps(value).encode()


class SubscriptionRenewalReviewTests(unittest.TestCase):
    def test_exact_weighted_month_equivalent_and_window(self):
        result = review(evidence([row(100, 3), row(1, 12, "2027-02-01"), row(200, 1, "2027-01-30")]))
        self.assertEqual(result["monthly_equivalent_minor_units"], {"numerator": 2801, "denominator": 12})
        self.assertEqual(result["next_charge_total_minor_units"], 300)
        self.assertEqual(result["known_next_charges_in_window"], 2)

    def test_unknown_does_not_become_zero(self):
        result = review(evidence([row(None), row(100, 1), row(enabled=None), row(enabled=False)]))
        self.assertIsNone(result["monthly_equivalent_minor_units"])
        self.assertIsNone(result["next_charge_total_minor_units"])
        self.assertEqual(result["known_next_charge_subtotal_minor_units"], 100)
        self.assertEqual(result["renewal_disabled_count"], 1)

    def test_stale_date_and_known_outside_window(self):
        result = review(evidence([row(100, 1, "2026-12-30"), row(None, 1, "2027-03-01")]))
        self.assertEqual(result["stale_next_charge_date_count"], 1)
        self.assertEqual(result["next_charge_unknown_rows"], 1)
        self.assertIsNone(result["next_charge_total_minor_units"])

    def test_disabled_and_zero_amount_are_distinct(self):
        result = review(evidence([row(None, None, None, False), row(0, 1, "2026-12-31")]))
        self.assertEqual(result["monthly_equivalent_minor_units"], {"numerator": 0, "denominator": 1})
        self.assertEqual(result["next_charge_total_minor_units"], 0)
        self.assertEqual(result["known_next_charges_in_window"], 1)

    def test_strict_input_and_privacy_boundary(self):
        for raw in (evidence([row(True)]), evidence([row(100, 2)]),
                    evidence([row(100, 1, "2027-02-30")]), evidence([row()], currency="inr"),
                    evidence([row()], unique_scope_confirmed=False),
                    evidence([dict(row(), name="PRIVATE_ACCOUNT")]), evidence([row()], as_of="9999-12-31"),
                    evidence([row()]).replace(b'"schema_version": 1', b'"schema_version": 1, "schema_version": 1'),
                    evidence([row()]).replace(b'1200', b'1e3'), b' ' * (MAX_BYTES+1)):
            with self.subTest(raw=raw[:80]), self.assertRaises(InvalidEvidence):
                review(raw)

    def test_real_cli_no_secret_echo(self):
        ok = subprocess.run([sys.executable, "-m", "tools.subscription_renewal_review"],
                            input=evidence([row()]), capture_output=True)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)["next_charge_total_minor_units"], 1200)
        bad = subprocess.run([sys.executable, "-m", "tools.subscription_renewal_review"],
                             input=evidence([dict(row(), secret="DO_NOT_ECHO")]), capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, b"")
        self.assertNotIn(b"DO_NOT_ECHO", bad.stderr)


if __name__ == "__main__":
    unittest.main()
