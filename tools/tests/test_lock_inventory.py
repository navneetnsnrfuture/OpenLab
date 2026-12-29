import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.lock_inventory import InventoryError, inventory, inspect_lock

CARGO = """version = 4
[[package]]
name = "sample-dep"
version = "1.2.3"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "{}"
""".format("a" * 64)
UV = """version = 1
revision = 3
requires-python = ">=3.12"
[[package]]
name = "example-dep"
version = "1.2.3rc1"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.example.invalid/private-token", hash = "sha256:fake", size = 1 }
"""


class LockInventoryTests(unittest.TestCase):
    def test_repository_actual_cargo_lock(self):
        path = Path(__file__).resolve().parents[2] / "local-agent" / "Cargo.lock"
        if not path.exists():
            self.skipTest("repository fixture unavailable outside checkout")
        report = inspect_lock(path, "cargo-v4")
        self.assertEqual(report["lock_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertIn(("serde", "1.0.230"), {(c["name"], c["version"]) for c in report["public_components"]})
        self.assertNotIn("openlab-local-agent", json.dumps(report))
        self.assertEqual(report["installed_status"], "not_verified")
        self.assertEqual(report["artifact_integrity"], "not_verified")
        self.assertEqual(report["omitted_unrecognized_source_entries"], 1)

    def test_cargo_source_filter_and_multiple_versions(self):
        extra = """
[[package]]
name = "private-local-package"
version = "1.0.0"
[[package]]
name = "private-git-package"
version = "1.0.0"
source = "git+https://user:private-secret@example.invalid/repo"
[[package]]
name = "private-registry-package"
version = "1.0.0"
source = "registry+https://example.invalid/private-token"
"""
        second = CARGO[CARGO.index("[[package]]"):].replace("1.2.3", "1.2.4")
        result = inventory((CARGO + extra + second).encode(), "cargo-v4")
        self.assertEqual(len(result["public_components"]), 2)
        self.assertEqual(result["omitted_unrecognized_source_entries"], 3)
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn("https://", json.dumps(result))

    def test_uv_universal_fixture_and_redaction(self):
        extra = """
[[package]]
name = "private-workspace"
version = "0.1.0"
source = { editable = "." }
[[package]]
name = "private-index"
version = "0.1.0"
source = { registry = "https://example.invalid/private-token" }
[[package]]
name = "private-url"
version = "0.1.0"
source = { url = "https://example.invalid/private-file" }
"""
        report = inventory((UV + extra).encode(), "uv-v1-r3")
        self.assertEqual(report["public_components"], [{"ecosystem": "pypi", "name": "example-dep",
            "version": "1.2.3rc1", "scope": "lock_declared_scope_unknown"}])
        self.assertEqual(report["omitted_unrecognized_source_entries"], 3)
        self.assertNotIn("private", json.dumps(report))
        self.assertNotIn("https://", json.dumps(report))

    def test_bad_formats_constraints_duplicates(self):
        cases = [
            (CARGO.replace("version = 4", "version = 3"), "cargo-v4"),
            (CARGO.replace('name = "sample-dep"', 'name = "sample-dep"\nname = "duplicate"'), "cargo-v4"),
            (CARGO + CARGO[CARGO.index("[[package]]"):], "cargo-v4"),
            (CARGO.replace("1.2.3", "^1.2"), "cargo-v4"),
            (CARGO.replace("a"*64, "bad"), "cargo-v4"),
            (UV.replace("revision = 3", "revision = 2"), "uv-v1-r3"),
            (UV.replace("1.2.3rc1", "1.2.3+private"), "uv-v1-r3"),
            (UV + UV[UV.index("[[package]]"):], "uv-v1-r3"),
            (UV, "cargo-v4"),
        ]
        for raw, kind in cases:
            with self.subTest(kind=kind):
                with self.assertRaises(InventoryError):
                    inventory(raw.encode(), kind)

    def test_bounds_malformed_and_empty(self):
        for raw in (b"x"* (1024*1024+1), b"\xff", b"version=4\npackage=[]",
                    b"version=4\npackage='fake'", b"version=4\n[[package]]\nname='x'"):
            with self.assertRaises(InventoryError):
                inventory(raw, "cargo-v4")
        many = "version = 4\n" + ("[[package]]\nname='x'\nversion='1.2.3'\n" * 2001)
        with self.assertRaises(InventoryError):
            inventory(many.encode(), "cargo-v4")

    @unittest.skipUnless(os.name == "posix", "POSIX file guard")
    def test_file_guards_and_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / "Cargo.lock"
            file.write_text(CARGO)
            self.assertEqual(inspect_lock(file, "cargo-v4")["lock_package_entries"], 1)
            link = root / "link"
            link.symlink_to(file)
            with self.assertRaises(InventoryError):
                inspect_lock(link, "cargo-v4")
            link.unlink()
            os.link(file, link)
            with self.assertRaises(InventoryError):
                inspect_lock(file, "cargo-v4")
            link.unlink()
            os.mkfifo(link)
            with self.assertRaises(InventoryError):
                inspect_lock(link, "cargo-v4")
            link.unlink()
            file.chmod(0o666)
            with self.assertRaises(InventoryError):
                inspect_lock(file, "cargo-v4")
            file.chmod(0o600)
            sub = root / "sub"
            sub.mkdir()
            path = sub / "Cargo.lock"
            file.rename(path)
            link.symlink_to(sub, target_is_directory=True)
            with self.assertRaises(InventoryError):
                inspect_lock(link / "Cargo.lock", "cargo-v4")
            with self.assertRaises(InventoryError):
                inspect_lock(sub / ".." / "sub" / "Cargo.lock", "cargo-v4")
            script = Path(__file__).resolve().parents[1] / "lock_inventory.py"
            args = [sys.executable, str(script), "--file", str(path), "--format", "cargo-v4"]
            p = subprocess.run(args, capture_output=True, text=True, timeout=5)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(json.loads(p.stdout)["public_components"][0]["name"], "sample-dep")
            path.write_bytes(b"secret-malformed-value")
            p = subprocess.run(args, capture_output=True, text=True, timeout=5)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(p.stdout, "")
            self.assertNotIn("secret", p.stderr)
            self.assertNotIn(str(path), p.stderr)


if __name__ == "__main__":
    unittest.main()
