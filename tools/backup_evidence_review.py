"""Review anonymous, operator-declared backup and restore-drill evidence offline."""
from __future__ import annotations

import json
import sys

MAX_BYTES = 131_072
MAX_ROWS = 512
MAX_SECONDS = 10 * 366 * 24 * 3600
FIELDS = {
    "backup_age_seconds", "backup_age_target_seconds", "restore_outcome",
    "restore_duration_seconds", "restore_duration_target_seconds",
    "drill_age_seconds", "drill_age_target_seconds",
}


class InvalidEvidence(ValueError):
    pass


def invalid() -> InvalidEvidence:
    return InvalidEvidence("Invalid sanitized backup review input; no report generated.")


def pairs(items):
    value = {}
    for key, item in items:
        if key in value:
            raise invalid()
        value[key] = item
    return value


def exact_integer(raw: str) -> int:
    if raw.startswith("-") or len(raw) > 9:
        raise invalid()
    value = int(raw)
    if value > MAX_SECONDS:
        raise invalid()
    return value


def reject_number(_raw):
    raise invalid()


def seconds(value, *, target=False):
    if value is None:
        return None
    if type(value) is not int or not int(target) <= value <= MAX_SECONDS:
        raise invalid()
    return value


def compare(value, target):
    if target is None:
        return "missing_target"
    if value is None:
        return "missing_evidence"
    return "within_target" if value <= target else "exceeds_target"


def review(raw: bytes) -> dict:
    if not raw or len(raw) > MAX_BYTES:
        raise invalid()
    try:
        source = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                            parse_int=exact_integer, parse_float=reject_number,
                            parse_constant=reject_number)
    except (UnicodeError, ValueError, RecursionError):
        raise invalid() from None
    if not isinstance(source, dict) or set(source) != {"schema_version", "observations"}:
        raise invalid()
    if type(source["schema_version"]) is not int or source["schema_version"] != 1:
        raise invalid()
    rows = source["observations"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise invalid()
    labels = ("missing_target", "missing_evidence", "within_target", "exceeds_target")
    backup = dict.fromkeys(labels, 0)
    recency = dict.fromkeys(labels, 0)
    duration = dict.fromkeys((*labels, "not_reported_successful"), 0)
    outcomes = dict.fromkeys(("not_reported", "not_run", "failed", "reported_successful"), 0)
    for row in rows:
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise invalid()
        age = seconds(row["backup_age_seconds"])
        age_target = seconds(row["backup_age_target_seconds"], target=True)
        elapsed = seconds(row["restore_duration_seconds"])
        elapsed_target = seconds(row["restore_duration_target_seconds"], target=True)
        drill_age = seconds(row["drill_age_seconds"])
        drill_target = seconds(row["drill_age_target_seconds"], target=True)
        outcome = row["restore_outcome"]
        if not isinstance(outcome, str) or outcome not in outcomes:
            raise invalid()
        if outcome in ("not_reported", "not_run") and (elapsed is not None or drill_age is not None):
            raise invalid()
        outcomes[outcome] += 1
        backup[compare(age, age_target)] += 1
        recency[compare(drill_age, drill_target)] += 1
        label = compare(elapsed, elapsed_target) if outcome == "reported_successful" else "not_reported_successful"
        duration[label] += 1
    return {
        "kind": "offline_operator_backup_evidence_review",
        "observation_count": len(rows),
        "backup_recency_counts": backup,
        "reported_restore_outcome_counts": outcomes,
        "drill_recency_counts": recency,
        "successful_drill_duration_counts": duration,
        "limitations": [
            "Operator-declared observations only; no independently verified backup or restore.",
            "Backup age is not proof of actual recovery point or data integrity.",
            "A reported successful drill does not prove production recovery time or availability.",
            "Use ages from one explicitly chosen observation time and comparable scope per row; rows are not deduplicated.",
            "Null is unknown, not zero. Outputs are aggregate counts, not per-resource details or an overall pass score.",
            "No network calls, backup files, credentials, scheduling, restore actions or resource changes.",
        ],
    }


def main() -> int:
    try:
        result = review(sys.stdin.buffer.read(MAX_BYTES + 1))
    except InvalidEvidence as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
