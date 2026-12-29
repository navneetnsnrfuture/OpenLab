"""Offline verification of a closed OpenLab planning manifest; no execution or trust discovery."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any

MAX_MANIFEST_BYTES = 16384
OPERATIONS = frozenset({
    "billing-import-review", "billing-intelligence-review", "cost-estimate",
    "rate-comparison", "architecture-review", "resource-usage-review",
    "schema-metadata-review", "migration-readiness-review", "sql-static-review",
    "dependency-inventory-review", "report-export-plan", "budget-review",
})
LICENSES = frozenset({"Apache-2.0", "MIT", "CC0-1.0", "CC-BY-4.0"})


class VerificationError(Exception):
    """Only fixed sanitized error messages."""


def _identity(s):
    return s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _read_local(raw: str | Path, minimum: int, maximum: int) -> bytes:
    """Open each path component without following links, then read one guarded file."""
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise VerificationError("POSIX no-follow file support required.")
    path = Path(raw)
    if ".." in path.parts:
        raise VerificationError("Parent directory traversal is not accepted.")
    if not path.is_absolute():
        path = Path.cwd() / path
    if path.anchor != "/" or not path.name:
        raise VerificationError("Explicit regular local file required.")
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
                or before.st_nlink != 1 or before.st_mode & 0o022
                or not minimum <= before.st_size <= maximum):
            raise VerificationError("File must be owned, nonlinked, non-writable by others and within size bounds.")
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=dfd)
        if _identity(os.fstat(fd)) != _identity(before):
            raise VerificationError("File changed before reading.")
        data = bytearray()
        while len(data) <= maximum:
            chunk = os.read(fd, min(4096, maximum + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
        if (len(data) != before.st_size or len(data) > maximum
                or _identity(os.fstat(fd)) != _identity(before)
                or _identity(os.stat(path.name, dir_fd=dfd, follow_symlinks=False)) != _identity(before)):
            raise VerificationError("File changed while reading.")
        return bytes(data)
    except (OSError, ValueError, TypeError):
        raise VerificationError("Unable to read explicit local file safely.") from None
    finally:
        if fd is not None:
            os.close(fd)
        if dfd is not None:
            os.close(dfd)


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise VerificationError("Duplicate JSON field.")
        result[key] = value
    return result


def _invalid_constant(_value):
    raise VerificationError("Nonfinite JSON value not accepted.")


def validate_manifest(raw: bytes) -> dict[str, Any]:
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_MANIFEST_BYTES:
        raise VerificationError("Manifest size invalid.")
    try:
        value = json.loads(raw.decode("ascii"), object_pairs_hook=_object,
                           parse_constant=_invalid_constant)
    except (UnicodeError, ValueError, RecursionError):
        raise VerificationError("Manifest must be bounded canonical ASCII JSON.") from None
    if type(value) is not dict or set(value) != {
        "schema_version", "recipe_id", "recipe_version", "license", "operations"
    }:
        raise VerificationError("Manifest is not the closed v1 schema.")
    if type(value["schema_version"]) is not int or value["schema_version"] != 1:
        raise VerificationError("Unsupported manifest schema version.")
    if (type(value["recipe_id"]) is not str
            or not re.fullmatch(r"[a-z][a-z0-9-]{0,62}", value["recipe_id"])):
        raise VerificationError("Invalid recipe identifier.")
    if (type(value["recipe_version"]) is not str
            or not re.fullmatch(r"(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})", value["recipe_version"])):
        raise VerificationError("Invalid recipe version.")
    if type(value["license"]) is not str or value["license"] not in LICENSES:
        raise VerificationError("Unsupported declared license.")
    ops = value["operations"]
    if (type(ops) is not list or not 1 <= len(ops) <= len(OPERATIONS)
            or any(type(x) is not str or x not in OPERATIONS for x in ops)
            or len(set(ops)) != len(ops)):
        raise VerificationError("Only distinct approved declarative planning identifiers are accepted.")
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    if not hmac.compare_digest(raw, canonical):
        raise VerificationError("Manifest is not in exact v1 canonical byte format.")
    return value


def verify_manifest(manifest_path: str | Path, signature_path: str | Path,
                    public_key_path: str | Path, trusted_key_sha256: str) -> dict[str, Any]:
    from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.hazmat.primitives.serialization import (
        Encoding, PublicFormat, load_pem_public_key,
    )

    if type(trusted_key_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", trusted_key_sha256):
        raise VerificationError("Independently trusted lowercase SHA256 key fingerprint required.")
    raw = _read_local(manifest_path, 1, MAX_MANIFEST_BYTES)
    signature = _read_local(signature_path, 64, 64)
    public_pem = _read_local(public_key_path, 100, 256)
    # Explicit SPKI public-key framing; never load or handle private key formats.
    if not re.fullmatch(rb"-----BEGIN PUBLIC KEY-----\n[A-Za-z0-9+/=]{59,64}\n-----END PUBLIC KEY-----\n", public_pem):
        raise VerificationError("Canonical Ed25519 SPKI PEM public key required.")
    try:
        public = load_pem_public_key(public_pem)
        if not isinstance(public, Ed25519PublicKey) or public.public_bytes(
                Encoding.PEM, PublicFormat.SubjectPublicKeyInfo) != public_pem:
            raise VerificationError("Canonical Ed25519 SPKI PEM public key required.")
        fingerprint = hashlib.sha256(public.public_bytes(
            Encoding.DER, PublicFormat.SubjectPublicKeyInfo)).hexdigest()
        if not hmac.compare_digest(fingerprint, trusted_key_sha256):
            raise VerificationError("Public key fingerprint does not match independently supplied trust value.")
        public.verify(signature, raw)
    except (ValueError, UnsupportedAlgorithm, InvalidSignature):
        raise VerificationError("Ed25519 public key or signature verification failed.") from None
    manifest = validate_manifest(raw)
    return {
        "manifest_schema_version": manifest["schema_version"],
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "public_key_spki_sha256": fingerprint,
        "signature_status": "valid_for_operator_selected_public_key",
        "schema_status": "valid_closed_planning_manifest_v1",
        "publisher_security": "not_verified",
        "execution_status": "not_executed",
    }


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise VerificationError("Invalid verifier arguments. Use --help.")


def main(argv=None):
    try:
        parser = _ArgumentParser(description="Verify an offline signed declarative planning manifest. No execution.")
        parser.add_argument("--manifest", required=True)
        parser.add_argument("--signature", required=True)
        parser.add_argument("--public-key", required=True)
        parser.add_argument("--trusted-key-sha256", required=True)
        args = parser.parse_args(argv)
        result = verify_manifest(args.manifest, args.signature, args.public_key, args.trusted_key_sha256)
        print(json.dumps(result, sort_keys=True))
        return 0
    except VerificationError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (ImportError, OSError, ValueError, TypeError):
        print("Verification unavailable or failed.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
