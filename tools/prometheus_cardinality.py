"""Offline Prometheus 0.0.4 subset: series cardinality review, never a scraper."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter

MAX_BYTES = 1_048_576
MAX_LINES = 20_000
MAX_LINE = 4096
MAX_LABELS = 32
METRIC = re.compile(r"[A-Za-z_:][A-Za-z0-9_:]*")
LABEL = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
VALUE = re.compile(r"(?:[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|NaN|[+-]Inf)")
TIMESTAMP = re.compile(r"-?[0-9]{1,19}")

class InvalidSnapshot(ValueError):
    """Deliberately generic: input can contain sensitive identifiers."""

def invalid() -> InvalidSnapshot:
    return InvalidSnapshot("Unsupported or malformed metric sample; no report generated.")

def skip_space(line: str, i: int) -> int:
    while i < len(line) and line[i] in " \t":
        i += 1
    return i

def labels_at(line: str, i: int) -> tuple[tuple[tuple[str, str], ...], int]:
    if i >= len(line) or line[i] != "{":
        return (), i
    i = skip_space(line, i + 1)
    fields: dict[str, str] = {}
    while i < len(line) and line[i] != "}":
        match = LABEL.match(line, i)
        if not match or len(fields) >= MAX_LABELS:
            raise invalid()
        key = match.group(0)
        if key in fields or key == "__name__":
            raise invalid()
        i = skip_space(line, match.end())
        if i >= len(line) or line[i] != "=":
            raise invalid()
        i = skip_space(line, i + 1)
        if i >= len(line) or line[i] != '"':
            raise invalid()
        i += 1
        value = []
        while i < len(line) and line[i] != '"':
            ch = line[i]
            if ch == "\\":
                i += 1
                if i >= len(line) or line[i] not in {'\\', '"', 'n'}:
                    raise invalid()
                ch = "\n" if line[i] == "n" else line[i]
            elif ord(ch) < 32:
                raise invalid()
            value.append(ch)
            i += 1
        if i >= len(line):
            raise invalid()
        fields[key] = "".join(value)
        i = skip_space(line, i + 1)
        if i < len(line) and line[i] == ",":
            i = skip_space(line, i + 1)
        elif i >= len(line) or line[i] != "}":
            raise invalid()
    if i >= len(line) or line[i] != "}":
        raise invalid()
    # In Prometheus, a missing label and an empty value are equivalent.
    return tuple(sorted((key, val) for key, val in fields.items() if val != "")), i + 1

def sample(line: str) -> tuple[tuple[str, tuple[tuple[str, str], ...]], str]:
    match = METRIC.match(line)
    if not match:
        raise invalid()
    name = match.group(0)
    tags, i = labels_at(line, match.end())
    separated = skip_space(line, i)
    if separated == i:
        raise invalid()
    parts = line[separated:].split()
    if len(parts) not in (1, 2) or not VALUE.fullmatch(parts[0]):
        raise invalid()
    if len(parts) == 2 and not TIMESTAMP.fullmatch(parts[1]):
        raise invalid()
    return (name, tags), parts[0]

def review(raw: bytes) -> dict:
    if not raw or len(raw) > MAX_BYTES or not raw.endswith(b"\n"):
        raise invalid()
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise invalid() from None
    lines = text.split("\n")
    if len(lines) - 1 > MAX_LINES:
        raise invalid()
    by_name: Counter[str] = Counter()
    seen: set[tuple[str, tuple[tuple[str, str], ...]]] = set()
    special = 0
    max_labels = 0
    for line in lines:
        if len(line) > MAX_LINE or "\r" in line or "\x00" in line:
            raise invalid()
        line = line.strip(" \t")
        if not line:
            continue
        if line.startswith("#"):
            if line == "# EOF" or line.startswith("# UNIT "):
                raise invalid()  # Don't present OpenMetrics as text 0.0.4.
            continue  # Comments/help/type metadata are ignored, not validated.
        key, value = sample(line)
        if key in seen:
            raise InvalidSnapshot("Duplicate metric series; no report generated.")
        seen.add(key)
        by_name[key[0]] += 1
        special += value in {"NaN", "+Inf", "-Inf"}
        max_labels = max(max_labels, len(key[1]))
    if not seen:
        raise InvalidSnapshot("No supported samples; no report generated.")
    counts = sorted(by_name.values(), reverse=True)
    return {
        "kind": "local_prometheus_cardinality_snapshot",
        "sample_series_count": len(seen),
        "sample_name_count": len(counts),
        "explicit_nonfinite_sample_count": special,
        "max_nonempty_labels_per_series": max_labels,
        "largest_sample_name_series_counts": counts[:10],
        "limitations": [
            "One operator-supplied text snapshot only; sample names and labels are not exported.",
            "Counts are by literal sample name, not metric family. Histogram buckets and summary quantiles are individual series.",
            "Finite numeric syntax is checked, not float precision or range. No values, rate, utilization, latency, billing, secrets or trends inferred.",
            "ASCII metric/label names, quoted label values and optional integer timestamp subset. Not a full format validator or Prometheus scraper.",
            "No endpoint, network, account, shell execution, persistent storage or provider access.",
        ],
    }

def main() -> int:
    try:
        result = review(sys.stdin.buffer.read(MAX_BYTES + 1))
    except InvalidSnapshot as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
