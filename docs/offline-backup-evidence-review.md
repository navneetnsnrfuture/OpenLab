# Offline backup evidence review

A local planning helper for Phase 11/15 disaster-recovery readiness. Compare an operator's sanitized observations with operator-chosen backup age, restore drill age and restore duration targets. This is not a backup engine, restore tester, disaster recovery certification or an official RPO/RTO measurement.

Run using Python 3.10+ and standard library only, from the repository root:

```sh
python tools/backup_evidence_review.py < observations.json
```

Example synthetic `observations.json`:

```json
{
  "schema_version": 1,
  "observations": [{
    "backup_age_seconds": 3600,
    "backup_age_target_seconds": 7200,
    "restore_outcome": "reported_successful",
    "restore_duration_seconds": 900,
    "restore_duration_target_seconds": 1800,
    "drill_age_seconds": 86400,
    "drill_age_target_seconds": 604800
  }]
}
```

Use one anonymous observation per comparable recovery scope, with ages calculated as of a consistent observation time. Do not include names, identifiers, timestamps, endpoints, credentials, actual backup data or free-form text. Ages and elapsed durations must be nonnegative integer seconds, target durations positive integer seconds; `null` means unavailable. Choose `not_reported`, `not_run`, `failed` or `reported_successful` for the drill outcome. Unrun/unreported drills cannot include drill age/duration; failed drills count separately, never as successful duration evidence. A reported successful drill may still have missing evidence. Recency includes reported failed drills; it does not indicate that the drill succeeded. Equal boundaries count within target. Missing target is classified separately from missing evidence; no combined readiness score. Maximum 512 observations, input 128 KiB, duration/age bound ten leap years. All invalid input receives a generic message, exit 2 and no report.

Outputs aggregate counts only. They do not contain raw ages, durations, policy values or resource IDs. Operator-reported evidence may be mistaken; a backup file existing does not prove recoverable data; a drill under ideal conditions does not prove production RTO. Independently test real restoration in an authorized isolated environment before making readiness decisions. No network access, backup/restore, account permissions, scheduling, pricing or infrastructure modification is performed.

Tests: `python -m unittest discover -s tests -p test_backup_evidence_review.py -v`.
