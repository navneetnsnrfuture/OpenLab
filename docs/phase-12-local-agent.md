# OpenLab phase 12 — offline Rust local-agent starter

**Status: real executable for declarative plan validation only.** It is not a production agent, provider connector, credential broker/vault, scheduler, command runner, inventory scanner, installer or deployment engine. There is no network implementation, filesystem-scanning implementation, cloud SDK, shell invocation, credential reading or cloud mutation logic. No actual billing, metrics or inventory collection is performed. Static plan grant labels are not real account permissions or proof of user authorization.

## Build and run locally

From local-agent/:

    cargo build --locked --release
    ./target/release/openlab-local-agent --version
    ./target/release/openlab-local-agent status
    ./target/release/openlab-local-agent validate-plan < examples/local-plan.json
    ./target/release/openlab-local-agent validate-plan < examples/aws-hypothetical-plan.json

The checked-in rust-toolchain.toml pins Rust 1.100.1, verified in CI; Cargo.lock pins registry releases and checksums. The examples are synthetic **declarations**, not provider requests, real account IDs, billing records or credentials. The program accepts JSON through standard input only, up to 64 KiB; the shell redirection above is your explicit choice of a local example file. The executable itself does not accept paths, scan directories, read database files, inspect environment credentials, issue requests or invoke commands. Cargo build dependencies are fetched from the normal Rust registry; after acquiring the locked dependencies, cargo build --frozen --release uses the lockfile without network access. Running the built binary does not need a connection.

The status command identifies the prototype version, schema version, supported plan-kind labels and explicitly unavailable execution, network, scanning, vault and signed-update features. CLI success exits 0; usage/schema/scope errors exit 2 with a sanitized JSON message on stderr; I/O failures exit 1. Unknown command or additional argument values are not reflected. No error includes the raw JSON or serde error text.

## Schema v1

    {
      "schema_version": 1,
      "dry_run": true,
      "scope": {
        "mode": "local_only",
        "network": false,
        "cloud_mutations": false,
        "credential_access": false,
        "filesystem_access": false
      },
      "cost_assumption": "no_provider_request",
      "grants": ["billing_file_mapping", "inventory_review", "metrics_review", "local_report_export"],
      "operations": [
        {"kind":"billing_file_mapping","provider":"manual","layout":"normalized"},
        {"kind":"inventory_review","category":"compute"},
        {"kind":"metrics_review","metric_set":"cpu_ram_hours"},
        {"kind":"local_report_export","format":"json","destination":"stdout_only"}
      ]
    }

All fields are required, schema_version must equal 1 and dry_run must be exactly true. All four scope permission flags must be false. Typed serde structures deny unknown fields at every object level, with closed enum choices and bounded integers/booleans. No arbitrary identifiers, account numbers, paths, URLs, commands, scripts, keys, tokens, passwords, resource names or application data may be supplied. Duplicate JSON fields are rejected by the schema decoder. At most eight operation entries, no duplicated operation kinds. Grant labels must be unique and exactly match the requested operation kinds. Matching those labels is only a consistency check on self-declared intent: it does **not** validate actual authorization or create a grant.

Local-only mode cost_assumption=no_provider_request and permitted declarative operations:

| Kind | Allowed additional fields | Meaning of a plan, not a performed action |
| --- | --- | --- |
| billing_file_mapping | provider: manual / aws_export / azure_export / google_cloud_export / other_export; layout: normalized / long / wide | Discuss future mapping of an explicitly user-provided CSV |
| inventory_review | category: compute / storage / database / network / other | Discuss future review of user-provided inventory information |
| metrics_review | metric_set: cpu_ram_hours / cost_usage | Discuss future review of supplied metrics |
| local_report_export | format: json / csv; destination: stdout_only | Describe a possible future local stdout report, not an actual billing report or file write |

These labels do not invoke the existing Python/JavaScript features. The only output is validation metadata. No provider request here means no provider request charge from this executable; it is not a claim that local development, hardware or other services are free.

### Hypothetical AWS billing-only plan

    {
      "schema_version":1,
      "dry_run":true,
      "scope":{"mode":"hypothetical_aws_billing_only","network":false,"cloud_mutations":false,
               "credential_access":false,"filesystem_access":false},
      "cost_assumption":"provider_fees_unknown",
      "grants":["aws_billing_review"],
      "operations":[{"kind":"aws_billing_review","max_pages":1,"fee_acknowledged":true}]
    }

This scope requires exactly one aws_billing_review entry and its exact corresponding grant label. max_pages integer 1–5 and fee_acknowledged=true are mandatory. AWS Cost Explorer can charge per request/page, as described in the [official pricing](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/) and [API documentation](https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_GetCostAndUsage.html). The plan records **unknown possible provider fees if a separate future tool were explicitly authorized and actually used**. It is not a price quote, fee permission for this agent, account connection or execution. Network and credential flags remain false. No live request, provider charge or data retrieval occurs.

Unknown operations, write/delete/stop/start/migrate/shell actions, unsupported modes, permissive scope flags, missing/duplicate/extra grant labels, invalid pages or fee acknowledgment and claimed free provider costs fail validation.

## Output and limitations

Successful report contains kind=openlab_dry_run_plan_validation, schema_version, valid/dry_run, scope_mode, cost_assumption, operation_count, allowlisted operation_kinds, matched_grant_labels and declarative_operations (only fixed enum choices/bounded flags), execution_status=not_executed, provider_requests_sent=0, filesystem_paths_accessed=0, credentials_accessed=false, cloud_mutations_performed=0, authorization_verified=false and possible future fees indicator. It does not create an approval token or trust boundary. Invalid JSON/fields are never echoed, and no data is persisted by the prototype.

Do not use this program as an authorization service, security sandbox, credential vault, command filter or proof that an arbitrary plan is safe. Anyone can write a plan with self-declared labels; trusted authorization, scoped provider identities, actual executed-operation enforcement, redacted audit logs, credential isolation, encrypted vault, signed update mechanism, independent security validation and an explicit execution approval workflow would be separate future engineering. No such capability is enabled.

## Verification

Run cargo fmt --all --check, cargo test --locked, cargo clippy --locked --all-targets -- -D warnings, cargo build --locked --release. CI fetches public crates once, then runs tests/build with locked/offline dependency resolution. The unit tests validate positive local/hypothetical plans, explicit scope/version/dry run, operation and grant constraints, unknown fields, unsupported/malicious actions, fee assumptions, page cap, malformed/duplicate JSON and input limits. Integration tests launch only the just-built binary, feed synthetic stdin, check its version/status, valid plan output, rejection of commands/paths/secrets without echo and exact input cap; they do not call a provider or run user commands.

Direct dependencies are only [Serde](https://docs.rs/serde/latest/serde/) and [serde_json](https://docs.rs/serde_json/latest/serde_json/) for typed JSON plus their locked transitive dependencies; Cargo.lock captures exact registry versions/checksums. The resolved dependency tree contains no provider/HTTP SDK: serde derive/proc-macro support, JSON scanning/number formatting (including serde_json's upstream [zmij](https://docs.rs/zmij/1.0.23/zmij/) dependency), and their support crates. This dependency review is not an independent vulnerability audit. Local code forbids unsafe Rust, which is not a guarantee about dependency internals or security. Current CI binary (Linux runner artifact) is QA evidence, not a signed production distribution and not a cross-platform release.
