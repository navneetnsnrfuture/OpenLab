"""Read-only local SQLite inspector for operator-confirmed trusted offline snapshots.

No upload, provider connection, arbitrary SQL, file discovery, backup or mutation.
This is deliberately not a hostile-database sandbox. See docs before use.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import sqlite3
import stat
import sys
import time
from typing import Any

MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_SCHEMA_OBJECTS = 500
MAX_METADATA_ROWS = 5000
MAX_TABLES = 100
MAX_COLUMNS = 128
MAX_INDEXES = 64
MAX_FOREIGN_KEYS = 128
MAX_IDENTIFIER_BYTES = 256
MAX_PREVIEW_ROWS = 25
MAX_PREVIEW_TEXT_BYTES = 256
MAX_OUTPUT_BYTES = 1024 * 1024
TIME_LIMIT_SECONDS = 5.0
PROGRESS_INTERVAL = 1000
MAX_PROGRESS_CALLBACKS = 5000


class InspectionError(Exception):
    """Only fixed, sanitized messages created by this module."""


def _fingerprint(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _absolute_path(raw: str | Path) -> Path:
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise InspectionError("This inspector supports POSIX paths with O_NOFOLLOW only.")
    path = Path(raw)
    if ".." in path.parts:
        raise InspectionError("Use a direct snapshot path without parent-directory traversal.")
    if not path.is_absolute():
        path = Path.cwd() / path
    if path.anchor != "/":
        raise InspectionError("Use a direct local POSIX snapshot path.")
    return path


def _path_stat(path: Path) -> os.stat_result:
    # Inspect only the supplied path and its ancestors; no directory listing/scanning.
    for parent in reversed(path.parents):
        if not stat.S_ISDIR(os.lstat(parent).st_mode):
            raise InspectionError("Symlinked or non-directory path components are not accepted.")
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode):
        raise InspectionError("Snapshot must be a regular file, not a symlink or device.")
    if info.st_size < 100 or info.st_size > MAX_FILE_BYTES:
        raise InspectionError("Snapshot file size is outside the 100-byte to 64 MiB limit.")
    return info


def _reject_sidecars(path: Path) -> None:
    for suffix in ("-wal", "-shm", "-journal"):
        try:
            os.lstat(str(path) + suffix)
        except FileNotFoundError:
            continue
        raise InspectionError("SQLite WAL, SHM or journal sidecar detected. Use a separate trusted standalone snapshot.")


class _Snapshot:
    def __init__(self, raw: str | Path):
        self.path = _absolute_path(raw)
        self.fd: int | None = None
        self.identity: tuple[int, int, int, int, int] | None = None
        self.size = 0

    def __enter__(self):
        try:
            expected = _path_stat(self.path)
            _reject_sidecars(self.path)
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0)
            self.fd = os.open(self.path, flags)
            opened = os.fstat(self.fd)
            if not stat.S_ISREG(opened.st_mode) or _fingerprint(expected) != _fingerprint(opened):
                raise InspectionError("Snapshot identity changed before inspection.")
            self.identity = _fingerprint(opened)
            self.size = opened.st_size
            header = os.read(self.fd, 100)
            if len(header) != 100 or header[:16] != b"SQLite format 3\x00":
                raise InspectionError("Not a supported standalone SQLite database header.")
            # SQLite database read/write format versions 2 are WAL mode.
            # Reject even a checkpointed WAL-mode header to keep this subset unambiguous.
            if header[18:20] != b"\x01\x01":
                raise InspectionError("WAL-mode or unsupported SQLite header. Use a trusted rollback-format standalone snapshot.")
            page_size = int.from_bytes(header[16:18], "big")
            if page_size == 1:
                page_size = 65536
            if page_size < 512 or page_size > 65536 or page_size & (page_size - 1) or self.size % page_size:
                raise InspectionError("Unsupported or incomplete SQLite database page layout.")
            self.verify()
            return self
        except (OSError, ValueError, TypeError):
            self.close()
            raise InspectionError("Unable to open the supplied trusted snapshot safely.") from None
        except InspectionError:
            self.close()
            raise

    def verify(self) -> None:
        try:
            if self.fd is None or self.identity is None:
                raise InspectionError("Snapshot is not open.")
            _reject_sidecars(self.path)
            if _fingerprint(_path_stat(self.path)) != self.identity or _fingerprint(os.fstat(self.fd)) != self.identity:
                raise InspectionError("Snapshot identity or contents changed during inspection.")
        except (OSError, ValueError):
            raise InspectionError("Snapshot could not be rechecked.") from None

    def close(self) -> None:
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def __exit__(self, exc_type, exc, tb):
        self.close()


class _Budget:
    def __init__(self, seconds=TIME_LIMIT_SECONDS, max_callbacks=MAX_PROGRESS_CALLBACKS):
        self.deadline = time.monotonic() + seconds
        self.max_callbacks = max_callbacks
        self.callbacks = 0
        self.expired = False

    def check(self):
        if self.expired or time.monotonic() >= self.deadline:
            self.expired = True
            raise InspectionError("Inspection exceeded its bounded local work/time budget.")

    def progress(self) -> int:
        self.callbacks += 1
        if self.callbacks > self.max_callbacks or time.monotonic() >= self.deadline:
            self.expired = True
            return 1
        return 0


def _identifier(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise InspectionError("Unsupported or oversized schema identifier.")
    try:
        if len(value.encode("utf-8")) > MAX_IDENTIFIER_BYTES:
            raise InspectionError("Unsupported or oversized schema identifier.")
    except UnicodeError:
        raise InspectionError("Unsupported schema identifier encoding.") from None
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise InspectionError("Unsupported control character in schema identifier.")
    return value


def _optional_identifier(value: Any) -> str | None:
    return None if value is None else _identifier(value)


def _pragma_literal(value: str) -> str:
    return "'" + _identifier(value).replace("'", "''") + "'"


def _quoted_identifier(value: str) -> str:
    return '"' + _identifier(value).replace('"', '""') + '"'


def _schema_text(value: Any) -> str:
    if not isinstance(value, str) or len(value.encode("utf-8")) > MAX_IDENTIFIER_BYTES:
        raise InspectionError("Unsupported or oversized schema metadata.")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise InspectionError("Unsupported control character in schema metadata.")
    return value


def _affinity(declared: str) -> str:
    word = declared.upper()
    if "INT" in word:
        return "INTEGER"
    if any(part in word for part in ("CHAR", "CLOB", "TEXT")):
        return "TEXT"
    if "BLOB" in word or not word:
        return "BLOB"
    if any(part in word for part in ("REAL", "FLOA", "DOUB")):
        return "REAL"
    return "NUMERIC"


class _Policy:
    """Default deny. A private context enables one exact fixed metadata/preview statement."""
    def __init__(self):
        self.pragma: tuple[str, str | None] | None = None
        self.preview: tuple[str, frozenset[str]] | None = None

    def __call__(self, action, first, second, db, source):
        if source is not None:  # no trigger/view-originated authorization
            return sqlite3.SQLITE_DENY
        if self.pragma is not None:
            expected, argument = self.pragma
            if action == sqlite3.SQLITE_PRAGMA and first == expected and second == argument and db in ("main", None):
                return sqlite3.SQLITE_OK
        if self.preview is not None:
            table, columns = self.preview
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ and first == table:
                if db == "main" and second in columns:
                    return sqlite3.SQLITE_OK
                # SQLite may report a table-reference-only READ with an empty
                # column name (e.g. rowid-alias optimizations). This extracts no
                # named column. Allow only the exact active ordinary table.
                if second == "" and db in ("main", None):
                    return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY


def _configure(con: sqlite3.Connection) -> dict:
    # Fixed initialization statements only, before the caller can select a table.
    con.execute("PRAGMA query_only=ON")
    con.execute("PRAGMA trusted_schema=OFF")
    con.execute("PRAGMA temp_store=MEMORY")
    con.execute("PRAGMA mmap_size=0")
    con.execute("PRAGMA cache_size=-2048")
    if con.execute("PRAGMA query_only").fetchone() != (1,) or con.execute("PRAGMA trusted_schema").fetchone() != (0,):
        raise InspectionError("Required SQLite read-only/trusted-schema controls are unavailable.")
    if hasattr(con, "enable_load_extension"):
        try:
            con.enable_load_extension(False)
        except sqlite3.NotSupportedError:
            pass  # build has no extension-loading support
    defensive = False
    if hasattr(con, "setconfig"):
        for name, setting in (
            ("SQLITE_DBCONFIG_DEFENSIVE", True),
            ("SQLITE_DBCONFIG_TRUSTED_SCHEMA", False),
            ("SQLITE_DBCONFIG_ENABLE_LOAD_EXTENSION", False),
            ("SQLITE_DBCONFIG_ENABLE_TRIGGER", False),
            ("SQLITE_DBCONFIG_DQS_DML", False),
            ("SQLITE_DBCONFIG_DQS_DDL", False),
        ):
            flag = getattr(sqlite3, name, None)
            if flag is not None:
                con.setconfig(flag, setting)
                if con.getconfig(flag) != setting:
                    raise InspectionError("Required SQLite configuration could not be applied.")
                if name == "SQLITE_DBCONFIG_DEFENSIVE":
                    defensive = True
    limits = {
        "SQLITE_LIMIT_LENGTH": 1024 * 1024,
        "SQLITE_LIMIT_SQL_LENGTH": 65536,
        "SQLITE_LIMIT_COLUMN": 256,
        "SQLITE_LIMIT_EXPR_DEPTH": 100,
        "SQLITE_LIMIT_COMPOUND_SELECT": 4,
        "SQLITE_LIMIT_VDBE_OP": 50000,
        "SQLITE_LIMIT_FUNCTION_ARG": 16,
        "SQLITE_LIMIT_ATTACHED": 0,
        "SQLITE_LIMIT_VARIABLE_NUMBER": 10,
        "SQLITE_LIMIT_TRIGGER_DEPTH": 0,
        "SQLITE_LIMIT_WORKER_THREADS": 0,
        "SQLITE_LIMIT_SCHEMA": 1000,
        "SQLITE_LIMIT_PARSER_DEPTH": 100,
    }
    for name, limit in limits.items():
        key = getattr(sqlite3, name, None)
        if key is not None:
            con.setlimit(key, limit)
            if con.getlimit(key) > limit:
                raise InspectionError("Required SQLite resource limit could not be applied.")
    return {"uri_mode_ro": True, "immutable_snapshot": True, "query_only": True,
            "trusted_schema": False, "extension_loading_disabled": True,
            "defensive_config_available_and_enabled": defensive,
            "statement_cache_disabled": True, "authorizer_default_deny": True}


def _preview_cell(value: Any) -> dict:
    if value is None:
        return {"type": "null", "value": None}
    if isinstance(value, bytes):
        return {"type": "blob", "omitted": True, "size_bytes": len(value)}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "real", "value": repr(value)} if math.isfinite(value) else {"type": "real", "omitted": True}
    if isinstance(value, str):
        size = len(value.encode("utf-8"))
        return {"type": "text", "omitted": True, "size_bytes": size} if size > MAX_PREVIEW_TEXT_BYTES else {"type": "text", "value": value}
    raise InspectionError("Unsupported value in the optional preview.")


class _Reader:
    def __init__(self, snapshot: _Snapshot, *, budget: _Budget | None = None, progress_interval=PROGRESS_INTERVAL):
        self.snapshot = snapshot
        self.budget = budget or _Budget()
        self.progress_interval = progress_interval
        self.con: sqlite3.Connection | None = None
        self.policy = _Policy()
        self.protections: dict = {}
        self.tables: dict[str, dict] = {}
        self.index_names: set[str] = set()
        self.table_metadata: dict[str, dict] = {}
        self.metadata_rows = 0
        self.excluded = {"internal": 0, "view": 0, "virtual": 0, "shadow": 0, "other": 0}

    def __enter__(self):
        if sqlite3.sqlite_version_info < (3, 37, 0) or not hasattr(sqlite3.Connection, "setlimit"):
            raise InspectionError("Python sqlite3 with SQLite 3.37+ and connection limits is required.")
        self.snapshot.verify()
        self.budget.check()
        try:
            uri = self.snapshot.path.as_uri() + "?mode=ro&immutable=1"
            self.con = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=0.1, cached_statements=0)
            self.con.set_progress_handler(self.budget.progress, self.progress_interval)
            self.protections = _configure(self.con)
            self.con.set_authorizer(self.policy)
            self.snapshot.verify()
            self.budget.check()
            return self
        except (sqlite3.Error, MemoryError):
            self.close()
            if self.budget.expired:
                raise InspectionError("Inspection exceeded its bounded local work/time budget.") from None
            raise InspectionError("Snapshot could not be opened with the required SQLite protections.") from None
        except InspectionError:
            self.close()
            raise

    def close(self):
        if self.con is not None:
            self.con.close()
            self.con = None

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def _rows(self, statement, parameters, cap):
        self.budget.check()
        if self.con is None:
            raise InspectionError("Snapshot reader is closed.")
        try:
            cursor = self.con.execute(statement, parameters)
            try:
                rows = cursor.fetchmany(cap + 1)
            finally:
                cursor.close()
            if len(rows) > cap:
                raise InspectionError("Snapshot metadata exceeds the supported object or row limit.")
            self.budget.check()
            return rows
        except (sqlite3.Error, MemoryError):
            if self.budget.expired:
                raise InspectionError("Inspection exceeded its bounded local work/time budget.") from None
            raise InspectionError("Snapshot metadata or preview could not be safely read.") from None

    def _pragma(self, name, arg, cap):
        if name not in ("table_list", "table_xinfo", "index_list", "index_xinfo", "foreign_key_list"):
            raise InspectionError("Unsupported metadata operation.")
        if (name == "table_list") != (arg is None):
            raise InspectionError("Invalid metadata operation scope.")
        if name in ("table_xinfo", "index_list", "foreign_key_list") and arg not in self.tables:
            raise InspectionError("Metadata target is not in the ordinary-table allowlist.")
        if name == "index_xinfo" and arg not in self.index_names:
            raise InspectionError("Metadata target is not in the ordinary-table index allowlist.")
        statement = "PRAGMA main." + name + ("" if arg is None else "(" + _pragma_literal(arg) + ")")
        self.policy.pragma = (name, arg)
        try:
            rows = self._rows(statement, (), cap)
            self.metadata_rows += len(rows)
            if self.metadata_rows > MAX_METADATA_ROWS:
                raise InspectionError("Snapshot exceeds the overall metadata row limit.")
            return rows
        finally:
            self.policy.pragma = None

    def list_tables(self):
        self.tables = {}
        self.index_names.clear()
        self.table_metadata.clear()
        self.excluded = {"internal": 0, "view": 0, "virtual": 0, "shadow": 0, "other": 0}
        for schema, name, kind, ncol, wr, strict, *_ in self._pragma("table_list", None, MAX_SCHEMA_OBJECTS):
            if schema != "main":
                continue
            if name.lower().startswith("sqlite_"):
                self.excluded["internal"] += 1
            elif kind != "table":
                key = kind if kind in ("view", "virtual", "shadow") else "other"
                self.excluded[key] += 1
            else:
                name = _identifier(name)
                if ncol > MAX_COLUMNS or len(self.tables) >= MAX_TABLES:
                    raise InspectionError("Snapshot exceeds the supported table or column metadata limit.")
                self.tables[name] = {"name": name, "column_count": ncol, "without_rowid": bool(wr), "strict": bool(strict)}

    def metadata(self, table):
        if table not in self.tables:
            raise InspectionError("Selected table is not an ordinary visible table in this snapshot.")
        columns = []
        hidden_labels = {0: "ordinary", 1: "hidden", 2: "generated_virtual", 3: "generated_stored"}
        for cid, name, declared, notnull, default, pk, hidden in self._pragma("table_xinfo", table, MAX_COLUMNS):
            declared = _schema_text(declared)
            columns.append({"cid": cid, "name": _identifier(name), "declared_type": declared,
                            "type_affinity_hint": "ANY" if self.tables[table]["strict"] and declared.upper() == "ANY" else _affinity(declared), "not_null": bool(notnull),
                            "primary_key_position": pk, "default_present": default is not None,
                            "column_kind": hidden_labels.get(hidden, "unknown")})
        indexes = []
        for seq, name, unique, origin, partial in self._pragma("index_list", table, MAX_INDEXES):
            name = _identifier(name)
            self.index_names.add(name)
            parts = []
            for ordinal, cid, column, desc, coll, key in self._pragma("index_xinfo", name, MAX_COLUMNS):
                parts.append({"ordinal": ordinal, "cid": cid,
                              "column": _optional_identifier(column),
                              "kind": "expression" if cid == -2 else "rowid" if cid == -1 else "column",
                              "descending": bool(desc), "collation": _optional_identifier(coll),
                              "key_column": bool(key)})
            indexes.append({"sequence": seq, "name": name, "unique": bool(unique),
                            "origin": origin if origin in ("c", "u", "pk") else "unknown",
                            "partial": bool(partial), "columns": parts})
        fks = []
        actions = {"NO ACTION", "RESTRICT", "SET NULL", "SET DEFAULT", "CASCADE"}
        for fk_id, seq, target, source_col, target_col, on_update, on_delete, match in self._pragma("foreign_key_list", table, MAX_FOREIGN_KEYS):
            target = _identifier(target)
            in_scope = target in self.tables
            fks.append({"id": fk_id, "sequence": seq,
                        "referenced_table": target if in_scope else None,
                        "target_in_scope": in_scope, "from_column": _identifier(source_col),
                        "to_column": _optional_identifier(target_col) if in_scope else None,
                        "on_update": on_update if on_update in actions else "unknown",
                        "on_delete": on_delete if on_delete in actions else "unknown",
                        "match": match if match in ("NONE", "SIMPLE", "PARTIAL", "FULL") else "unknown"})
        result = self.tables[table] | {"columns": columns, "indexes": indexes, "foreign_keys": fks}
        self.table_metadata[table] = result
        return result

    def preview(self, table, limit):
        if table not in self.tables or type(limit) is not int or not 1 <= limit <= MAX_PREVIEW_ROWS:
            raise InspectionError("Invalid selected table or preview limit.")
        # Only physical ordinary columns. Do not evaluate generated virtual/stored
        # columns or select a view/virtual table. Never return SQL expressions.
        metadata = self.table_metadata.get(table) or self.metadata(table)
        cols = [column["name"] for column in metadata["columns"] if column["column_kind"] == "ordinary"]
        if not cols:
            raise InspectionError("The selected table has no supported ordinary preview columns.")
        statement = "SELECT " + ", ".join(_quoted_identifier(col) for col in cols) + " FROM main." + _quoted_identifier(table) + " LIMIT ?"
        self.policy.preview = (table, frozenset(cols))
        try:
            raw = self._rows(statement, (limit,), limit)
        finally:
            self.policy.preview = None
        return {"table": table, "columns": cols, "limit": limit, "row_count": len(raw),
                "rows": [[_preview_cell(value) for value in row] for row in raw],
                "may_have_more_rows": len(raw) == limit,
                "notice": "Explicitly requested local row values only; ordinary columns, unspecified order, no full-table count. Blobs/large text/nonfinite values omitted."}


def _encode(report: dict) -> str:
    encoded = json.dumps(report, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    if len(encoded.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise InspectionError("Inspection report exceeds its 1 MiB output limit; select a smaller trusted snapshot/table.")
    return encoded


def inspect_snapshot(path, *, trusted_offline_snapshot=False, table=None, include_row_values=False, limit=10) -> dict:
    if trusted_offline_snapshot is not True:
        raise InspectionError("Confirm a trusted, standalone offline snapshot before inspection.")
    if type(include_row_values) is not bool or (include_row_values and table is None):
        raise InspectionError("Row values require an explicit ordinary table and confirmation.")
    if type(limit) is not int or not 1 <= limit <= MAX_PREVIEW_ROWS:
        raise InspectionError("Preview limit must be an integer from 1 to 25.")
    if table is not None:
        _identifier(table)
    try:
        with _Snapshot(path) as snapshot:
            with _Reader(snapshot) as reader:
                reader.list_tables()
                if table is not None and table not in reader.tables:
                    raise InspectionError("Selected table is not an ordinary visible table in this snapshot.")
                selected = [table] if table is not None else sorted(reader.tables)
                tables = [reader.metadata(name) for name in selected]
                preview = reader.preview(table, limit) if include_row_values else None
                reader.budget.check()
                snapshot.verify()
                report = {
                    "kind": "trusted_local_sqlite_snapshot_metadata",
                    "sqlite_runtime": sqlite3.sqlite_version,
                    "snapshot_bytes": snapshot.size,
                    "ordinary_table_count": len(reader.tables),
                    "inspected_table_count": len(tables),
                    "excluded_schema_objects": reader.excluded,
                    "protections": reader.protections,
                    "tables": tables,
                    "row_values_included": include_row_values,
                    "preview": preview,
                    "limitations": [
                        "Trusted, standalone offline local snapshot only. No live database, remote connection, upload, scanning, SQL input, backup, extension, write or mutation.",
                        "Snapshot is opened read-only and immutable; sidecars and WAL-format headers are rejected. Operator must ensure it stays offline/unchanged. This is not a hostile-database or adversarial-filesystem sandbox.",
                        "Ordinary tables and bounded metadata only. Internal objects, views, virtual/shadow tables, raw schema SQL, default expressions, index expressions and out-of-scope FK targets are not inspected as data.",
                        "Row values are absent unless explicitly requested for one ordinary table. Results remain local but may be sensitive; never share without reviewing.",
                        "Metadata and data are a bounded snapshot view, not a verified current database, performance/security audit, full row count, integrity check or migration/backup guarantee.",
                        "Work/time, size, object and output caps are conservative limits, not a hard OS resource sandbox or guarantee against malformed/malicious database files.",
                    ],
                }
            snapshot.verify()
        _encode(report)
        return report
    except InspectionError:
        raise
    except (OSError, ValueError, TypeError, UnicodeError, sqlite3.Error, MemoryError):
        raise InspectionError("Unable to safely inspect the supplied trusted snapshot.") from None


class _SafeParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally includes rejected arguments; they may contain sensitive text.
        self.exit(2, "Invalid arguments. Use --help for supported options.\n")


def main(argv=None):
    parser = _SafeParser(description=__doc__)
    parser.add_argument("--db", required=True, help="Explicit trusted standalone SQLite snapshot path")
    parser.add_argument("--trusted-offline-snapshot", action="store_true", help="Confirm the file is trusted, offline and standalone")
    parser.add_argument("--table", help="Exact ordinary table name; restrict metadata to this table")
    parser.add_argument("--include-row-values", action="store_true", help="Deliberately include bounded local values for selected table")
    parser.add_argument("--limit", type=int, default=None, help="Preview rows, 1–25 (default 10)")
    args = parser.parse_args(argv)
    if args.limit is not None and not args.include_row_values:
        parser.error("Preview limit requires explicit row-value confirmation")
    try:
        report = inspect_snapshot(args.db, trusted_offline_snapshot=args.trusted_offline_snapshot,
                                  table=args.table, include_row_values=args.include_row_values,
                                  limit=10 if args.limit is None else args.limit)
        print(_encode(report))
    except InspectionError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
