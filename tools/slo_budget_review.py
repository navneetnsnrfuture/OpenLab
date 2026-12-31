"""Offline review of explicitly declared, disjoint request-count partitions."""
from __future__ import annotations

import json
import sys

PPM = 1_000_000
MAX_COUNT = 1_000_000_000_000
MAX_WINDOWS = 512
MAX_BYTES = 131_072


class InvalidEvidence(ValueError):
    pass


def invalid() -> InvalidEvidence:
    return InvalidEvidence("Invalid sanitized SLO review input; no report generated.")


def pairs(items):
    values = {}
    for key, value in items:
        if key in values:
            raise invalid()
        values[key] = value
    return values


def exact_int(raw: str) -> int:
    if raw.startswith("-") or len(raw) > 13:
        raise invalid()
    value = int(raw)
    if value > MAX_COUNT:
        raise invalid()
    return value


def reject_number(_raw):
    raise invalid()


def count(value):
    if value is None:
        return None
    if type(value) is not int or not 0 <= value <= MAX_COUNT:
        raise invalid()
    return value


def review(raw: bytes) -> dict:
    if not raw or len(raw) > MAX_BYTES:
        raise invalid()
    try:
        source = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                            parse_int=exact_int, parse_float=reject_number,
                            parse_constant=reject_number)
    except (UnicodeError, ValueError, RecursionError):
        raise invalid() from None
    if not isinstance(source, dict) or set(source) != {
        "schema_version", "target_success_ppm", "disjoint_scope_confirmed", "windows"
    }:
        raise invalid()
    if type(source["schema_version"]) is not int or source["schema_version"] != 1:
        raise invalid()
    target = source["target_success_ppm"]
    if type(target) is not int or not 1 <= target <= PPM:
        raise invalid()
    if source["disjoint_scope_confirmed"] is not True:
        raise invalid()
    windows = source["windows"]
    if not isinstance(windows, list) or not 1 <= len(windows) <= MAX_WINDOWS:
        raise invalid()
    total = successful = missing = empty = 0
    for row in windows:
        if not isinstance(row, dict) or set(row) != {"total_requests", "successful_requests"}:
            raise invalid()
        n, good = count(row["total_requests"]), count(row["successful_requests"])
        if n is not None and good is not None and good > n:
            raise invalid()
        if n is None or good is None:
            missing += 1
        elif n == 0:
            empty += 1
        else:
            total += n
            successful += good
    result = {
        "kind": "offline_request_slo_budget_review",
        "target_success_ppm": target,
        "window_count": len(windows),
        "missing_evidence_windows": missing,
        "zero_request_windows": empty,
        "status": "missing_evidence" if missing else "zero_requests" if total == 0 else "computed",
        "aggregate": None,
        "limitations": [
            "Operator-declared disjoint partitions of one comparable request-based service and period only.",
            "No log collection, telemetry source validation, request classification, duplicate detection or uptime measurement.",
            "Unknown input suppresses the overall aggregate; zero requests is not success.",
            "Integer budget counts are hypothetical for observed requests, not future traffic or SLA compliance.",
            "No network calls, resource changes, notifications or capacity/cost recommendations.",
        ],
    }
    if missing or total == 0:
        return result
    failures = total - successful
    allowance = total * (PPM - target) // PPM
    result["aggregate"] = {
        "total_requests": total,
        "successful_requests": successful,
        "unsuccessful_requests": failures,
        "observed_success_fraction": {"numerator": successful, "denominator": total},
        "maximum_unsuccessful_requests_at_target": allowance,
        "remaining_unsuccessful_request_budget": max(0, allowance - failures),
        "excess_unsuccessful_requests": max(0, failures - allowance),
        "target_review": "within_target" if successful * PPM >= total * target else "below_target",
        # Exact normalized ratio, not rounded percent. No meaningful finite ratio for 100% target.
        "observed_burn_rate_fraction": None if target == PPM else {
            "numerator": failures * PPM,
            "denominator": total * (PPM - target),
        },
    }
    return result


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
