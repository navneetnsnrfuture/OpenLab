# Local PostgreSQL metadata inspector (experimental)

A separate optional command for a **trusted local** PostgreSQL 15–19 instance.
It is not a web service, remotely accessible connector, Supabase integration,
production database audit or credential manager. Do not use a port forward,
proxy or tunnel to a remote database. PostgreSQL's server identity is not
cryptographically verified by this CLI. TLS and GSS encryption are disabled:
only use a trusted machine and direct loopback server. SCRAM-SHA-256 authentication
is required. Do not use real credentials in examples, screenshots or GitHub.

Install into an isolated Python 3.12 virtual environment:

```sh
python -m pip install --only-binary=:all: -r tools/postgres-requirements.txt
python -m tools.postgres_inspect --database localdb --role inspection_reader --schema app_metadata --port 5432
```

Configure a local libpq password file yourself (on POSIX, permissions 0600),
using your scoped account. The default password-file mechanism or an explicit
PGPASSFILE path is supported; password CLI arguments, DSNs, PGPASSWORD, service
files and other PG environment overrides are not accepted. The tool does not
read or log password-file contents. No database provisioning or grants are
performed. A DBA must independently create a least-privilege role with no
memberships, no elevated role flags, no database/schema ownership/creation
privileges, no write-like grants in the selected schema, and only the
intended table-level SELECT grants plus schema USAGE. SELECT grants technically
permit row reads by that role; this CLI only queries catalog metadata, so the role
itself still requires careful scoping. The validation is not a cluster-wide
privilege audit, nor a barrier against a malicious or compromised local server.
No automatic role setup or modification is performed.

The fixed PostgreSQL endpoint is 127.0.0.1 (host and hostaddr); the bounded port
and simple database/role/schema identifiers are explicit. The connection
requests 3-second connect, 4-second statement, 1-second lock, and 5-second
idle-in-transaction timeouts. A read-only REPEATABLE READ transaction and
pg_catalog search path are requested; effective transaction mode, statement and
lock timeouts, user and address are checked. Each metadata query has fixed SQL
and parameterized schema/OID filters. No arbitrary user SQL, table data, default
expressions, comments, function bodies or index predicates are fetched. Ordinary
tables with table-level SELECT access are included; partitioned parent tables,
views, materialized views, foreign tables and system/public schemas are omitted.
FK references to excluded tables are omitted. Index expression keys are marked,
not deparsed. Maximum 100 tables, 5,000 rows per metadata category and 1 MiB
JSON output; limit errors fail closed, not partial success. Output can contain
sensitive schema names: keep it local and handle it as private.

Synthetic isolated PostgreSQL service tests prove scoped metadata retrieval,
exclusions, read-only transaction and denied writes, rejected elevated/member/
unprivileged/writable roles, rejected unsafe identifiers and environment
overrides, and actual CLI execution. No existing database or remote/cloud
credentials are used.

References:
- https://www.postgresql.org/docs/current/libpq-connect.html
- https://www.postgresql.org/docs/current/libpq-envars.html
- https://www.postgresql.org/docs/current/libpq-pgpass.html
- https://www.postgresql.org/docs/current/catalog-pg-index.html
- https://www.postgresql.org/docs/current/role-membership.html
- https://www.psycopg.org/psycopg3/docs/basic/transactions.html
