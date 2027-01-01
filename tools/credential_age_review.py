"""Aggregate anonymous operator-declared credential age evidence, locally only."""
from __future__ import annotations
import json
import sys

MAX_BYTES = 65_536
MAX_ROWS = 512
MAX_DAYS = 36_600
FIELDS = {"state", "age_days", "target_days"}

class InvalidEvidence(ValueError):
    pass

def invalid():
    return InvalidEvidence("Invalid sanitized credential-age input; no report generated.")

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise invalid()
        result[key] = value
    return result

def bounded_integer(raw):
    if raw.startswith("-") or len(raw) > 5:
        raise invalid()
    return int(raw)

def reject_number(_):
    raise invalid()

def days(value, *, target=False):
    if value is None:
        return None
    if type(value) is not int or not int(target) <= value <= MAX_DAYS:
        raise invalid()
    return value

def review(raw: bytes) -> dict:
    if not raw or len(raw) > MAX_BYTES:
        raise invalid()
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs,
                          parse_int=bounded_integer, parse_float=reject_number,
                          parse_constant=reject_number)
    except (UnicodeError, ValueError, RecursionError):
        raise invalid() from None
    if not isinstance(data, dict) or set(data) != {"schema_version", "observations"}:
        raise invalid()
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise invalid()
    rows = data["observations"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise invalid()
    states = dict.fromkeys(("active", "inactive", "unknown"), 0)
    ages = dict.fromkeys(("within_target", "exceeds_target", "missing_age",
                          "missing_target", "missing_both"), 0)
    for row in rows:
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise invalid()
        state = row["state"]
        if not isinstance(state, str) or state not in states:
            raise invalid()
        age = days(row["age_days"])
        target = days(row["target_days"], target=True)
        states[state] += 1
        if state != "active":
            if age is not None or target is not None:
                raise invalid()
            continue
        if age is None and target is None:
            label = "missing_both"
        elif age is None:
            label = "missing_age"
        elif target is None:
            label = "missing_target"
        else:
            label = "within_target" if age <= target else "exceeds_target"
        ages[label] += 1
    return {
        "kind": "offline_operator_credential_age_review",
        "observation_count": len(rows),
        "reported_state_counts": states,
        "active_age_review_counts": ages,
        "limitations": [
            "Only anonymous operator-declared records at a common observation time; no deduplication or independent evidence.",
            "Targets are operator policy inputs, not provider requirements; null means unknown.",
            "Inactive and unknown states are excluded from age comparisons; neither demonstrates revocation.",
            "Within target is not a security pass. Review credential lifecycle, scope and dependencies separately.",
            "No identities, credentials, provider calls, storage, rotation, revocation or other account changes.",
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
