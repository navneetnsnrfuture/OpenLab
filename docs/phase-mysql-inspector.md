# Local MySQL Community 8.4 metadata inspector (experimental)

Separate optional CLI for a trusted local POSIX MySQL Community 8.4 instance.
Tested against an isolated MySQL Community 8.4 service, not MariaDB or a cloud
provider. No remote connection, URI/DSN, port forwarding, tunnel, web credential
UI, automatic grants, arbitrary query or deployment is supported.

Install in an isolated Python 3.12 virtual environment:

    python -m pip install --only-binary=:all: -r tools/mysql-requirements.txt
    python -m tools.mysql_inspect --database localdb --user inspection_reader --password-file /home/you/private-mysql-password --ca-file /home/you/trusted-local-ca.pem --port 3306

A local DBA must independently configure MySQL TLS with a certificate signed
by the supplied trusted CA and an IP address SAN for 127.0.0.1. The server
should enforce secure transport. Use the supported default caching_sha2_password
account authentication over TLS; no deprecated native-password workaround or
automatic public-key retrieval is required. Obtain the CA certificate through
a trusted local channel; do not supply the server or CA private key. Python
TLS requires a valid chain to only the supplied CA and verifies the loopback IP
identity, using TLS 1.2 or newer. No plaintext fallback or skip-verification.
These controls are limited to a direct trusted local connection, not remote TLS
support; never use a forwarded port, proxy or tunnel.

The password file must contain one UTF-8 password line (max 4096 bytes).
The CA PEM file may contain only trusted public certificates (max 65536 bytes).
Both files must be regular canonical absolute POSIX files owned by the operator
with mode 0600 or 0400. Symlinks, relative paths, invalid ownership/permissions,
and MYSQL/MARIADB/SSL_CERT/SSLKEYLOGFILE environment overrides are rejected.
Do not include passwords/private keys in command-line arguments, environment
variables, browsers, chat or Git. Credential paths and server errors are redacted.

Ask a DBA to configure a dedicated exact account at 127.0.0.1 using direct
per-table SELECT grants only in the chosen database. The strict SHOW GRANTS
parser accepts exactly USAGE and individual SELECT grants, rejects broader
schema/global/column/write/role/grant-option/other-database grants, and requires
no active or global mandatory roles. SELECT privileges technically permit row
reads by the account; this tool never does. This restriction is a narrow grant
profile, not a complete security or privilege audit. No grants are changed.

Read-only session controls, MySQL protocol active/read-only transaction flags,
TLS cipher and timeouts are verified. Fixed parameterized INFORMATION_SCHEMA
queries inspect only ordinary explicitly granted InnoDB tables; views, other
engines, out-of-scope foreign keys, application rows, comments, raw defaults,
expressions and cardinalities are not fetched. Functional index components and
generated columns are marked without exposing SQL expressions. Limits: 100
tables, 5000 records per metadata category and 1 MiB report. Limits fail closed,
not partial success. Metadata can itself be sensitive and is not a full schema
or production audit. No real databases or user credentials accessed in tests.
Synthetic CI tests verify actual TLS certificate chain and hostname, wrong CA
and hostname rejection, scope/mandatory role rejection, read-only transaction
and role write denial, ordinary table metadata, expression exclusion, input/
path checks and actual CLI.

Official references:
- https://dev.mysql.com/doc/refman/8.4/en/caching-sha2-pluggable-authentication.html
- https://dev.mysql.com/doc/refman/8.4/en/show-grants.html
- https://dev.mysql.com/doc/refman/8.4/en/roles.html
- https://dev.mysql.com/doc/refman/8.4/en/commit.html
- https://dev.mysql.com/doc/refman/8.4/en/information-schema-statistics-table.html
- https://dev.mysql.com/doc/dev/mysql-server/8.4.13/mysql__com_8h_source.html
- https://github.com/PyMySQL/PyMySQL/blob/v1.2.4/pymysql/connections.py
