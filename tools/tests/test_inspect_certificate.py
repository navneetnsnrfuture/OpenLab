import json,os,tempfile,subprocess,sys,unittest
from pathlib import Path
from datetime import datetime,timezone,timedelta
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization
from cryptography.x509.oid import NameOID
from ipaddress import ip_address
from tools.inspect_certificate import inspect,CertificateError
TIME=datetime(2026,1,1,tzinfo=timezone.utc)
def fixture():
    key=ed25519.Ed25519PrivateKey.generate()
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"private-fixture-cn.example")])
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1)
          .not_valid_before(TIME-timedelta(days=1)).not_valid_after(TIME+timedelta(days=2))
          .add_extension(x509.SubjectAlternativeName([x509.DNSName("api.fixture.example"),x509.DNSName("*.private.example"),x509.IPAddress(ip_address("127.0.0.1"))]),critical=False)
          .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True).sign(key,algorithm=None))
    return cert.public_bytes(serialization.Encoding.PEM),key
class CertificateTests(unittest.TestCase):
    def test_real_public_certificate_fields_and_redaction(self):
        raw,key=fixture();r=inspect(raw,"API.FIXTURE.EXAMPLE",TIME)
        self.assertEqual(r["declared_interval_state"],"within_declared_interval")
        self.assertEqual(r["remaining_seconds_to_not_after"],172800)
        self.assertTrue(r["exact_san_match_for_supplied_identity"])
        self.assertEqual(r["san_dns_count"],2)
        self.assertEqual(r["wildcard_dns_entries"],1)
        self.assertEqual(r["public_key_algorithm"],"Ed25519")
        self.assertFalse(r["ca_flag_declared"])
        self.assertEqual(len(r["sha256_der_fingerprint"]),64)
        self.assertNotIn("private-fixture-cn",json.dumps(r));self.assertNotIn("api.fixture.example",json.dumps(r));self.assertNotIn("private.example",json.dumps(r))
    def test_exact_ip_wildcard_unknown_and_interval(self):
        raw,_=fixture()
        self.assertTrue(inspect(raw,"127.0.0.1",TIME)["exact_san_match_for_supplied_identity"])
        self.assertFalse(inspect(raw,"x.private.example",TIME)["exact_san_match_for_supplied_identity"])
        self.assertIsNone(inspect(raw,None,TIME)["exact_san_match_for_supplied_identity"])
        self.assertEqual(inspect(raw,None,TIME+timedelta(days=3))["declared_interval_state"],"expired")
        self.assertEqual(inspect(raw,None,TIME-timedelta(days=3))["declared_interval_state"],"not_yet_valid")
    def test_refusal_private_key_chain_and_identity(self):
        raw,key=fixture()
        private=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
        for bad in (raw+raw,private,b"garbage",raw.replace(b"BEGIN CERTIFICATE",b"BEGIN PRIVATE KEY"),b"x"*131073):
            with self.assertRaises(CertificateError):inspect(bad)
        for bad in ("https://example.org","*.example.org","example.org:443","foo","bad\u00e9.example.org"):
            with self.assertRaises(CertificateError):inspect(raw,bad,TIME)
    def test_cli_synthetic_path_no_symlink_and_redaction(self):
        raw,_=fixture()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"fixture.pem");p.write_bytes(raw);p.chmod(0o600)
            cmd=[sys.executable,"-m","tools.inspect_certificate","--certificate"]
            result=subprocess.run(cmd+[str(p),"--expected-identity","api.fixture.example"],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0);self.assertTrue(json.loads(result.stdout)["exact_san_match_for_supplied_identity"]);self.assertNotIn(str(p),result.stdout+result.stderr)
            link=Path(d,"link");link.symlink_to(p)
            result=subprocess.run(cmd+[str(link)],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,2);self.assertNotIn(str(link),result.stdout+result.stderr)
            invalid=subprocess.run(cmd+[str(p),"--private-key","private-sentinel"],capture_output=True,text=True,timeout=10)
            self.assertEqual(invalid.returncode,2);self.assertNotIn("private-sentinel",invalid.stdout+invalid.stderr)
