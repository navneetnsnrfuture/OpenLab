"""Optional local encrypted sanitized JSON reports; not a credential vault."""
from __future__ import annotations
import argparse
from decimal import Decimal
import getpass
import hmac
import json
import os
from pathlib import Path
import secrets
import stat
import struct
import sys
import warnings

MAX_REPORT = 1024 * 1024
# 8-byte magic, version, KDF ID, AES mode ID, reserved, N exponent, r, p,
# explicit big-endian plaintext size, 16-byte salt, 12-byte nonce.
HEADER = struct.Struct(">8s7BI16s12s")
MAGIC = b"OPLBRPT!"
PARAMS = (1, 1, 1, 0, 17, 8, 1)
MAX_ENVELOPE = HEADER.size + MAX_REPORT + 16


class ArchiveError(Exception):
    """Fixed sanitized errors only."""


def _identity(s):
    return s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _read_local(raw: str | Path, minimum: int, maximum: int) -> bytes:
    """Open each path component without following links, then read one guarded file."""
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise ArchiveError("POSIX no-follow file support required.")
    path = Path(raw)
    if ".." in path.parts:
        raise ArchiveError("Parent directory traversal is not accepted.")
    if not path.is_absolute():
        path = Path.cwd() / path
    if path.anchor != "/" or not path.name:
        raise ArchiveError("Explicit regular local file required.")
    dfd = fd = None
    try:
        dflags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY | os.O_CLOEXEC
        dfd = os.open("/", dflags)
        for part in path.parts[1:-1]:
            next_fd = os.open(part, dflags, dir_fd=dfd)
            os.close(dfd)
            dfd = next_fd
        before = os.stat(path.name, dir_fd=dfd, follow_symlinks=False)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid()
                or before.st_nlink != 1 or before.st_mode & 0o077
                or not minimum <= before.st_size <= maximum):
            raise ArchiveError("File must be owned, nonlinked, owner-only and within size bounds.")
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=dfd)
        if _identity(os.fstat(fd)) != _identity(before):
            raise ArchiveError("File changed before reading.")
        data = bytearray()
        while len(data) <= maximum:
            chunk = os.read(fd, min(4096, maximum + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
        if (len(data) != before.st_size or len(data) > maximum
                or _identity(os.fstat(fd)) != _identity(before)
                or _identity(os.stat(path.name, dir_fd=dfd, follow_symlinks=False)) != _identity(before)):
            raise ArchiveError("File changed while reading.")
        return bytes(data)
    except (OSError, ValueError, TypeError):
        raise ArchiveError("Unable to read explicit local file safely.") from None
    finally:
        if fd is not None:
            os.close(fd)
        if dfd is not None:
            os.close(dfd)




def _unique_fields(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ArchiveError("Report JSON contains duplicate fields.")
        value[key] = item
    return value


def _nonfinite(_):
    raise ArchiveError("Report JSON contains nonfinite values.")


def _validate_report(data: bytes) -> None:
    if type(data) is not bytes or not 2 <= len(data) <= MAX_REPORT:
        raise ArchiveError("Report exceeds supported size bounds.")
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_fields, parse_constant=_nonfinite, parse_float=Decimal)
    except (UnicodeError, ValueError, RecursionError):
        raise ArchiveError("Only sanitized JSON object reports are supported.") from None
    if type(value) is not dict:
        raise ArchiveError("Only sanitized JSON object reports are supported.")
    # Explicit operator scope: not a credential scanner. Never claim content sanitized automatically.


def _passphrase(passphrase: str) -> bytes:
    if not isinstance(passphrase, str) or not 16 <= len(passphrase) <= 256:
        raise ArchiveError("Use a strong unique passphrase of 16 to 256 characters.")
    try:
        raw = passphrase.encode("utf-8")
    except UnicodeError:
        raise ArchiveError("Invalid passphrase encoding.") from None
    if len(raw) > 1024 or any(c in raw for c in (b"\0", b"\n", b"\r")):
        raise ArchiveError("Invalid passphrase encoding.")
    return raw


def _key(passphrase: str, salt: bytes) -> bytes:
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    return Scrypt(salt=salt, length=32, n=1 << 17, r=8, p=1).derive(_passphrase(passphrase))


def encrypt_report(report: bytes, passphrase: str) -> bytes:
    """Internal byte primitive, no file/credential discovery. Caller confirms scope."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    _validate_report(report)
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    header = HEADER.pack(MAGIC, *PARAMS, len(report), salt, nonce)
    return header + AESGCM(_key(passphrase, salt)).encrypt(nonce, report, header)


def decrypt_report(envelope: bytes, passphrase: str) -> bytes:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if type(envelope) is not bytes or not HEADER.size + 18 <= len(envelope) <= MAX_ENVELOPE:
        raise ArchiveError("Malformed or oversized archive.")
    header = envelope[:HEADER.size]
    magic, *rest = HEADER.unpack(header)
    version, kdf, mode, reserved, n_exp, r, p, length, salt, nonce = rest
    # Untrusted headers never choose resource costs, algorithms or modes.
    if magic != MAGIC or (version, kdf, mode, reserved, n_exp, r, p) != PARAMS:
        raise ArchiveError("Unsupported archive format or parameters.")
    if not 2 <= length <= MAX_REPORT or len(envelope) != HEADER.size + length + 16:
        raise ArchiveError("Malformed archive length.")
    try:
        plain = AESGCM(_key(passphrase, salt)).decrypt(nonce, envelope[HEADER.size:], header)
    except InvalidTag:
        raise ArchiveError("Archive authentication failed; passphrase or archive may be incorrect.") from None
    _validate_report(plain)
    return plain


def _atomic_new_file(raw: str | Path, data: bytes) -> None:
    """Publish a complete owner-only file without replacing any existing destination."""
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise ArchiveError("POSIX no-follow file support required.")
    path = Path(raw)
    if ".." in path.parts:
        raise ArchiveError("Parent directory traversal is not accepted.")
    if not path.is_absolute():
        path = Path.cwd() / path
    if path.anchor != "/" or not path.name:
        raise ArchiveError("Explicit output file required.")
    dfd = fd = None
    temporary = None
    try:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        dfd = os.open("/", flags)
        for part in path.parts[1:-1]:
            next_fd = os.open(part, flags, dir_fd=dfd)
            os.close(dfd)
            dfd = next_fd
        info = os.fstat(dfd)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ArchiveError("Output directory must be owned and owner-only (0700).")
        try:
            os.stat(path.name, dir_fd=dfd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise ArchiveError("Output already exists. No files were replaced.")
        candidate = ".openlab-report-" + secrets.token_hex(16) + ".tmp"
        fd = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
                     0o600, dir_fd=dfd)
        temporary = candidate
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb", closefd=True) as stream:
            fd = None
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Atomic no-replace publish through same-directory hardlink.
        os.link(temporary, path.name, src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
        os.unlink(temporary, dir_fd=dfd)
        temporary = None
        os.fsync(dfd)
    except FileExistsError:
        raise ArchiveError("Output already exists. No files were replaced.") from None
    except (OSError, ValueError, TypeError):
        raise ArchiveError("Unable to publish output safely; check destination before retrying.") from None
    finally:
        if fd is not None:
            os.close(fd)
        if temporary is not None and dfd is not None:
            try:
                os.unlink(temporary, dir_fd=dfd)
            except OSError:
                pass
        if dfd is not None:
            os.close(dfd)


def archive_file(mode: str, source: str | Path, target: str | Path, passphrase: str) -> None:
    if mode == "encrypt":
        data = encrypt_report(_read_local(source, 2, MAX_REPORT), passphrase)
    elif mode == "decrypt":
        data = decrypt_report(_read_local(source, HEADER.size + 18, MAX_ENVELOPE), passphrase)
    else:
        raise ArchiveError("Unsupported archive operation.")
    _atomic_new_file(target, data)


def _prompt(confirm: bool) -> str:
    # Never accept stdin pipe, environment or argument-based passwords.
    if os.name != "posix" or not sys.stdin.isatty() or not sys.stderr.isatty():
        raise ArchiveError("A local interactive terminal is required for passphrase entry.")
    try:
        fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY | os.O_CLOEXEC)
        try:
            if not os.isatty(fd):
                raise ArchiveError("A local interactive terminal is required.")
        finally:
            os.close(fd)
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass("Archive passphrase: ")
            encoded = _passphrase(value)
            if confirm:
                other = _passphrase(getpass.getpass("Repeat archive passphrase: "))
                if not hmac.compare_digest(encoded, other):
                    raise ArchiveError("Passphrases do not match.")
        return value
    except (OSError, EOFError, getpass.GetPassWarning):
        raise ArchiveError("Secure terminal passphrase entry unavailable.") from None


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ArchiveError("Invalid archive arguments. Use --help.")


def main(argv=None):
    try:
        parser = _Parser(description="Optional encrypted sanitized local reports only; not a credential vault.")
        parser.add_argument("mode", choices=["encrypt", "decrypt"])
        parser.add_argument("--input", required=True)
        parser.add_argument("--output", required=True)
        parser.add_argument("--confirm-sanitized-report-only", action="store_true", required=True)
        args = parser.parse_args(argv)
        passphrase = _prompt(args.mode == "encrypt")
        archive_file(args.mode, args.input, args.output, passphrase)
        print("Archive operation completed. Owner-only output; no input removed.")
        return 0
    except ArchiveError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (ImportError, OSError, ValueError, TypeError, MemoryError, KeyboardInterrupt):
        print("Archive operation failed or cancelled; check destination before retrying.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
