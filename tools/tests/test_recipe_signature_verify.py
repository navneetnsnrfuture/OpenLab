"""All signatures/keys generated in temporary synthetic fixtures only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.recipe_signature_verify import VerificationError, validate_manifest, verify_manifest

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


@unittest.skipUnless(HAS_CRYPTO and os.name == "posix", "optional cryptography on POSIX required")
class RecipeSignatureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key()
        self.fingerprint = hashlib.sha256(self.public.public_bytes(
            Encoding.DER, PublicFormat.SubjectPublicKeyInfo)).hexdigest()
        self.manifest = self.path / "manifest.json"
        self.signature = self.path / "signature.bin"
        self.public_file = self.path / "public.pem"
        self.public_file.write_bytes(self.public.public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
        self.payload = {"schema_version": 1, "recipe_id": "sample-planning",
                        "recipe_version": "1.0.0", "license": "Apache-2.0",
                        "operations": ["cost-estimate", "billing-import-review"]}
        self.write_signed(canonical(self.payload))

    def write_signed(self, raw):
        self.manifest.write_bytes(raw)
        self.signature.write_bytes(self.key.sign(raw))

    def check(self, fingerprint=None):
        return verify_manifest(self.manifest, self.signature, self.public_file,
                               self.fingerprint if fingerprint is None else fingerprint)

    def test_valid_exact_signature_and_hash(self):
        result = self.check()
        self.assertEqual(result["manifest_sha256"], hashlib.sha256(self.manifest.read_bytes()).hexdigest())
        self.assertEqual(result["public_key_spki_sha256"], self.fingerprint)
        self.assertEqual(result["signature_status"], "valid_for_operator_selected_public_key")
        self.assertEqual(result["publisher_security"], "not_verified")
        self.assertEqual(result["execution_status"], "not_executed")
        self.assertNotIn("sample-planning", json.dumps(result))

    def test_tamper_bytes_and_signature(self):
        old = self.manifest.read_bytes()
        self.manifest.write_bytes(old.replace(b"1.0.0", b"1.0.1"))
        with self.assertRaises(VerificationError):
            self.check()
        self.manifest.write_bytes(old)
        sig = self.signature.read_bytes()
        self.signature.write_bytes(bytes([sig[0] ^ 1]) + sig[1:])
        with self.assertRaises(VerificationError):
            self.check()

    def test_wrong_public_key_and_fingerprint(self):
        other = Ed25519PrivateKey.generate().public_key()
        self.public_file.write_bytes(other.public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
        with self.assertRaises(VerificationError):
            self.check()
        other_hash = hashlib.sha256(other.public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)).hexdigest()
        with self.assertRaises(VerificationError):
            self.check(other_hash)

    def test_closed_schema_even_if_validly_signed(self):
        for patch in ({"schema_version": True}, {"schema_version": 2},
                      {"commands": ["sample"]}, {"operations": ["execute"]},
                      {"operations": [{"id": "cost-estimate"}]},
                      {"operations": ["cost-estimate", "cost-estimate"]},
                      {"recipe_id": "../sample"}, {"recipe_version": "01.0.0"},
                      {"license": []}):
            with self.subTest(patch=patch):
                self.write_signed(canonical({**self.payload, **patch}))
                with self.assertRaises(VerificationError):
                    self.check()

    def test_canonical_and_duplicates(self):
        raw = canonical(self.payload)
        for invalid in (raw + b"\n", json.dumps(self.payload).encode("ascii"),
                        raw.replace(b'"schema_version":1', b'"schema_version":1,"schema_version":1'),
                        b"null", b"\xef\xbb\xbf" + raw, b"[" * 2000 + b"]" * 2000):
            self.write_signed(invalid)
            with self.assertRaises(VerificationError):
                self.check()

    def test_bounds_and_private_key_not_accepted(self):
        self.write_signed(b"a" * 16385)
        with self.assertRaises(VerificationError):
            self.check()
        self.write_signed(canonical(self.payload))
        self.signature.write_bytes(b"x" * 65)
        with self.assertRaises(VerificationError):
            self.check()
        self.write_signed(canonical(self.payload))
        self.public_file.write_bytes(self.key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
        with self.assertRaises(VerificationError):
            self.check()

    def test_symlink_hardlink_directory_fifo_and_permissions(self):
        link = self.path / "link"
        link.symlink_to(self.manifest)
        for candidate in (link, self.path, self.path / "nonexistent"):
            with self.assertRaises(VerificationError):
                verify_manifest(candidate, self.signature, self.public_file, self.fingerprint)
        link.unlink()
        os.link(self.manifest, link)
        with self.assertRaises(VerificationError):
            self.check()
        link.unlink()
        os.mkfifo(link)
        with self.assertRaises(VerificationError):
            verify_manifest(link, self.signature, self.public_file, self.fingerprint)
        link.unlink()
        self.manifest.chmod(0o666)
        with self.assertRaises(VerificationError):
            self.check()

    def test_linked_ancestor_and_cli_redaction(self):
        real = self.path / "real"
        real.mkdir()
        moved = real / self.manifest.name
        self.manifest.rename(moved)
        link = self.path / "linkdir"
        link.symlink_to(real, target_is_directory=True)
        with self.assertRaises(VerificationError):
            verify_manifest(link / moved.name, self.signature, self.public_file, self.fingerprint)
        script = Path(__file__).resolve().parents[1] / "recipe_signature_verify.py"
        cmd = [sys.executable, str(script), "--manifest", str(moved),
               "--signature", str(self.signature), "--public-key", str(self.public_file),
               "--trusted-key-sha256", self.fingerprint]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["signature_status"], "valid_for_operator_selected_public_key")
        moved.write_bytes(b"sensitive-fixture-content")
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertNotIn("sensitive-fixture-content", proc.stderr)
        self.assertNotIn(str(moved), proc.stderr)


if __name__ == "__main__":
    unittest.main()
