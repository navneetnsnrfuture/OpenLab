import json
import subprocess
import sys
import unittest
from tools.credential_age_review import InvalidEvidence, review, MAX_BYTES

def row(state="active", age=10, target=30):
    return {"state": state, "age_days": age, "target_days": target}

def payload(*rows):
    return json.dumps({"schema_version": 1, "observations": list(rows)}).encode()

class CredentialAgeTest(unittest.TestCase):
    def test_thresholds_and_aggregate(self):
        result = review(payload(row(age=0), row(age=30), row(age=31)))
        self.assertEqual(result["active_age_review_counts"]["within_target"], 2)
        self.assertEqual(result["active_age_review_counts"]["exceeds_target"], 1)
        self.assertEqual(result["reported_state_counts"]["active"], 3)

    def test_missing_and_state(self):
        result = review(payload(row(age=None), row(target=None), row(age=None, target=None),
                                row("inactive", None, None), row("unknown", None, None)))
        self.assertEqual(result["reported_state_counts"], {"active": 3, "inactive": 1, "unknown": 1})
        self.assertEqual(result["active_age_review_counts"], {
            "within_target": 0, "exceeds_target": 0, "missing_age": 1,
            "missing_target": 1, "missing_both": 1})

    def test_strict_shape_bounds(self):
        for raw in (b"", b"x"*(MAX_BYTES+1), payload(), payload(*[row()]*513),
                    payload(row(age=True)), payload(row(age=-1)), payload(row(age=36601)),
                    payload(row(target=0)), payload(row(age=1.2)),
                    payload(row("unknown", 3, None)), payload(row("active-or-not")),
                    payload({**row(), "identity": "not-allowed"}), payload(row(state=[])),
                    b'{"schema_version":true,"observations":[]}', b'{"schema_version":1,"schema_version":1,"observations":[]}',
                    b'{"schema_version":1,"observations":[{"state":"active","age_days":NaN,"target_days":10}]}'):
            with self.subTest(raw=raw[:80]):
                with self.assertRaises(InvalidEvidence):
                    review(raw)

    def test_no_raw_values(self):
        output = json.dumps(review(payload(row(age=12345, target=23456))))
        self.assertNotIn("12345", output)
        self.assertNotIn("23456", output)

    def test_cli_success(self):
        run = subprocess.run([sys.executable, "-m", "tools.credential_age_review"],
                             input=payload(row()), capture_output=True)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout)["observation_count"], 1)

    def test_cli_failure_no_echo(self):
        run = subprocess.run([sys.executable, "-m", "tools.credential_age_review"],
                             input=payload({**row(), "secret": "SYNTHETIC-NOT-A-CREDENTIAL"}),
                             capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, b"")
        self.assertNotIn(b"SYNTHETIC", run.stderr)

if __name__ == "__main__":
    unittest.main()
