# Offline quota pacing review

Phase 2 / 13 optional standard-library CLI for comparing independently reported provider meter consumption to explicit allowances. Useful for checking a monthly traffic, invocation or compute quota before the billing period resets. Paste only anonymous integer counts with matching units (for example bytes or seconds; do not mix). Use the actual plan terms and actual reset window, not guessed provider allowances.

```sh
printf '%s' '{"schema_version":1,"scope_and_units_confirmed":true,"elapsed_seconds":864000,"period_seconds":2592000,"metrics":[{"allowance":1000,"consumed":400},{"allowance":2000,"consumed":100},{"allowance":null,"consumed":0}]}' | python tools/quota_pacing_review.py
```

The first anonymous meter has 600 units remaining, with a constant-average arithmetic scenario of 1200 units by period end. The second's scenario is 300. The third remains unknown; an unknown allowance is not free or unlimited. An explicitly zero allowance represents zero permitted units. Missing consumption or allowance suppresses that meter's calculation. At elapsed zero no linear scenario is computed. Exact fractions are not rounded predictions. No aggregation across units or scopes.

- Operator must ensure each record measures the same units and billing scope and the same actual period; no provenance validation.
- Input is capped, closed schema, UTF-8 JSON, with no unknown keys, duplicates, floating point or negative counts. Output excludes account identifiers, provider labels and raw payloads.
- No network call, account credentials, real billing estimate, eligibility claim, quota enforcement, notification or plan/hosting change.
- Test: `python -m unittest discover -s tests -p test_quota_pacing_review.py -v`.
