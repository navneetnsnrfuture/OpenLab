import json
from pathlib import Path
import subprocess
import sys
import unittest

from tools.backup_evidence_review import InvalidEvidence, MAX_BYTES, review


def fixture(**changes):
    return dict(backup_age_seconds=100, backup_age_target_seconds=100,
                restore_outcome="reported_successful", restore_duration_seconds=20,
                restore_duration_target_seconds=20, drill_age_seconds=200,
                drill_age_target_seconds=200, **{}) | changes


def data(*rows):
    return json.dumps({"schema_version": 1, "observations": rows}).encode()


class ReviewTests(unittest.TestCase):
    def test_boundaries_and_count_conservation(self):
        r = review(data(fixture(), fixture(backup_age_seconds=101, restore_duration_seconds=21, drill_age_seconds=201)))
        for name in ("backup_recency_counts", "successful_drill_duration_counts", "drill_recency_counts"):
            self.assertEqual(r[name]["within_target"], 1)
            self.assertEqual(r[name]["exceeds_target"], 1)
            self.assertEqual(sum(r[name].values()), 2)

    def test_missing_is_not_zero(self):
        r = review(data(fixture(backup_age_seconds=None, restore_duration_seconds=None), fixture(backup_age_seconds=0, restore_duration_seconds=0), fixture(backup_age_target_seconds=None)))
        self.assertEqual(r["backup_recency_counts"]["missing_evidence"], 1)
        self.assertEqual(r["backup_recency_counts"]["missing_target"], 1)
        self.assertEqual(r["backup_recency_counts"]["within_target"], 1)
        self.assertEqual(r["successful_drill_duration_counts"]["missing_evidence"], 1)

    def test_failure_is_not_success(self):
        r = review(data(fixture(restore_outcome="failed", restore_duration_seconds=0), fixture(restore_outcome="not_run", restore_duration_seconds=None, drill_age_seconds=None)))
        self.assertEqual(r["successful_drill_duration_counts"]["not_reported_successful"], 2)
        self.assertEqual(r["successful_drill_duration_counts"]["within_target"], 0)
        self.assertEqual(r["reported_restore_outcome_counts"]["failed"], 1)

    def test_reject_shape_values_and_inconsistency(self):
        for changes in ({"id": "private"}, {"backup_age_seconds": True}, {"drill_age_target_seconds": 0}, {"backup_age_seconds": -1}, {"restore_outcome": []}, {"restore_outcome": "not_run"}, {"restore_outcome": "unknown"}):
            with self.subTest(changes=changes), self.assertRaises(InvalidEvidence):
                review(data(fixture(**changes)))
        for raw in (b"", b"x"*(MAX_BYTES+1), data(), data(*[fixture()]*513), b"{\"schema_version\":1,\"schema_version\":1}"):
            with self.assertRaises(InvalidEvidence):
                review(raw)

    def test_lexical_strict_integers(self):
        raw = data(fixture())
        for value in (b"1e2", b"100.0", b"-0", b"NaN", b"999999999"):
            with self.subTest(value=value), self.assertRaises(InvalidEvidence):
                review(raw.replace(b'"backup_age_seconds": 100', b'"backup_age_seconds": '+value))

    def test_cli_no_raw_echo(self):
        script = Path(__file__).resolve().parents[1] / "tools" / "backup_evidence_review.py"
        success = subprocess.run([sys.executable, str(script)], input=data(fixture(backup_age_seconds=9876543)), capture_output=True, check=True)
        self.assertNotIn(b"9876543", success.stdout)
        self.assertEqual(json.loads(success.stdout)["observation_count"], 1)
        failure = subprocess.run([sys.executable, str(script)], input=data(fixture(secret="sensitive-token-example")), capture_output=True)
        self.assertEqual(failure.returncode, 2)
        self.assertEqual(failure.stdout, b"")
        self.assertNotIn(b"sensitive-token-example", failure.stderr)


if __name__ == "__main__":
    unittest.main()
