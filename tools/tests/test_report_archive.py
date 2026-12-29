import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.report_archive import (
    ArchiveError, HEADER, MAX_REPORT, PARAMS,
    _atomic_new_file, _read_local, archive_file, decrypt_report, encrypt_report, main
)

try:
    import cryptography
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False

REPORT = b'{ "kind":"synthetic-report", "value": 25, "currency":"INR" }\n'
PASSWORD = "synthetic-only-long-passphrase"


@unittest.skipUnless(HAS_CRYPTO and os.name == "posix", "optional cryptography and POSIX required")
class ReportArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.envelope = encrypt_report(REPORT, PASSWORD)

    def test_actual_exact_roundtrip_and_fresh_randomness(self):
        self.assertEqual(decrypt_report(self.envelope, PASSWORD), REPORT)
        another = encrypt_report(REPORT, PASSWORD)
        self.assertNotEqual(self.envelope, another)
        first_header = HEADER.unpack(self.envelope[:HEADER.size])
        second_header = HEADER.unpack(another[:HEADER.size])
        self.assertEqual(tuple(first_header[1:8]), PARAMS)
        self.assertNotEqual(first_header[-2], second_header[-2])
        self.assertNotEqual(first_header[-1], second_header[-1])
        self.assertNotIn(REPORT, self.envelope)
        self.assertNotIn(PASSWORD.encode(), self.envelope)

    def test_wrong_passphrase_and_tampering(self):
        with self.assertRaisesRegex(ArchiveError, "authentication failed"):
            decrypt_report(self.envelope, "a-different-synthetic-password")
        for index in (HEADER.size - 1, HEADER.size - 13, HEADER.size, len(self.envelope) - 1):
            modified = bytearray(self.envelope)
            modified[index] ^= 1
            with self.assertRaisesRegex(ArchiveError, "authentication failed"):
                decrypt_report(bytes(modified), PASSWORD)

    def test_malformed_and_untrusted_kdf_never_runs(self):
        bad = [b"", self.envelope[:-1], self.envelope + b"x", b"x" * (MAX_REPORT+100)]
        for i in range(15):
            changed = bytearray(self.envelope)
            changed[i] ^= 1
            bad.append(bytes(changed))
        with patch("tools.report_archive._key", side_effect=AssertionError("KDF must not run")):
            for raw in bad:
                with self.assertRaises(ArchiveError):
                    decrypt_report(raw, PASSWORD)

    def test_report_and_passphrase_validation(self):
        for bad in (b"[]", b"secret raw", b'{"a":1,"a":2}', b'{"a":NaN}',
                    b"x" * (MAX_REPORT+1), b"\xff"):
            with self.assertRaises(ArchiveError):
                encrypt_report(bad, PASSWORD)
        for bad in ("short", "x" * 257, "abcdefghijklmnop\n"):
            with self.assertRaises(ArchiveError):
                encrypt_report(REPORT, bad)

    def test_file_roundtrip_and_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, output, recovered = [root / x for x in ("report.json", "report.bin", "recovered.json")]
            source.write_bytes(REPORT)
            source.chmod(0o600)
            archive_file("encrypt", source, output, PASSWORD)
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
            archive_file("decrypt", output, recovered, PASSWORD)
            self.assertEqual(recovered.read_bytes(), REPORT)
            self.assertEqual(recovered.stat().st_mode & 0o777, 0o600)
            self.assertEqual(source.read_bytes(), REPORT)
            with self.assertRaises(ArchiveError):
                _atomic_new_file(recovered, b"should never replace")
            self.assertEqual(recovered.read_bytes(), REPORT)
            self.assertEqual({x.name for x in root.iterdir()}, {"report.json", "report.bin", "recovered.json"})

    def test_file_links_permissions_and_destination_race(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, link = root / "source", root / "link"
            source.write_bytes(REPORT)
            source.chmod(0o600)
            link.symlink_to(source)
            with self.assertRaises(ArchiveError):
                _read_local(link, 2, MAX_REPORT)
            with self.assertRaises(ArchiveError):
                _atomic_new_file(link, b"not overwritten")
            link.unlink()
            os.link(source, link)
            with self.assertRaises(ArchiveError):
                _read_local(source, 2, MAX_REPORT)
            link.unlink()
            source.chmod(0o644)
            with self.assertRaises(ArchiveError):
                _read_local(source, 2, MAX_REPORT)
            source.chmod(0o600)
            sub = root / "sub"
            sub.mkdir(mode=0o700)
            link.symlink_to(sub, target_is_directory=True)
            with self.assertRaises(ArchiveError):
                _atomic_new_file(link / "archive", b"no")
            with self.assertRaises(ArchiveError):
                _atomic_new_file(sub / ".." / "archive", b"no")
            sub.chmod(0o755)
            with self.assertRaises(ArchiveError):
                _atomic_new_file(sub / "archive", b"no")
            # Simulate concurrent destination creation; no replacement and temp cleanup.
            dest = root / "race"
            real_link = os.link
            def collide(src, dst, **kwargs):
                dest.write_bytes(b"other writer")
                return real_link(src, dst, **kwargs)
            with patch("tools.report_archive.os.link", side_effect=collide):
                with self.assertRaises(ArchiveError):
                    _atomic_new_file(dest, b"candidate")
            self.assertEqual(dest.read_bytes(), b"other writer")
            self.assertFalse(any(p.name.startswith(".openlab-report-") for p in root.iterdir()))

    def test_wrong_password_creates_no_output_and_cli_rejects_piped_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "cipher"
            source.write_bytes(self.envelope)
            source.chmod(0o600)
            output = root / "report"
            with self.assertRaises(ArchiveError):
                archive_file("decrypt", source, output, "synthetic-wrong-long-passphrase")
            self.assertFalse(output.exists())
            script = Path(__file__).resolve().parents[1] / "report_archive.py"
            cmd = [sys.executable, str(script), "decrypt", "--input", str(source), "--output", str(output),
                   "--confirm-sanitized-report-only"]
            p = subprocess.run(cmd, input=PASSWORD, capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(p.stdout, "")
            self.assertNotIn(PASSWORD, p.stderr)
            self.assertNotIn(str(source), p.stderr)
            self.assertFalse(output.exists())
            p = subprocess.run(cmd + ["--password", PASSWORD], capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn(PASSWORD, p.stderr)

    def test_actual_tty_prompt_no_echo(self):
        # Isolated PTY: real getpass terminal path, no password argv/env/stdin pipe.
        import errno
        import pty
        import select
        import time
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, output = root / "report.json", root / "encrypted"
            source.write_bytes(REPORT)
            source.chmod(0o600)
            script = Path(__file__).resolve().parents[1] / "report_archive.py"
            cmd = [sys.executable, str(script), "encrypt", "--input", str(source), "--output", str(output),
                   "--confirm-sanitized-report-only"]
            pid, fd = pty.fork()
            if pid == 0:
                os.execv(sys.executable, cmd)
            observed = b""
            status = None
            try:
                for prompt in (b"Archive passphrase:", b"Repeat archive passphrase:"):
                    deadline = time.monotonic() + 15
                    while prompt not in observed and time.monotonic() < deadline:
                        if select.select([fd], [], [], 0.2)[0]:
                            observed += os.read(fd, 4096)
                    self.assertIn(prompt, observed)
                    # getpass writes prompt after disabling echo.
                    os.write(fd, PASSWORD.encode() + b"\n")
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    try:
                        if select.select([fd], [], [], 0.2)[0]:
                            chunk = os.read(fd, 4096)
                            if not chunk:
                                break
                            observed += chunk
                    except OSError as exc:
                        if exc.errno == errno.EIO:
                            break
                        raise
                _, status = os.waitpid(pid, 0)
                self.assertEqual(os.waitstatus_to_exitcode(status), 0)
                self.assertNotIn(PASSWORD.encode(), observed)
                self.assertNotIn(REPORT, observed)
                self.assertEqual(decrypt_report(output.read_bytes(), PASSWORD), REPORT)
            finally:
                os.close(fd)
                if status is None:
                    try:
                        os.kill(pid, 9)
                    except ProcessLookupError:
                        pass
                    os.waitpid(pid, 0)


if __name__ == "__main__":
    unittest.main()
