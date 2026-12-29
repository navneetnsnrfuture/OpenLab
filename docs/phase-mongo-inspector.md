# Local MongoDB metadata inspector (experimental)

A separate optional Python CLI for a trusted, direct-loopback self-managed
MongoDB Community instance. Tests target MongoDB Community 8.0. No Atlas,
Cloud, remote, cluster/SRV discovery, port forwarding, web credential UI,
arbitrary query or provisioning is supported.

Install into an isolated Python 3.12 environment:

    python -m pip install --only-binary=:all: -r tools/mongo-requirements.txt
    python -m tools.mongo_inspect --database localdb --user inspection_reader --password-file /home/you/private-mongo-password --port 27017

A DBA must separately configure a dedicated account authenticated on the
selected database using SCRAM-SHA-256 with only the built-in read role scoped
to that database. The inspector checks authenticated users and roles via
connectionStatus with showPrivileges false. Additional roles, readWrite,
dbAdmin, different databases or other identities fail closed; this is not a
complete privilege audit. The built-in read role can read documents but this
tool does not. The inspector never creates users, roles, collections or indexes.

Use an explicit regular owner-only POSIX password file (0600 or 0400, one UTF-8
password line, maximum 4096 bytes). It rejects symlinks, noncanonical/relative
paths, incorrect permissions/ownership, and MONGO/PYMONGO environment overrides.
Never pass credentials through a URL, CLI argument value, chat, web UI or Git.
The password-file path is not echoed in errors. Fixed 127.0.0.1 TCP endpoint,
explicit bounded port, PyMongo directConnection enabled, SCRAM-SHA-256 auth,
no retries or URI, no TLS. Server identity is not independently authenticated
by the CLI. Do not use a forwarded port, remote server, or untrusted machine.

Fixed application commands are connectionStatus, listCollections (nameOnly,
ordinary collection filter, authorizedCollections), and listIndexes (metadata).
The driver performs normal handshake/authentication/session cleanup. MongoDB's
listIndexes response can contain raw options and partial-filter definitions;
these are never printed or copied to report. Only collection names, index names
and ordered key field names/kinds are emitted; unknown kinds are marked other.
No documents, find, aggregate, mapReduce, count, statistics or raw schema,
validators, pipelines, index options or expressions are requested/exported
(except options necessarily returned by listIndexes and discarded). System
collections, views and time-series collections are excluded. Report cannot
establish actual document structure, index performance, or database permissions
beyond the checked identity and role.

Bounds: 100 ordinary collections, 64 indexes each, 1000 total indexes, 32
key fields each, names <=512 UTF-8 bytes, serialized report <=1 MiB. The
inspector refuses incomplete or over-limit cursor batches instead of requesting
getMore. Read timeouts are bounded, including 15-second client-side review
deadline. Reports are independent metadata samples, not a transactionally
consistent or production-grade audit. Keep metadata private; never upload real
credentials or schema reports to this public repository.

Synthetic isolated MongoDB tests verify ordinary collection and index metadata,
view/time-series/filter/validator/document exclusion, real application command
allowlist, role denial, actual write/cross-database denial (fixture only),
collection limit, secure password-file checks and actual CLI. No existing
databases, real accounts or cloud credentials accessed.

Official references:
- https://www.mongodb.com/docs/manual/reference/command/connectionstatus/
- https://www.mongodb.com/docs/manual/reference/command/listcollections/
- https://www.mongodb.com/docs/manual/reference/command/listindexes/
- https://www.mongodb.com/docs/manual/reference/built-in-roles/
- https://www.mongodb.com/docs/languages/python/pymongo-driver/current/connect/connection-options/csot/
