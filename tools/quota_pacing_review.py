"""Offline arithmetic for operator-supplied quota measurements; no provider access."""
from __future__ import annotations

import json
import math
import sys

MAX_BYTES = 131_072
MAX_VALUE = 10**15
MAX_SECONDS = 366 * 24 * 60 * 60
MAX_METRICS = 512


class InvalidEvidence(ValueError):
    pass


def invalid() -> InvalidEvidence:
    return InvalidEvidence("Invalid sanitized quota review input; no report generated.")


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise invalid()
        result[key] = value
    return result


def parse_int(raw):
    if raw.startswith("-") or len(raw) > 16:
        raise invalid()
    value = int(raw)
    if value > MAX_VALUE:
        raise invalid()
    return value


def reject_number(_raw):
    raise invalid()


def number(value, *, maximum=MAX_VALUE, nullable=False):
    if nullable and value is None:
        return None
    if type(value) is not int or not 0 <= value <= maximum:
        raise invalid()
    return value


def fraction(numerator, denominator):
    common = math.gcd(numerator, denominator)
    return {"numerator": numerator // common, "denominator": denominator // common}


def review(raw: bytes) -> dict:
    if not raw or len(raw) > MAX_BYTES:
        raise invalid()
    try:
        source = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                            parse_int=parse_int, parse_float=reject_number,
                            parse_constant=reject_number)
    except (UnicodeError, ValueError, RecursionError):
        raise invalid() from None
    if not isinstance(source, dict) or set(source) != {
        "schema_version", "scope_and_units_confirmed", "elapsed_seconds",
        "period_seconds", "metrics"
    }:
        raise invalid()
    if type(source["schema_version"]) is not int or source["schema_version"] != 1:
        raise invalid()
    if source["scope_and_units_confirmed"] is not True:
        raise invalid()
    duration = number(source["period_seconds"], maximum=MAX_SECONDS)
    elapsed = number(source["elapsed_seconds"], maximum=MAX_SECONDS)
    if duration == 0 or elapsed > duration:
        raise invalid()
    metrics = source["metrics"]
    if not isinstance(metrics, list) or not 1 <= len(metrics) <= MAX_METRICS:
        raise invalid()
    reports = []
    for idx, row in enumerate(metrics, 1):
        if not isinstance(row, dict) or set(row) != {"allowance", "consumed"}:
            raise invalid()
        limit = number(row["allowance"], nullable=True)
        used = number(row["consumed"], nullable=True)
        report = {
            "metric_index": idx,
            "status": "missing_evidence",
            "remaining": None,
            "overage": None,
            "consumption_fraction": None,
            "linear_scenario": None,
        }
        if limit is not None and used is not None:
            report.update(
                status="exceeded" if used > limit else "exhausted" if used == limit else "remaining",
                remaining=max(0, limit - used),
                overage=max(0, used - limit),
                consumption_fraction=fraction(used, limit) if limit else None,
            )
            if elapsed:
                # Exact rational scenario assuming observed average remains constant.
                projected = used * duration
                cap = limit * elapsed
                report["linear_scenario"] = {
                    "consumption_at_period_end": fraction(projected, elapsed),
                    "comparison_to_allowance": (
                        "above" if projected > cap else "equal" if projected == cap else "below"
                    ),
                }
        reports.append(report)
    return {
        "kind": "offline_quota_pacing_review",
        "elapsed_fraction": fraction(elapsed, duration),
        "metrics": reports,
        "limitations": [
            "Each row is one operator-declared meter with matching scope and integer units, not a sum across meters.",
            "Zero allowance means zero permitted units, not an unlimited plan; use null for unknown.",
            "Linear scenario is arithmetic at unchanged observed average, not a forecast or guarantee.",
            "Current consumption, billing cycle/reset, quotas and provider eligibility must be independently verified.",
            "No provider access, billing calculations, plan changes, notifications or resource actions.",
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
