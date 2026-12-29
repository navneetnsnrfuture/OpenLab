# Local ClickHouse metadata inspector (experimental)

Optional Python 3.12 standard-library CLI, no optional client dependency. Tested
local ClickHouse 25.8 only. No cloud service, remote endpoint, tunnel, arbitrary
SQL, dashboard credential UI, migration or deployment.

    python -m tools.clickhouse_inspect --database localdb --user inspection_reader --password-file /home/you/private-ch-password --ca-file /home/you/trusted-local-ca.pem --port 8443

DBA must independently configure a trusted loopback HTTPS server with certificate
IP SAN 127.0.0.1 signed by supplied CA, and a dedicated user limited to explicit
SHOW TABLES and SHOW COLUMNS on the selected database only. No application
SELECT permission, broader grants, active/assigned roles or write/admin
permissions. Define readonly=1 immutable and exact bounded user settings:
max_execution_time=4, timeout_before_checking_execution_speed=0,
max_result_rows=5001, max_result_bytes=1048576, max_memory_usage=134217728,
max_threads=1, result_overflow_mode='throw', timeout_overflow_mode='throw'.
This CLI checks identity, effective settings, enabled roles and narrow direct
SHOW GRANTS profile; it is not a comprehensive permission/setting-constraint
audit. The DBA must verify immutable read-only profile and server-wide access
controls. No account or grant setup is performed.

Owner-only canonical POSIX password and public CA files (0600/0400) required;
no symlinks, no command-line password values, no environment overrides, no
credential URL or web UI. Only the supplied CA is trusted; certificate chain
and loopback IP identity checked with TLS 1.2+ required, no plaintext fallback,
no redirect/proxy/SRV discovery. No real credentials or databases used in tests.

Application queries are fixed HTTPS POST only: identity/settings, SHOW ENABLED
ROLES, SHOW GRANTS, typed-database-filtered system.tables and system.columns
queries. No application row reads, records, samples or arbitrary SQL. Ordinary
local MergeTree family, Memory and local Log engines only; external/distributed/
view engines excluded. Column name, coarse type family and default/key flags,
not raw defaults, definitions, enum labels, engine parameters, expressions or
row statistics. 100 tables/5000 columns and 1 MiB response/output cap; fail
closed, not partial success. Server and socket time limits are safeguards,
not a hard isolation sandbox. Metadata remains sensitive and should stay local.

Synthetic tests verify real TLS identity and wrong CA/hostname rejection,
metadata scope, read-only role denial, cross-database and data reads denied,
and actual CLI. No user cloud/database credentials accessed.

Official references:
- https://clickhouse.com/docs/reference/system-tables/tables
- https://clickhouse.com/docs/reference/statements/show
- https://clickhouse.com/docs/reference/statements/grant
- https://clickhouse.com/docs/concepts/features/configuration/settings/permissions-for-queries
- https://clickhouse.com/docs/concepts/features/connect-to-clickhouse/protocols/http
