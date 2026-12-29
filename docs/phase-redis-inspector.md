# Local Redis aggregate inspector (experimental)

Optional local CLI for a trusted, single-node direct-loopback Redis Open Source
server. Synthetic tests target Redis 8.4. No cloud/remote server, URL/DSN,
forwarded port, cluster/sentinel discovery, web UI or credential manager.
Install with Python 3.12 in an isolated virtual environment:

    python -m pip install --only-binary=:all: -r tools/redis-requirements.txt
    python -m tools.redis_inspect --user inspection_reader --password-file /home/you/private-redis-password --port 6379

Create an owner-only regular password file (POSIX mode 0600 or 0400, one UTF-8
password line, max 4096 bytes). The CLI rejects noncanonical paths, symlinks,
wrong permissions/ownership, default ACL user and REDIS environment overrides.
The password is not accepted via command line, URI, chat or Git; errors are
redacted. The only endpoint is 127.0.0.1 on an explicit bounded port. TLS is not
used; the server's identity is not cryptographically verified. Do not use
a forwarded port, remote server or untrusted local machine.

Ask your Redis administrator to separately configure a dedicated ACL account
with no key patterns/channels, no administrative/write/data commands, and
permission only for PING, ACL WHOAMI and INFO (INFO can expose other sections
to that account on servers where subargument ACL filtering is unavailable).
This CLI never configures ACLs or probes writes. Redis-py RESP2 sends AUTH
for the named account, suppresses driver metadata, and the tool's fixed
commands are PING, ACL WHOAMI, INFO memory, INFO stats, INFO keyspace. WHOAMI
confirms account identity only; it does not establish least privilege. The
administrator must independently verify the account ACL. No SCAN/KEYS/GET,
ACL GETUSER, CONFIG, arbitrary commands, key names or values are requested.

The report contains server-wide observed numeric aggregates, not per-user or
tenant-specific metrics: used/peak/RSS memory, configured maxmemory, cumulative
hits/misses/evictions/expirations/commands/connections, and aggregate reported
keyspace counts. Missing numeric fields are null. Zero maxmemory means no
explicit Redis maxmemory threshold, not unlimited RAM; the report cannot
establish memory capacity or active workloads. Stats can reset or wrap.
Sections are sampled separately and may not describe a consistent instant.
Only numeric allowlisted fields are emitted. Each received INFO response is
bounded to 64 KiB and 512 lines before parsing, keyspace to 128 reported DB
entries and output to 8 KiB. This is not a memory sandbox for an untrusted
server or a security audit. No raw INFO response is exported.

Synthetic isolated Redis tests confirm actual aggregates and key privacy,
ACL denial of writes/key reads/scan/config/credential introspection
(the test only on disposable fixture), no unexpected denied client commands,
wrong credentials/role denial, numeric/malformed/oversize input limits and
actual CLI execution. No real credentials or user Redis servers accessed.

Official references:
- https://redis.io/docs/latest/commands/info/
- https://redis.io/docs/latest/commands/acl-whoami/
- https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/
- https://redis.io/docs/latest/develop/reference/eviction/
- https://redis.readthedocs.io/en/stable/_modules/redis/connection.html
