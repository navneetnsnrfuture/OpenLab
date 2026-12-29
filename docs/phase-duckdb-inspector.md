# Local DuckDB trusted snapshot metadata inspector (experimental)

Optional standalone CLI for an operator-owned, trusted, closed DuckDB database
snapshot on POSIX. Exact tested Python package DuckDB 2.0.1. Not a hostile-file
sandbox, remote database connector, production database audit or web uploader.
Never use an untrusted downloaded database, live database, encrypted database
requiring secrets, external file or URL. Create your own trusted standalone
snapshot with the source database fully closed/checkpointed; no automatic
backup, copy, WAL replay or mutation is attempted.

    python -m pip install --only-binary=:all: -r tools/duckdb-requirements.txt
    python -m tools.duckdb_inspect --db /absolute/path/trusted.duckdb --trusted-offline-snapshot

The explicit file must be canonical absolute, locally owned, regular, without
symlinks or hardlinks, at most 64 MiB and have a DuckDB header. Known adjacent
WAL/temp/journal sidecars are rejected including dangling symlinks. The inspector
holds a no-follow file descriptor and rechecks device/inode/size/timestamps/
mode/link count and path before/during/after the database review. This is a
cooperative offline fingerprint check, not a race-proof barrier against hostile
processes or adversarial data. Keep the file isolated and unchanged.

DuckDB opens the exact file read-only and fixes security/resource settings:
external access disabled; DuckDB 2.0.1 internally allowlists the opened snapshot,
its exact WAL/recovery/checkpoint names and its own temporary directory. The CLI
checks that these are the only allowlisted locations, rejects every such adjacent
sidecar, and sets zero temp spill bytes; no additional paths/directories are allowed.
 extension autoload and
autoinstall disabled, unsigned/community/mismatched extension loading forbidden,
extension repositories disabled, persistent/unredacted secrets disabled, 1
thread, 128 MiB DuckDB-managed memory limit, zero allowed spill/temp bytes,
4-second query limit, and locked configuration. The effective settings and
single read-only DuckDB database are checked before trusting catalog results.
The memory/timeout settings are engine limits, not an OS memory or execution
sandbox. The tool has no arbitrary SQL argument and no attachment, network,
external scan, document/row query or function execution interface.

Only fixed parameterized, system-qualified DuckDB catalog functions retrieve
ordinary persisted base tables, column name/ordinal/nullability/generated flag
and safe coarse type family, plus explicit secondary index names/unique flags
and table primary-key presence. Views, user macros, system/internal and temp
objects, actual row values, raw type expressions (including ENUM labels),
defaults, SQL definitions, index expressions and comments are not exported.
This is not a complete schema or index specification. Limits: 100 tables,
5000 metadata entries per category, names up to 512 UTF-8 bytes, report 1 MiB;
fail closed, not partial success. Report may contain private schema names;
keep it local.

Synthetic real DuckDB tests cover actual metadata, external view/macro
exclusion, read-only write denial and external file/attachment/loading/config
denial (fixture only), path/sidecar/link/size/change rejection, output and actual
table bounds, and CLI execution. No existing user database or credentials used.

Official references:
- https://duckdb.org/docs/2.0/operations_manual/securing_duckdb/overview
- https://duckdb.org/docs/2.0/operations_manual/securing_duckdb/securing_extensions
- https://duckdb.org/docs/2.0/configuration/overview
- https://duckdb.org/docs/2.0/sql/meta/duckdb_table_functions
- https://duckdb.org/docs/current/internals/storage
