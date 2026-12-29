"""Inspect metadata in a trusted, closed, standalone local DuckDB snapshot."""
import argparse
import json
import os
import re
import stat
import sys
from contextlib import contextmanager

MAX_FILE = 64 * 1024 * 1024
MAX_OUTPUT = 1_048_576
MAX_TABLES = 100
MAX_ROWS = 5000
SIDECARS = (".wal", ".tmp", ".wal.tmp", ".wal.recovery", ".wal.checkpoint", "-wal", "-shm", "-journal")
CONFIG = {
    "allow_unsigned_extensions": "false",
    "allow_community_extensions": "false",
    "allow_extensions_metadata_mismatch": "false",
    "autoinstall_known_extensions": "false",
    "autoload_known_extensions": "false",
    "allow_extension_repositories": "forbidden",
    "allow_persistent_secrets": "false",
    "allow_unredacted_secrets": "false",
    "threads": "1",
    "memory_limit": "128MiB",
    "max_temp_directory_size": "0B",
    "max_execution_time": "4000",
    "enable_external_access": "false",
}
PRIMITIVES = {
    "BOOLEAN","TINYINT","SMALLINT","INTEGER","BIGINT","HUGEINT","UTINYINT","USMALLINT",
    "UINTEGER","UBIGINT","UHUGEINT","FLOAT","DOUBLE","VARCHAR","BLOB","DATE","TIME",
    "TIME_NS","TIME WITH TIME ZONE","TIMESTAMP","TIMESTAMP_S","TIMESTAMP_MS",
    "TIMESTAMP_NS","TIMESTAMP WITH TIME ZONE","INTERVAL","UUID","BIT","JSON","VARIANT",
    "BIGNUM","GEOMETRY","DECIMAL","NULL",
}


class InspectError(Exception):
    pass


def _fingerprint(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_nlink, info.st_uid)


def _check_path(path):
    if (not isinstance(path, str) or not os.path.isabs(path)
            or os.path.realpath(path) != path or not hasattr(os, "O_NOFOLLOW")
            or not hasattr(os, "getuid") or "\x00" in path):
        raise InspectError("Use an absolute canonical local snapshot path without symlinks.")
    if any(os.path.lexists(path + suffix) for suffix in SIDECARS):
        raise InspectError("Snapshot has a WAL or temporary sidecar; use a closed standalone copy.")


@contextmanager
def _guard(path):
    fd = None
    try:
        _check_path(path)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_nlink != 1 or not 16 <= info.st_size <= MAX_FILE):
            raise InspectError("Snapshot must be an owned standalone regular file within 64 MiB.")
        before = _fingerprint(info)
        if os.read(fd, 12)[8:12] != b"DUCK":
            raise InspectError("File does not have a DuckDB header.")
        def recheck():
            _check_path(path)
            if _fingerprint(os.fstat(fd)) != before or _fingerprint(os.lstat(path)) != before:
                raise InspectError("Snapshot changed during review; no report returned.")
        recheck()
        yield recheck
        recheck()
    except InspectError:
        raise
    except (OSError, ValueError, TypeError):
        raise InspectError("Could not safely access the standalone snapshot.") from None
    finally:
        if fd is not None:
            os.close(fd)


def _rows(conn, sql, params=(), cap=MAX_ROWS):
    rows = conn.execute(sql, params).fetchmany(cap + 1)
    if len(rows) > cap:
        raise InspectError("Catalog metadata limit exceeded.")
    return rows


def _verify_config(conn,path):
    rows = conn.execute("""SELECT name,value FROM system.main.duckdb_settings()
          WHERE name IN ('enable_external_access','allow_unsigned_extensions',
             'allow_community_extensions','allow_extensions_metadata_mismatch',
             'autoinstall_known_extensions','autoload_known_extensions','allow_extension_repositories',
             'allow_persistent_secrets','allow_unredacted_secrets','threads','memory_limit',
             'max_temp_directory_size','max_execution_time',
             'lock_configuration')""").fetchall()
    actual = dict(rows)
    expected = {k:v for k,v in CONFIG.items() if k not in ("memory_limit","max_temp_directory_size")}
    expected.update({"lock_configuration":"true",
                     "memory_limit":"128.0 MiB","max_temp_directory_size":"0 bytes"})
    paths, directories = conn.execute("SELECT system.main.current_setting('allowed_paths'), system.main.current_setting('allowed_directories')").fetchone()
    # Version 2.0.1 automatically permits only this DB and its engine sidecars.
    # The standalone file guard rejects those sidecars, and temp spill is zero.
    expected_paths = {path, path+".wal", path+".wal.recovery", path+".wal.checkpoint"}
    if set(paths) != expected_paths or set(directories) != {path+".tmp/"}:
        raise InspectError("Unexpected DuckDB file-system allowlist.")
    mismatch = [name for name,value in expected.items() if actual.get(name) != value]
    if mismatch:
        raise InspectError("DuckDB controls could not be verified: " + ", ".join(mismatch))


def _open(path):
    try:
        import duckdb
    except ImportError:
        raise InspectError("Install the optional DuckDB inspector requirements.") from None
    if duckdb.__version__ != "2.0.1":
        raise InspectError("Use the exact tested DuckDB version from the optional requirements.")
    conn = duckdb.connect(database=path, read_only=True, config=CONFIG)
    try:
        conn.execute("SET lock_configuration=true")
        _verify_config(conn,path)
        return conn
    except Exception:
        conn.close()
        raise


def _type_family(raw):
    # A raw ENUM/STRUCT type can contain labels or field names; never expose it.
    if not isinstance(raw, str) or not raw or len(raw) > 4096:
        return "OTHER"
    up = raw.upper()
    if up in PRIMITIVES:
        return up
    if re.fullmatch(r"DECIMAL\([0-9]{1,2},\s*[0-9]{1,2}\)", up):
        return "DECIMAL"
    if up.endswith("]"):
        return "ARRAY"
    for name in ("ENUM","STRUCT","MAP","UNION","LIST"):
        if up.startswith(name + "("):
            return name
    return "OTHER"


def _name(value):
    if not isinstance(value,str) or not value or len(value.encode("utf-8")) > 512:
        raise InspectError("Unsupported metadata name.")
    return value


def _collect(conn,path):
    dbs=_rows(conn, """SELECT database_oid,type,readonly,path=?
         FROM system.main.duckdb_databases() WHERE NOT internal LIMIT 2""",(path,),1)
    if len(dbs)!=1 or dbs[0][1:] != ("duckdb",True,True):
        raise InspectError("Could not verify a single read-only local DuckDB database.")
    oid=dbs[0][0]
    rows=_rows(conn, """SELECT table_oid,schema_name,table_name,has_primary_key
         FROM system.main.duckdb_tables()
         WHERE database_oid=? AND NOT internal AND NOT temporary
         ORDER BY schema_name,table_name LIMIT 101""",(oid,),MAX_TABLES)
    tables={table_oid:{"schema":_name(schema),"name":_name(name),
              "has_primary_key":bool(primary),"columns":[],"secondary_indexes":[]}
              for table_oid,schema,name,primary in rows}
    for table_oid,ordinal,name,dtype,nullable,generated in _rows(conn, """SELECT
         c.table_oid,c.column_index,c.column_name,c.data_type,c.is_nullable,
         c.generation_expression IS NOT NULL
         FROM system.main.duckdb_columns() c
         JOIN system.main.duckdb_tables() t ON t.database_oid=c.database_oid AND t.table_oid=c.table_oid
         WHERE c.database_oid=? AND NOT c.internal AND NOT t.internal AND NOT t.temporary
         ORDER BY c.table_oid,c.column_index LIMIT 5001""",(oid,)):
        if table_oid not in tables:
            raise InspectError("Unexpected column scope.")
        tables[table_oid]["columns"].append({"ordinal":ordinal,"name":_name(name),
            "type_family":_type_family(dtype),"nullable":bool(nullable),"generated":bool(generated)})
    for table_oid,name,unique in _rows(conn, """SELECT i.table_oid,i.index_name,i.is_unique
         FROM system.main.duckdb_indexes() i
         JOIN system.main.duckdb_tables() t ON t.database_oid=i.database_oid AND t.table_oid=i.table_oid
         WHERE i.database_oid=? AND NOT t.internal AND NOT t.temporary
         ORDER BY i.table_oid,i.index_name LIMIT 5001""",(oid,)):
        if table_oid not in tables:
            raise InspectError("Unexpected index scope.")
        tables[table_oid]["secondary_indexes"].append({"name":_name(name),"unique":bool(unique)})
    return list(tables.values())


def inspect_snapshot(path, trusted=False):
    if trusted is not True:
        raise InspectError("Explicitly confirm a trusted closed offline snapshot.")
    if any(k.upper().startswith("DUCKDB") for k in os.environ):
        raise InspectError("Clear DUCKDB environment overrides.")
    with _guard(path) as recheck:
        try:
            conn=_open(path)
            try:
                recheck()
                tables=_collect(conn,path)
                recheck()
            finally:
                conn.close()
        except InspectError:
            raise
        except Exception:
            raise InspectError("DuckDB snapshot or metadata review failed; check version, format and limits.") from None
    report={"version":1,"mode":"local_duckdb_snapshot_metadata_only","tables":tables,
            "limitations":["Ordinary persisted base tables only; views/macros and external objects excluded.",
                "Type family and secondary index name/unique flag only; no raw definitions or data.",
                "Trusted offline snapshot only; not a hostile-database sandbox or live database audit."]}
    if len(json.dumps(report,ensure_ascii=True).encode("ascii")) > MAX_OUTPUT:
        raise InspectError("Metadata output exceeds report limit.")
    return report


class SafeParser(argparse.ArgumentParser):
    def error(self,message):
        self.exit(2,"Error: invalid command arguments. See --help.\n")


def main(argv=None):
    parser=SafeParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--db",required=True)
    parser.add_argument("--trusted-offline-snapshot",action="store_true")
    args=parser.parse_args(argv)
    try:
        report=inspect_snapshot(args.db,args.trusted_offline_snapshot)
    except InspectError as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
    print(json.dumps(report,ensure_ascii=True,separators=(",",":")))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
