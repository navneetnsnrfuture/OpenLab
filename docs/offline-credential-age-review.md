# Offline credential age evidence review (Phases 12/15)

This optional standard-library CLI aggregates operator-supplied anonymous observations against explicitly chosen rotation review thresholds. It is not a credential scanner, an account connector, a rotation engine, or a security certification. Never supply a credential, account ID, resource name, key fingerprint, secret or token.

Example synthetic input:

```json
{"schema_version":1,"observations":[
  {"state":"active","age_days":91,"target_days":90},
  {"state":"active","age_days":null,"target_days":90},
  {"state":"inactive","age_days":null,"target_days":null},
  {"state":"unknown","age_days":null,"target_days":null}
]}
```

Save anonymous input locally, then run:

```bash
python -m tools.credential_age_review < evidence.json
python -m unittest discover -s tests -p test_credential_age_review.py -v
```

Use one observation time, independently determined ages and applicable targets. Active ages may be zero; targets must be positive whole days. Null is unknown, not zero. Rows must have exactly the documented fields; inactive/unknown rows must have null age and target and are excluded from comparison. Up to 512 rows and 64 KiB input, 36,600-day maximum, no duplicate keys or extra fields. An age equal to the target is within target; exceeding it flags a review against the supplied policy only. No raw ages or targets appear in output. Invalid input returns exit 2 with a fixed error and no report.

Counts are not deduplicated or independently verified. An inactive assertion is not proof of revocation, and a within-target assertion is not evidence of credential safety or least privilege. Expiry, compromise, access scope, actual last usage, provider-specific recommended credential handling, vault and revocation workflows remain separate. No secret is required and no network or account changes occur.
