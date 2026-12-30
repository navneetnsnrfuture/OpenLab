# Offline resource request / peak review

**Local optimization starter (phases 2, 7, 13).** A developer with comparable, sanitized CPU and memory observations can check how many resource instances are above a declared request/limit, below half the request or lack data. This is not a Kubernetes connector, live monitoring, right-sizing or a billing prediction.

## Use case

You are reviewing a deployment before resizing it. Manually prepare one anonymous row per comparable resource instance using approved telemetry and configuration. The operator must ensure each peak was measured for the same resource instance and unit across a representative observation window; no names, credentials, resource IDs, URLs, raw logs or cost data belong in this file. If unavailable, use null, not zero. Sample count zero requires null peaks. Use normalized integer CPU millicores and memory bytes only; Kubernetes Quantity syntax and deployment YAML are not accepted.

```json
{"schema_version":1,"observations":[{"sample_count":60,"window_seconds":3600,"cpu_millicores":{"request":500,"limit":1000,"observed_peak":180},"memory_bytes":{"request":536870912,"limit":1073741824,"observed_peak":629145600}}]}
```

Save as `sample.json`, then run from the checkout:

```sh
python tools/resource_sample_review.py < sample.json
python -m unittest discover -s tests -p test_resource_sample_review.py -v
```

A single sample of this shape is one CPU below-half-request flag and one memory above-request flag. Neither is proof that capacity can safely be reduced; the same values in different traffic or time windows can have different implications.

## Exact boundaries

- A strict JSON v1 schema accepts 1–512 rows, up to 256 KiB. Each metric has request, limit and observed_peak; each is null or a bounded non-negative integer in its declared unit. Duplicate keys, booleans, floats, exponent syntax, negative zero, unknown fields and inconsistent request/limit are refused.
- Request states are exclusive: missing request, missing peak, zero request, below half (two times peak < request), half through equal request, above request. Limit states are separately exclusive. A missing request takes precedence over a missing peak. A zero request follows available-peak validation and never produces a percentage. Limit zero is an explicit numeric comparison, not an assertion about provider semantics.
- Output contains aggregate counts for the user-supplied rows only, explicit zero/single-sample counts and limitations. No identifiers, raw metrics, windows, unsupported savings, automatic recommendations or confidence claims.
- Rows are anonymous, so the operator must avoid duplicating or mixing resource instances. A low observed peak may conceal bursts, sparse samples, seasonality or service-level constraints. Check more representative data, headroom, latency, throttling, OOM events and applicable platform documentation before changing resources.
- This is stdlib-only local CLI functionality; no network, provider accounts, database, automatic cloud mutation, browser route, new deployment, or live credentials. It is not a public hosted scanner. No claim of full security review.
