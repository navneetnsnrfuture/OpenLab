import unittest
from tools.public_dependency_audit import pins,review
class PublicDependencyAuditUnit(unittest.TestCase):
    def test_exact_pins_and_duplicate_refusal(self):
        self.assertEqual(pins("# fixture\nSome_Package==1.2.3\n"),{"some-package":"1.2.3"})
        for value in ("foo>=1","foo @ https://example.org","foo==1\nFOO==2"):
            with self.assertRaises(ValueError):pins(value)
    def test_report_identity_and_withdrawal(self):
        r=review("fixture","1.2",{"info":{"name":"Fixture","version":"1.2"},"vulnerabilities":[{"id":"PYSEC-FIXTURE","withdrawn":None},{"id":"PYSEC-OLD","withdrawn":"2026-01-01","details":"ignored"}]})
        self.assertEqual(r["nonwithdrawn_advisory_ids"],["PYSEC-FIXTURE"]);self.assertEqual(r["withdrawn_entries"],1)
        with self.assertRaises(ValueError):review("fixture","1.2",{"info":{"name":"Other","version":"1.2"},"vulnerabilities":[]})
        with self.assertRaises(ValueError):review("fixture","1.2",{"info":{"name":"Fixture","version":"1.2"}})
