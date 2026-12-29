import json
import subprocess
import sys
import unittest
from tools.prometheus_cardinality import InvalidSnapshot, MAX_BYTES, review

class CardinalityTest(unittest.TestCase):
    def test_valid_series_and_redaction(self):
        raw = b'# HELP private_total confidential text\n# TYPE private_total counter\nprivate_total{secret="abc",method="GET"} 1\nprivate_total{secret="def",method="GET"} 2 1000\nother{blank=""} NaN\nother{secret="a\\\"b"} +Inf\nthird -Inf\n'
        report = review(raw)
        self.assertEqual(report["sample_series_count"], 5)
        self.assertEqual(report["sample_name_count"], 3)
        self.assertEqual(report["explicit_nonfinite_sample_count"], 3)
        self.assertEqual(report["max_nonempty_labels_per_series"], 2)
        self.assertEqual(report["largest_sample_name_series_counts"], [2,2,1])
        encoded = json.dumps(report)
        for sensitive in ["private_total","confidential","abc","def","method","GET"]:
            self.assertNotIn(sensitive, encoded)

    def test_duplicate_labels_order_and_empty_equivalence(self):
        for raw in (
            b'm{a="x",b="y"} 1\nm{b="y",a="x"} 2\n',
            b'm{name=""} 1\nm 2\n',
            b'm{a="x",a="y"} 1\n',
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(InvalidSnapshot):
                    review(raw)

    def test_syntax_and_resource_limits(self):
        for raw in (
            b'', b'm 1', b'm{a="x"}1\n', b'm [secret]\n',
            b'm{a="x\\q"} 1\n', b'\xff 1\n', b'm 1 3.5\n',
            b'm 1\n# EOF\n', b'm{__name__="secret"} 1\n',
            b'x' * (MAX_BYTES + 1), b'm' + b'a' * 4096 + b' 1\n',
            b'#Comment\n',
        ):
            with self.subTest(raw=raw[:40]):
                with self.assertRaises(InvalidSnapshot):
                    review(raw)

    def test_cli_does_not_echo_input_on_error(self):
        subprocess_result = subprocess.run(
            [sys.executable, "tools/prometheus_cardinality.py"],
            input=b'secret_metric{secret_label="TOKEN"} bad\n',
            check=False, capture_output=True,
        )
        self.assertEqual(subprocess_result.returncode, 2)
        self.assertEqual(subprocess_result.stdout, b"")
        for text in (b"secret_metric", b"secret_label", b"TOKEN"):
            self.assertNotIn(text, subprocess_result.stderr)

    def test_cli_generated_client_snapshot(self):
        # Integration exercises the CLI on a standard-label exposition generated
        # in-process. No network, endpoint, dependency or user data is used.
        data = b'# TYPE demo_gauge gauge\n' + b''.join(
            f'demo_gauge{{slot="{n}"}} {n}.0\n'.encode() for n in range(20)
        )
        output = subprocess.run(
            [sys.executable, "tools/prometheus_cardinality.py"],
            input=data, check=True, capture_output=True,
        )
        result = json.loads(output.stdout)
        self.assertEqual(result["sample_series_count"], 20)
        self.assertEqual(result["largest_sample_name_series_counts"], [20])
        self.assertNotIn("demo_gauge", output.stdout.decode())

if __name__ == "__main__":
    unittest.main()
