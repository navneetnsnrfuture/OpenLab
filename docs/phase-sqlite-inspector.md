# OpenLab — local trusted SQLite snapshot inspector

**Implemented scope:** metadata and optional bounded row preview of an explicitly supplied, trusted, standalone, offline SQLite snapshot. This is a local Python CLI, not a web upload feature, live database manager, arbitrary SQL console, backup/migration utility, remote connector, security audit or hostile-file sandbox.

## Before running

- Use only an operator-authorized SQLite file whose origin you trust, copied/exported as a clean standalone snapshot by your existing trusted database tools. The database must be closed/offline and unchanged throughout inspection. Do not point this utility at an active application database, untrusted/downloaded file, shared/moving path or production database.
- Do not copy an active database's main file alone while a WAL or journal may contain data. Create and verify a trusted snapshot yourself; the inspector does not make backups, checkpoint, recover journals, perform integrity checks or synchronize anything.
- This conservative subset rejects SQLite WAL-format headers even if no sidecar remains, and rejects any sibling path ending -wal, -shm or -journal (including dangling symlinks). Use a trusted standalone snapshot in SQLite's rollback-file format. No live WAL/journal handling is offered.
- Use a real regular local file on POSIX with O_NOFOLLOW, no symlink in the file or any path ancestor, no parent-directory traversal. Native Windows is not supported by this prototype; CI verifies Linux. On other POSIX systems, support is not separately verified. Do not use adversarial filesystems or assume the path checks are race-proof isolation.
- Python 3.12 is tested, with sqlite3 runtime ≥3.37 and connection resource limits. No third-party Python dependencies or cloud credentials.

## Run

From repository root:

    python -m tools.sqlite_inspect --db /real/local/trusted-snapshot.sqlite --trusted-offline-snapshot

The required flag confirms the operator's intended trust/offline assumption; it does not prove origin, snapshot consistency, current database state or authorization.

To restrict metadata collection to one exact ordinary table (table names are case-sensitive for selection):

    python -m tools.sqlite_inspect --db /real/local/trusted-snapshot.sqlite --trusted-offline-snapshot --table example_table

By default, **no row values** are returned. To deliberately inspect values from one selected ordinary table, only after reviewing that data's sensitivity:

    python -m tools.sqlite_inspect --db /real/local/trusted-snapshot.sqlite --trusted-offline-snapshot --table example_table --include-row-values --limit 5

Limit is an integer 1–25 (default 10); explicit table selection and row opt-in are required. Preview has unspecified row order, no total count or sorting and may show sensitive content. Blobs, large text (>256 UTF-8 bytes), and non-finite values are omitted rather than copied. Integer/finite-real values use typed strings to avoid precision loss in downstream JS. Generated virtual/stored and hidden columns are skipped. Only ordinary columns are previewed. No SQL can be provided. Review any output before sharing; the program does not upload or transmit files or reports. Redirect stdout deliberately to a private local destination only if needed.

## Metadata and safety limits

The compact JSON report includes kind, SQLite runtime, snapshot size, ordinary and inspected table counts, excluded-object counts, protection flags, tables, optional preview and explicit limitations.

For ordinary main-schema tables only:
- names, column counts, WITHOUT ROWID and STRICT flags;
- column identifiers, declared type and type-affinity hint, raw not-null/primary-key position indicators, generated/hidden-column kind and whether a default exists (never default expression text). STRICT ANY has its own hint. Flags do not prove constraints, effective nullability or schema validity;
- visible index names, uniqueness, origin, partial indicator and indexed column/rowid/expression markers, direction and collation metadata (no expression SQL or index contents);
- visible foreign-key field/action metadata. Referenced target names/columns are omitted if the exact target name is not in the ordinary-table allowlist. The report doesn't verify FK integrity, trigger effects or target data.

No raw CREATE SQL, default values, CHECK/trigger expressions, actual rows by default, sqlite internal-table contents, view queries or virtual/shadow-table contents. Schema names, declared types and index/FK metadata may themselves be sensitive; treat report as private. Excluded object counts are informational only, not a vulnerability score.

Implementation boundaries:
- file size ≤64 MiB, valid SQLite magic/header/page layout, reject WAL-format header, reject explicit sidecar names, regular-file and ancestor symlink checks, read-only descriptor validation and before/after identity/size/mtime/ctime checks;
- percent-encoded file URI with mode=ro and immutable=1, appropriate only for a snapshot that will not change; query_only=ON and trusted_schema=OFF verified; extension loading disabled; SQLite defensive/DQS/trigger controls applied where supported; memory temp store, disabled memory mapping, reduced SQLite limits;
- SQLite authorizer default-deny, only one exact fixed metadata PRAGMA or selected ordinary-column SELECT authorized at a time, no functions, attach, schema-originated statements, arbitrary PRAGMA or writes; statement caching disabled so a previously authorized prepared statement cannot silently bypass the next authorization. SQLite's empty-column table-reference callback is permitted only for the exact active ordinary table (no named column extraction); named columns stay allowlisted;
- cap 500 schema objects, 100 ordinary tables, 128 columns per table, 64 indexes per table, 128 FK rows/index columns per table/index, 5000 cumulative metadata rows, 1 MiB output. Fixed metadata queries use controlled identifier quoting and exact allowlists; selected preview uses parameterized row limit and no arbitrary clauses;
- progress callback about every 1000 SQLite VM instructions; five-second cooperative deadline and at most 5000 callbacks, plus checks between statements. This is not a hard CPU/OS memory/wall-clock sandbox and cannot guarantee interruption during arbitrary I/O or parser bugs.

The program fails with generic messages if a cap, format, control or validation check fails; it does not output a partial report. Errors do not echo paths, names, SQL, row contents or internal SQLite exceptions. CLI exit 0 on a report, 2 on validation/inspection failure.

SQLite official references: [URI/open flags and immutable mode](https://www.sqlite.org/uri.html), [PRAGMA reference](https://www.sqlite.org/pragma.html), [security guidance and limits](https://www.sqlite.org/security.html) and [Python sqlite3 authorizer/progress/limit APIs](https://docs.python.org/3/library/sqlite3.html). Those controls reduce exposure but cannot make malicious database files safe. This is deliberately restricted to trusted snapshots, not a claim that SQLite or OpenLab is unhackable.

## Tests

    python -m unittest discover -s tools/tests -v

Synthetic fixtures cover ordinary tables, real FTS5 virtual/shadow tables, views, unusual quoted identifiers, expression/partial indexes, generated columns, FK metadata, sensitive row/default omission, explicit bounded preview, write/attach/unauthorized-query rejection including statement-cache boundary, independent immutable/query-only verification, progress interruption, symlinks/sidecars, WAL-mode header, oversized/invalid files, percent-encoded path characters, snapshot-change recheck and actual CLI errors/results. Fixture writes occur only inside disposable synthetic test databases. CI is independent and stdlib-only; no production or external database connection.

Future remote database connections, secure credential handling, execution authorization, database query plans or migrations require separate implementation, user authorization, provider-specific isolation, and independent security review. Nothing here activates those capabilities.
