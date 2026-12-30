"""Synthetic exact-input and CLI contract tests."""
import json
import subprocess
import sys
import unittest

from tools.resource_sample_review import InvalidSample, MAX_BYTES, review


def row(n=4, request=100, peak=40, limit=200):
    return {"sample_count": n, "window_seconds": 3600,
            "cpu_millicores": {"request": request, "observed_peak": peak, "limit": limit},
            "memory_bytes": {"request": request, "observed_peak": peak, "limit": limit}}


def encode(rows):
    return json.dumps({"schema_version": 1, "observations": rows}).encode()


class ReviewTest(unittest.TestCase):
    def test_exact_thresholds(self):
        r = review(encode([row(peak=49), row(peak=50), row(peak=100), row(peak=101),
                           row(peak=201), row(request=0, peak=0)]))
        req = r["dimension_counts"]["cpu"]["request"]
        lim = r["dimension_counts"]["cpu"]["limit"]
        self.assertEqual(req["below_half_request"], 1)
        self.assertEqual(req["half_to_request"], 2)
        self.assertEqual(req["above_request"], 2)
        self.assertEqual(req["zero_request"], 1)
        self.assertEqual(lim["above_limit"], 1)
        self.assertEqual(sum(req.values()), 6)
        self.assertEqual(sum(lim.values()), 6)

    def test_missing_not_zero(self):
        r = review(encode([row(n=0, peak=None, request=None, limit=None),
                           row(n=1, peak=None), row(peak=0, request=100)]))
        self.assertEqual(r["zero_sample_observation_count"], 1)
        self.assertEqual(r["single_sample_observation_count"], 1)
        counts = r["dimension_counts"]["memory"]["request"]
        self.assertEqual(counts["missing_request"], 1)
        self.assertEqual(counts["missing_peak"], 1)
        self.assertEqual(counts["below_half_request"], 1)

    def test_dimensions_independent(self):
        x = row()
        x["memory_bytes"]["observed_peak"] = 300
        r = review(encode([x]))
        self.assertEqual(r["dimension_counts"]["cpu"]["request"]["below_half_request"], 1)
        self.assertEqual(r["dimension_counts"]["memory"]["limit"]["above_limit"], 1)

    def test_invalid_numeric_lexemes(self):
        valid = encode([row()])
        for xx in (b"1.0", b"1e2", b"-0", b"-1", b"NaN", b"Infinity", b"true", b'"100"'):
            with self.subTest(xx=xx), self.assertRaises(InvalidSample):
                review(valid.replace(b'"request": 100', b'"request": '+xx, 1))

    def test_invalid_shape_and_limits(self):
        cases=[row(n=0,peak=20), row(request=300,limit=200),row(n=-1),
               row(n=1_000_001), row(request=10**16)]
        extra=row(); extra["name"]="PRIVATE-MARKER"; cases.append(extra)
        empty=row(); empty["window_seconds"]=0; cases.append(empty)
        for x in cases:
            with self.subTest(x=x),self.assertRaises(InvalidSample): review(encode([x]))
        for raw in [encode([]),encode([row()]*513),b"{"+b"x"*MAX_BYTES,
                    b'{"schema_version":true,"observations":[]}',
                    encode([row()]).replace(b'"limit": 200',b'"limit": 200,"limit": 300',1),
                    b"["*1500+b"]"*1500]:
            with self.assertRaises(InvalidSample): review(raw)

    def test_cli_success_and_failure_without_input_echo(self):
        p=subprocess.run([sys.executable,"tools/resource_sample_review.py"],input=encode([row()]),
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
        self.assertEqual(json.loads(p.stdout)["observation_count"],1)
        self.assertEqual(p.stderr,b"")
        bad=row(); bad["name"]="PRIVATE-MARKER"
        p=subprocess.run([sys.executable,"tools/resource_sample_review.py"],input=encode([bad]),
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stdout,b"")
        self.assertNotIn(b"PRIVATE-MARKER",p.stderr)


if __name__ == "__main__":
    unittest.main()
