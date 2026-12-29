"""Read-only aggregate review of an explicit existing local IaC plan JSON.
Never invokes Terraform/OpenTofu, a provider, a backend or an apply.
"""
from __future__ import annotations
import argparse
from collections import Counter
from decimal import Decimal
import json
import os
from pathlib import Path
import stat
import sys

MAX_FILE = 4 * 1024 * 1024
MAX_CHANGES = 5000
SUPPORTED_FORMATS = {"1.0", "1.1", "1.2"}
ACTIONS = {
    ("create",): "create",
    ("update",): "update",
    ("read",): "read",
    ("no-op",): "no-op",
    ("delete",): "delete",
    ("delete", "create"): "replace-delete-first",
    ("create", "delete"): "replace-create-first",
}
# Only static recognized type labels; never output free-form user/provider names.
KNOWN_TYPES = {
    "terraform_data", "aws_instance", "aws_s3_bucket", "aws_lambda_function",
    "aws_db_instance", "aws_ecs_service", "aws_vpc", "aws_iam_role",
    "google_compute_instance", "google_storage_bucket", "google_sql_database_instance",
    "azurerm_linux_virtual_machine", "azurerm_storage_account", "azurerm_resource_group",
    "kubernetes_deployment", "kubernetes_service",
}


class PlanError(Exception):
    """Sanitized fixed messages only."""


def _identity(s):
    return s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _read_local(raw: str | Path, minimum: int, maximum: int) -> bytes:
    """Open each path component without following links, then read one guarded file."""
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise PlanError("POSIX no-follow file support required.")
    path = Path(raw)
    if ".." in path.parts:
        raise PlanError("Parent directory traversal is not accepted.")
    if not path.is_absolute():
        path = Path.cwd() / path
    if path.anchor != "/" or not path.name:
        raise PlanError("Explicit regular local file required.")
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
            raise PlanError("File must be owned, nonlinked, owner-only and within size bounds.")
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=dfd)
        if _identity(os.fstat(fd)) != _identity(before):
            raise PlanError("File changed before reading.")
        data = bytearray()
        while len(data) <= maximum:
            chunk = os.read(fd, min(4096, maximum + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
        if (len(data) != before.st_size or len(data) > maximum
                or _identity(os.fstat(fd)) != _identity(before)
                or _identity(os.stat(path.name, dir_fd=dfd, follow_symlinks=False)) != _identity(before)):
            raise PlanError("File changed while reading.")
        return bytes(data)
    except (OSError, ValueError, TypeError):
        raise PlanError("Unable to read explicit local file safely.") from None
    finally:
        if fd is not None:
            os.close(fd)
        if dfd is not None:
            os.close(dfd)





def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PlanError("Duplicate JSON field in plan.")
        result[key] = value
    return result


def _invalid_constant(_):
    raise PlanError("Nonfinite JSON value not supported.")


def _flag(obj, key):
    if key not in obj:
        return None
    if type(obj[key]) is not bool:
        raise PlanError("Invalid plan status flag.")
    return obj[key]


def _review_array(obj, key):
    # Omitted data is unknown, not evidence of no changes.
    if key not in obj:
        return None
    entries = obj[key]
    if type(entries) is not list or len(entries) > MAX_CHANGES:
        raise PlanError("Plan change array malformed or exceeds bound.")
    counts = {v: 0 for v in ACTIONS.values()}
    detail = Counter()
    seen = set()
    moved = importing = 0
    for entry in entries:
        if type(entry) is not dict:
            raise PlanError("Malformed resource change.")
        address, deposed = entry.get("address"), entry.get("deposed", "")
        if (type(address) is not str or not 1 <= len(address) <= 2048
                or type(deposed) is not str or len(deposed) > 256):
            raise PlanError("Malformed resource change identity.")
        # Only ephemeral equality checking: these may contain private values.
        identity = (address, deposed)
        if identity in seen:
            raise PlanError("Duplicate resource change identity.")
        seen.add(identity)
        mode, kind, change = entry.get("mode"), entry.get("type"), entry.get("change")
        if type(mode) is not str or mode not in {"managed", "data"}:
            raise PlanError("Unsupported resource mode; manual review required.")
        if type(kind) is not str or not 1 <= len(kind) <= 256 or type(change) is not dict:
            raise PlanError("Malformed resource change metadata.")
        seq = change.get("actions")
        if (type(seq) is not list or not 1 <= len(seq) <= 2
                or any(type(a) is not str for a in seq) or tuple(seq) not in ACTIONS):
            raise PlanError("Unsupported or malformed action sequence; manual review required.")
        category = ACTIONS[tuple(seq)]
        if mode == "data" and category not in {"read", "no-op", "delete"}:
            raise PlanError("Unsupported data-resource actions; manual review required.")
        counts[category] += 1
        detail[(mode, kind if kind in KNOWN_TYPES else "other_type", category)] += 1
        if "previous_address" in entry:
            if type(entry["previous_address"]) is not str:
                raise PlanError("Malformed moved-resource marker.")
            moved += 1
        if "importing" in change:
            if type(change["importing"]) is not dict:
                raise PlanError("Malformed import marker.")
            importing += 1
    return {
        "entries": len(entries),
        "action_counts": counts,
        "entries_with_delete_in_action": counts["delete"] + counts["replace-delete-first"] + counts["replace-create-first"],
        "entries_with_create_in_action": counts["create"] + counts["replace-delete-first"] + counts["replace-create-first"],
        "moved_markers": moved,
        "import_markers": importing,
        "by_mode_type_action": [
            {"mode": mode, "type_label": kind, "action": action, "count": n}
            for (mode, kind, action), n in sorted(detail.items())
        ],
    }


def review(raw: bytes) -> dict:
    if type(raw) is not bytes or not 2 <= len(raw) <= MAX_FILE:
        raise PlanError("Plan exceeds supported file bound.")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                         parse_float=Decimal, parse_constant=_invalid_constant)
    except (ValueError, UnicodeError, RecursionError, ArithmeticError):
        raise PlanError("Invalid bounded plan JSON.") from None
    if type(obj) is not dict or type(obj.get("format_version")) is not str or obj["format_version"] not in SUPPORTED_FORMATS:
        raise PlanError("Unsupported plan JSON format version.")
    # Plan markers distinguish state-only and other unrelated JSON. Not provenance proof.
    if (type(obj.get("terraform_version")) is not str or not 1 <= len(obj["terraform_version"]) <= 100
            or type(obj.get("configuration")) is not dict or type(obj.get("planned_values")) is not dict
            or "values" in obj):
        raise PlanError("Expected full plan JSON, not state-only or unrelated JSON.")
    additional = {}
    for key in ("deferred_changes", "action_invocations"):
        if key in obj:
            collection = obj[key]
            if type(collection) is not list or len(collection) > MAX_CHANGES:
                raise PlanError("Unsupported additional plan change structure.")
            additional[key] = len(collection)
        else:
            additional[key] = None
    return {
        "kind": "offline_iac_plan_aggregate_review_v1",
        "declared_format_version": obj["format_version"],
        "reported_flags": {key: _flag(obj, key) for key in ("applyable", "complete", "errored")},
        "planned_resource_changes": _review_array(obj, "resource_changes"),
        "reported_resource_drift": _review_array(obj, "resource_drift"),
        "additional_unreviewed_structure_counts": additional,
        "status": "manual_review_required",
        "plan_provenance": "not_verified",
        "cost_status": "not_estimated",
        "execution_status": "not_executed",
        "checks_and_side_effects": "not_evaluated",
    }


def inspect_plan(path):
    return review(_read_local(path, 2, MAX_FILE))


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise PlanError("Invalid arguments. Use --help.")


def main(argv=None):
    try:
        parser = _Parser(description="Aggregate existing private IaC plan JSON only; no provider or execution.")
        parser.add_argument("--file", required=True)
        parser.add_argument("--confirm-local-plan-only", action="store_true", required=True)
        args = parser.parse_args(argv)
        print(json.dumps(inspect_plan(args.file), sort_keys=True, separators=(",", ":")))
        return 0
    except PlanError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, MemoryError):
        print("Plan review failed safely.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
