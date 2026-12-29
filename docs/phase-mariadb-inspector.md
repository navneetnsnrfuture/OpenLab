# Local MariaDB metadata inspector (experimental)

A separate optional CLI for a trusted local POSIX MariaDB installation. Intended
server range 10.11–12.x; synthetic CI targets MariaDB 11.8. MySQL is not supported
or verified. No cloud account, remote database, port forwarding, proxy, web
credential UI, DSN, arbitrary SQL or provisioning is supported.

Install into an isolated Python 3.12 virtual environment:

    python -m pip install --only-binary=:all: -r tools/mariadb-requirements.txt
    python -m tools.mariadb_inspect --database localdb --user inspection_reader --password-file /home/you/private-mariadb-password --port 3306

Create your own owner-only regular password file (mode 0600 or 0400, one UTF-8
password line, max 4096 bytes). Do not pass a password on the command line,
in environment variables, chat, Git or browser. The tool rejects symlinks,
nonregular files, wrong ownership/permissions, relative/noncanonical paths, and
MYSQL/MARIADB environment overrides; it never logs the file or password.
Use a trusted direct loopback host only. TLS is disabled; server identity is
not independently authenticated by the CLI. Do not use a forwarded or remote
server, or a machine with untrusted local processes.

Ask a DBA to separately create a dedicated exact account at 127.0.0.1 using
MariaDB native password authentication and individual table-level SELECT grants
in the selected database. The strict parser accepts only USAGE with native
password authentication and explicit SELECT grants to the same exact account
for the selected database. No global/schema-wide/wildcard/column/role grants,
grant option, other database grants or active roles; PUBLIC grants must be
absent (or empty USAGE). It never provisions accounts or alters grants.
SHOW GRANTS can contain a password hash; it is evaluated only in process,
never echoed or included in reports. SELECT grants technically permit row
reads by the account; this tool does not read application rows. This is
not a general privilege audit and assumes a trustworthy local server.

After grant checks, the tool explicitly configures and verifies read-only
transaction controls, statement/lock timeouts and fixed credential/session
identity. Socket timeouts are also configured. Only fixed parameterized
information_schema queries retrieve metadata. Only ordinary explicitly granted
InnoDB tables are included. Views, other engines, system/versioned tables,
out-of-scope foreign keys, application rows, SQL expressions, defaults, raw
column definitions, comments and cardinalities are excluded. A bound of 100
tables, 5,000 rows per category and 1 MiB report applies; cap violations fail
closed. Report metadata can itself be sensitive; keep it local. DDL and
privilege changes by other actors are outside this prototype's control.

Synthetic disposable MariaDB verifies actual metadata, role boundaries, PUBLIC
grant rejection, read-only transaction controls, role write denial, input/
password-file policy, and actual CLI. No existing databases or user credentials.

Official references:
- https://mariadb.com/docs/server/reference/sql-statements/administrative-sql-statements/show/show-grants
- https://mariadb.com/docs/server/reference/sql-statements/transactions/start-transaction
- https://mariadb.com/docs/server/security/user-account-management/roles/system-users-roles-and-privileges
- https://mariadb.com/docs/server/reference/system-tables/information-schema/information-schema-tables
- https://pymysql.readthedocs.io/en/latest/modules/connections.html
