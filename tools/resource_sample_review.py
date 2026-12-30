"""Offline resource-request versus observed-peak review; no provider access."""
from __future__ import annotations

import json
import sys

MAX_BYTES = 262_144
MAX_ROWS = 512
MAX_VALUE = 10**15
MAX_WINDOW_SECONDS = 31 * 24 * 3600
MAX_SAMPLE_COUNT = 1_000_000
DIMENSIONS = ("cpu", "memory")
FIELDS = {"request", "limit", "observed_peak"}
ROW_FIELDS = {"sample_count", "window_seconds", "cpu_millicores", "memory_bytes"}
REQUEST_LABELS = ("missing_request", "missing_peak", "zero_request", "below_half_request",
                  "half_to_request", "above_request")
LIMIT_LABELS = ("missing_limit", "missing_peak", "at_or_below_limit", "above_limit")


class InvalidSample(ValueError):
    """No original input is echoed."""


def invalid() -> InvalidSample:
    return InvalidSample("Malformed or unsupported sanitized resource sample; no report generated.")


def pairs(raw: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in raw:
        if key in result:
            raise invalid()
        result[key] = value
    return result


def reject_number(_raw: str):
    raise invalid()


def integer(raw: str) -> int:
    # Exact, finite non-negative integers only, including lexical rejection of negative zero.
    if len(raw) > 16 or raw.startswith("-"):
        raise invalid()
    value = int(raw)
    if value > MAX_VALUE:
        raise invalid()
    return value


def count(value: object, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise invalid()
    return value


def amount(value: object) -> int | None:
    return None if value is None else count(value, 0, MAX_VALUE)


def check_metric(value: object, sample_count: int) -> tuple[str, str]:
    if not isinstance(value, dict) or set(value) != FIELDS:
        raise invalid()
    request, limit, peak = (amount(value[key]) for key in ("request", "limit", "observed_peak"))
    if request is not None and limit is not None and request > limit:
        raise invalid()
    if sample_count == 0 and peak is not None:
        raise invalid()
    if request is None:
        request_label = "missing_request"
    elif peak is None:
        request_label = "missing_peak"
    elif request == 0:
        request_label = "zero_request"
    elif peak > request:
        request_label = "above_request"
    elif 2 * peak < request:
        request_label = "below_half_request"
    else:
        request_label = "half_to_request"
    if limit is None:
        limit_label = "missing_limit"
    elif peak is None:
        limit_label = "missing_peak"
    elif peak > limit:
        limit_label = "above_limit"
    else:
        limit_label = "at_or_below_limit"
    return request_label, limit_label


def review(raw: bytes) -> dict:
    if not raw or len(raw) > MAX_BYTES:
        raise invalid()
    try:
        snapshot = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_int=integer,
                              parse_float=reject_number, parse_constant=reject_number)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise invalid() from None
    if not isinstance(snapshot, dict) or set(snapshot) != {"schema_version", "observations"}:
        raise invalid()
    if type(snapshot["schema_version"]) is not int or snapshot["schema_version"] != 1:
        raise invalid()
    rows = snapshot["observations"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise invalid()
    result = {dim: {"request": dict.fromkeys(REQUEST_LABELS, 0),
                    "limit": dict.fromkeys(LIMIT_LABELS, 0)} for dim in DIMENSIONS}
    no_samples = 0
    single_sample = 0
    for row in rows:
        if not isinstance(row, dict) or set(row) != ROW_FIELDS:
            raise invalid()
        n = count(row["sample_count"], 0, MAX_SAMPLE_COUNT)
        count(row["window_seconds"], 1, MAX_WINDOW_SECONDS)
        no_samples += n == 0
        single_sample += n == 1
        for dim, field in (("cpu", "cpu_millicores"), ("memory", "memory_bytes")):
            req, lim = check_metric(row[field], n)
            result[dim]["request"][req] += 1
            result[dim]["limit"][lim] += 1
    return {
        "kind": "local_resource_request_peak_review",
        "observation_count": len(rows),
        "zero_sample_observation_count": no_samples,
        "single_sample_observation_count": single_sample,
        "dimension_counts": result,
        "limitations": [
            "One anonymous operator-supplied report only. No raw values, IDs, names or window details exported.",
            "Rows are not deduplicated; operator must use one comparable observation per resource instance.",
            "CPU and memory are normalized integer millicores and bytes. Null means unavailable; zero remains an actual zero.",
            "Below half of request is an arithmetic review flag, not a utilization, idle, scaling or savings recommendation.",
            "Observed peak depends on sampling interval, window and representativeness. No real-time metrics, pricing or reliability conclusion.",
            "No cluster, provider, network, credentials, commands or infrastructure changes.",
        ],
    }


def main() -> int:
    try:
        report = review(sys.stdin.buffer.read(MAX_BYTES + 1))
    except InvalidSample as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
