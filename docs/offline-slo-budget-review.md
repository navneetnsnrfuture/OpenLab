# Offline request SLO budget review

Phase 13 bounded monitoring/policy preview. An operator can review aggregate request counts against an explicitly selected service-level objective without connecting a cloud account or exporting logs. Use one service, one period and mutually disjoint partitions of comparable classified requests. Confirming the scope is an operator assertion; this tool cannot independently verify it.

Example (synthetic):

```sh
printf '%s\n' '{"schema_version":1,"target_success_ppm":999000,"disjoint_scope_confirmed":true,"windows":[{"total_requests":100,"successful_requests":98},{"total_requests":9900,"successful_requests":9892}]}' | python tools/slo_budget_review.py
```

Here 9,990 of 10,000 requests succeeded, equal to the declared 99.9% objective. The maximum unsuccessful count for this observed denominator is 10. The observed burn-rate ratio is exactly 1, and there is no remaining unsuccessful-request budget at that denominator. This is not an uptime measurement, forward traffic forecast, provider SLA or independently established availability.

- target is integer parts per million (1..1,000,000). Counts are literal non-negative integers up to 10¹² per partition. Reject strings, booleans, floats, scientific notation, duplicate fields and unknown fields.
- Maximum 512 partitions and 128 KiB input. Missing counts (null) suppress the whole-period aggregate; zero requests does not establish success.
- The maximum unsuccessful count is floor(total × (1,000,000 − target) / 1,000,000); comparison uses cross multiplication rather than rounded percentages. Fractions remain exact. The burn-rate fraction is unavailable for a 100% target.
- Input is anonymous counts only. Do not paste logs, identifiers, request bodies, secrets or URLs. The tool makes no network requests, provider changes, alert scheduling, or claims about future capacity, cost savings or production readiness.

Run `python -m unittest discover -s tests -p test_slo_budget_review.py -v`. Tests use synthetic partitions and actual CLI invocation.
