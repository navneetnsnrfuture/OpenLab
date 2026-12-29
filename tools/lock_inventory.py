"""Offline, source-filtered lockfile component inventory (not installed SBOM)."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tomllib

MAX_INPUT_BYTES = 1024 * 1024
MAX_PACKAGES = 2000
MAX_OUTPUT_BYTES = 1024 * 1024
CARGO_PUBLIC_SOURCE = "registry+https://github.com/rust-lang/crates.io-index"
UV_PUBLIC_SOURCE = {"registry": "https://pypi.org/simple"}
CARGO_VERSION = re.compile(r"(0|[1-9]\d{0,11})\.(0|[1-9]\d{0,11})\.(0|[1-9]\d{0,11})(?:-[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)?(?:\+[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)?", re.ASCII)
# Conservative subset of already-normalized PEP 440 versions emitted by uv.
UV_VERSION = re.compile(r"(?:(?:0|[1-9]\d{0,11})!)?(?:0|[1-9]\d{0,11})(?:\.(?:0|[1-9]\d{0,11}))*"
                        r"(?:(?:a|b|rc)(?:0|[1-9]\d{0,11}))?(?:\.post(?:0|[1-9]\d{0,11}))?"
                        r"(?:\.dev(?:0|[1-9]\d{0,11}))?", re.ASCII)


class InventoryError(Exception):
    """Fixed sanitized messages only."""


def _identity(s):
    return s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _read_local(raw: str | Path, minimum: int, maximum: int) -> bytes:
    """Open each path component without following links, then read one guarded file."""
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise InventoryError("POSIX no-follow file support required.")
    path = Path(raw)
    if ".." in path.parts:
        raise InventoryError("Parent directory traversal is not accepted.")
    if not path.is_absolute():
        path = Path.cwd() / path
    if path.anchor != "/" or not path.name:
        raise InventoryError("Explicit regular local file required.")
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
            raise InventoryError("File must be owned, nonlinked, non-writable by others and within size bounds.")
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=dfd)
        if _identity(os.fstat(fd)) != _identity(before):
            raise InventoryError("File changed before reading.")
        data = bytearray()
        while len(data) <= maximum:
            chunk = os.read(fd, min(4096, maximum + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
        if (len(data) != before.st_size or len(data) > maximum
                or _identity(os.fstat(fd)) != _identity(before)
                or _identity(os.stat(path.name, dir_fd=dfd, follow_symlinks=False)) != _identity(before)):
            raise InventoryError("File changed while reading.")
        return bytes(data)
    except (OSError, ValueError, TypeError):
        raise InventoryError("Unable to read explicit local file safely.") from None
    finally:
        if fd is not None:
            os.close(fd)
        if dfd is not None:
            os.close(dfd)



def inventory(raw: bytes, lock_format: str) -> dict:
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_INPUT_BYTES:
        raise InventoryError("Lockfile exceeds supported size bounds.")
    if lock_format not in {"cargo-v4", "uv-v1-r3"}:
        raise InventoryError("Unsupported explicit lock format.")
    try:
        doc = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        raise InventoryError("Invalid or unsupported TOML lockfile.") from None
    # Do not infer a parser version or treat another TOML file as a supported lock format.
    version = doc.get("version")
    if type(version) is not int or (
        lock_format == "cargo-v4" and (version != 4 or "revision" in doc)
    ) or (
        lock_format == "uv-v1-r3" and (version != 1 or type(doc.get("revision")) is not int
                                       or doc["revision"] != 3)
    ):
        raise InventoryError("Unsupported lock schema version.")
    rows = doc.get("package")
    if type(rows) is not list or not 1 <= len(rows) <= MAX_PACKAGES:
        raise InventoryError("Lock package entry count outside supported bounds.")
    components = []
    seen = set()
    omitted = 0
    for row in rows:
        if type(row) is not dict or type(row.get("name")) is not str or type(row.get("version")) is not str:
            raise InventoryError("Invalid lock package record.")
        name, ver = row["name"], row["version"]
        if not 1 <= len(name) <= 200 or not 1 <= len(ver) <= 100:
            raise InventoryError("Package identity exceeds supported bounds.")
        if lock_format == "cargo-v4":
            source = row.get("source")
            if source is not None and type(source) is not str:
                raise InventoryError("Invalid Cargo source field.")
            if source != CARGO_PUBLIC_SOURCE:
                omitted += 1
                continue
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name) or not CARGO_VERSION.fullmatch(ver):
                raise InventoryError("Unsupported public Cargo package identity.")
            # Source/checksum claims are only declarations. No crate downloaded or digest verified.
            if type(row.get("checksum")) is not str or not re.fullmatch(r"[0-9a-f]{64}", row["checksum"]):
                raise InventoryError("Invalid public Cargo checksum declaration.")
            ecosystem = "cargo"
        else:
            source = row.get("source")
            if type(source) is not dict:
                raise InventoryError("Invalid uv source field.")
            if source != UV_PUBLIC_SOURCE:
                omitted += 1
                continue
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or not UV_VERSION.fullmatch(ver):
                raise InventoryError("Unsupported normalized public PyPI package identity.")
            ecosystem = "pypi"
        identity = (ecosystem, name, ver)
        if identity in seen:
            raise InventoryError("Duplicate public component identity; lock variant ambiguity refused.")
        seen.add(identity)
        components.append({"ecosystem": ecosystem, "name": name, "version": ver,
                           "scope": "lock_declared_scope_unknown"})
    components.sort(key=lambda c: (c["ecosystem"], c["name"], c["version"]))
    result = {
        "kind": "offline_public_registry_lock_inventory_v1",
        "source_format": lock_format,
        "lock_sha256": hashlib.sha256(raw).hexdigest(),
        "lock_package_entries": len(rows),
        "public_components": components,
        "omitted_unrecognized_source_entries": omitted,
        "installed_status": "not_verified",
        "artifact_integrity": "not_verified",
        "dependency_scope": "direct_transitive_platform_feature_scope_not_resolved",
        "vulnerability_status": "not_scanned",
    }
    if len(json.dumps(result, separators=(",", ":")).encode()) > MAX_OUTPUT_BYTES:
        raise InventoryError("Inventory exceeds output cap.")
    return result


def inspect_lock(path: str | Path, lock_format: str) -> dict:
    return inventory(_read_local(path, 1, MAX_INPUT_BYTES), lock_format)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise InventoryError("Invalid inventory arguments. Use --help.")


def main(argv=None):
    try:
        parser = _Parser(description="Read a trusted explicit local lockfile; no package install or network.")
        parser.add_argument("--file", required=True)
        parser.add_argument("--format", required=True, choices=["cargo-v4", "uv-v1-r3"])
        args = parser.parse_args(argv)
        print(json.dumps(inspect_lock(args.file, args.format), sort_keys=True, separators=(",", ":")))
        return 0
    except InventoryError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError):
        print("Inventory unavailable or failed.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
