"""Experimental metadata-only inspector for a trusted direct-loopback MariaDB."""
import argparse
import json
import os
import re
import stat
import sys

IDENT = re.compile(r"[a-z_][a-z0-9_]{0,63}\Z", re.ASCII)
MAX_OUTPUT = 1_048_576
MAX_TABLES = 100
MAX_METADATA = 5000


class InspectError(Exception):
    pass


def validate(database, user, port):
    if any(not isinstance(s, str) or not IDENT.fullmatch(s) for s in (database, user)):
        raise InspectError("Use simple lowercase database and account identifiers.")
    if database in {"sys", "mysql", "information_schema", "performance_schema"}:
        raise InspectError("Select a dedicated application database.")
    if type(port) is not int or not 1 <= port <= 65535:
        raise InspectError("Port must be in 1..65535.")
    # Check variable names only, never inspect values.
    if any(k.upper().startswith(("MYSQL", "MARIADB")) for k in os.environ):
        raise InspectError("Clear MYSQL and MARIADB environment overrides.")


def read_password_file(path):
    """Explicit local POSIX owner-only file, never print contents or path."""
    try:
        if (not isinstance(path, str) or not os.path.isabs(path)
                or os.path.realpath(path) != path or not hasattr(os, "O_NOFOLLOW")
                or not hasattr(os, "getuid")):
            raise ValueError()
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) not in {0o600, 0o400}
                    or info.st_nlink != 1 or not 1 <= info.st_size <= 4096):
                raise ValueError()
            raw = os.read(fd, 4097)
            after = os.fstat(fd)
            if (len(raw) != info.st_size or after.st_size != info.st_size
                    or after.st_mtime_ns != info.st_mtime_ns):
                raise ValueError()
        finally:
            os.close(fd)
        raw = raw.removesuffix(b"\n")
        if not raw or any(b in raw for b in (b"\n", b"\r", b"\x00")):
            raise ValueError()
        return raw.decode("utf-8")
    except (OSError, ValueError, UnicodeError):
        raise InspectError("Use an absolute regular POSIX password file owned by you, mode 0600 or 0400.") from None


def _quoted(name):
    escaped = re.escape(name)
    return "(?:\x60" + escaped + "\x60|'" + escaped + "')"


def _validate_grants(rows, database, user):
    """Only exact local account USAGE + native password and per-table SELECT."""
    account = _quoted(user) + "@" + _quoted("127.0.0.1")
    usage = re.compile(r"GRANT USAGE ON \*\.\* TO " + account
                       + r" IDENTIFIED BY PASSWORD '\*[A-Fa-f0-9]{40}'\Z")
    table_grant = re.compile(r"GRANT SELECT ON " + _quoted(database)
                             + r"\.\x60([a-z_][a-z0-9_]{0,63})\x60 TO " + account + r"\Z")
    names, usage_count = set(), 0
    for (line,) in rows:
        if usage.fullmatch(line):
            usage_count += 1
        elif (match := table_grant.fullmatch(line)) is not None:
            if match.group(1) in names:
                raise InspectError("Duplicate table grant; use the documented dedicated account.")
            names.add(match.group(1))
        else:
            # SHOW GRANTS can contain an authentication hash: never echo it.
            raise InspectError("Unsupported grant profile; use explicit per-table SELECT only.")
    if usage_count != 1 or not names or len(names) > MAX_TABLES:
        raise InspectError("A bounded set of explicit table SELECT grants is required.")
    return names


def _limited(cur, sql, params=(), cap=MAX_METADATA):
    cur.execute(sql, params)
    rows = cur.fetchmany(cap + 1)
    if len(rows) > cap:
        raise InspectError("Metadata limit exceeded; review a smaller set of tables.")
    return rows


def _check_public(cur, driver):
    try:
        rows = _limited(cur, "SHOW GRANTS FOR PUBLIC", cap=MAX_TABLES + 1)
    except driver.MySQLError as exc:
        # 1141 is no such grant/role. Other failures cannot establish this condition.
        if exc.args and exc.args[0] == 1141:
            return
        raise InspectError("Could not verify PUBLIC grants.") from None
    if rows and rows not in [(("GRANT USAGE ON *.* TO PUBLIC",),),
                              (("GRANT USAGE ON *.* TO \x60PUBLIC\x60",),)]:
        raise InspectError("PUBLIC has grants; use a trusted isolated database without PUBLIC grants.")


def _start_read_only(cur):
    cur.execute("SET SESSION max_statement_time=4")
    cur.execute("SET SESSION lock_wait_timeout=1")
    cur.execute("SET SESSION innodb_lock_wait_timeout=1")
    cur.execute("SET SESSION TRANSACTION READ ONLY")
    cur.execute("START TRANSACTION READ ONLY")
    cur.execute("""SELECT @@tx_read_only, @@in_transaction, @@max_statement_time,
                          @@lock_wait_timeout, @@innodb_lock_wait_timeout""")
    if cur.fetchone() != (1, 1, 4, 1, 1):
        raise InspectError("Could not verify read-only transaction controls.")


def _collect(cur, driver, database, user):
    cur.execute("SELECT VERSION(), CURRENT_USER(), CURRENT_ROLE(), DATABASE()")
    version, current, role, db = cur.fetchone()
    if ("MariaDB" not in version or current != user + "@127.0.0.1"
            or role not in (None, "NONE") or db != database):
        raise InspectError("Use the dedicated local MariaDB account with no active roles.")
    major = re.match(r"(\d+)\.(\d+)\.", version)
    if not major or not (10, 11) <= tuple(map(int, major.groups())) < (13, 0):
        raise InspectError("This experimental adapter supports MariaDB 10.11–12.x.")
    grants = _limited(cur, "SHOW GRANTS FOR CURRENT_USER", cap=MAX_TABLES + 1)
    names = _validate_grants(grants, database, user)
    del grants
    _check_public(cur, driver)
    _start_read_only(cur)

    rows = _limited(cur, """SELECT TABLE_NAME, ENGINE
      FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_TYPE='BASE TABLE'
      AND ENGINE='InnoDB' ORDER BY TABLE_NAME LIMIT 101""", (database,), MAX_TABLES)
    tables = {name: {"name": name, "engine": engine, "columns": [], "indexes": [], "foreign_keys": []}
              for name, engine in rows if name in names}
    if not tables:
        raise InspectError("No supported ordinary granted InnoDB tables found.")
    for name, ordinal, column, dtype, nullable, generated in _limited(cur, """SELECT
       TABLE_NAME, ORDINAL_POSITION, COLUMN_NAME, DATA_TYPE, IS_NULLABLE, IS_GENERATED
       FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=%s
       ORDER BY TABLE_NAME,ORDINAL_POSITION LIMIT 5001""", (database,)):
        if name in tables:
            tables[name]["columns"].append({"name": column, "ordinal": ordinal,
                "type": dtype, "nullable": nullable=="YES", "generated": generated!="NEVER"})
    indexes = {}
    for name, index, sequence, column, non_unique, prefix, kind in _limited(cur, """SELECT
       TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX, COLUMN_NAME, NON_UNIQUE, SUB_PART, INDEX_TYPE
       FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=%s
       ORDER BY TABLE_NAME,INDEX_NAME,SEQ_IN_INDEX LIMIT 5001""", (database,)):
        if name not in tables:
            continue
        key = (name,index)
        if key not in indexes:
            indexes[key] = {"name":index,"unique":not bool(non_unique),
                            "primary":index=="PRIMARY","type":kind,"keys":[]}
            tables[name]["indexes"].append(indexes[key])
        indexes[key]["keys"].append({"column":column,"sequence":sequence,"prefix_length":prefix})
    foreign = {}
    for name, constraint, column, ordinal, target_schema, target, target_col in _limited(cur, """SELECT
       TABLE_NAME, CONSTRAINT_NAME, COLUMN_NAME, ORDINAL_POSITION, REFERENCED_TABLE_SCHEMA,
       REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE
       WHERE TABLE_SCHEMA=%s AND REFERENCED_TABLE_NAME IS NOT NULL
       ORDER BY TABLE_NAME,CONSTRAINT_NAME,ORDINAL_POSITION LIMIT 5001""", (database,)):
        if target_schema != database or name not in tables or target not in tables:
            continue
        key = (name,constraint)
        if key not in foreign:
            foreign[key] = {"name":constraint, "target":target, "columns":[], "target_columns":[]}
            tables[name]["foreign_keys"].append(foreign[key])
        foreign[key]["columns"].append(column)
        foreign[key]["target_columns"].append(target_col)
    return list(tables.values())


def inspect_database(database, user, password_file, port=3306):
    validate(database, user, port)
    try:
        import pymysql
    except ImportError:
        raise InspectError("Install the optional MariaDB requirements.") from None
    password = read_password_file(password_file)
    try:
        with pymysql.connect(host="127.0.0.1", port=port, user=user, password=password,
                database=database, connect_timeout=3, read_timeout=6, write_timeout=3,
                charset="utf8mb4", autocommit=True, ssl_disabled=True,
                local_infile=False, read_default_file=None, unix_socket=None) as conn:
            with conn.cursor() as cur:
                tables = _collect(cur, pymysql, database, user)
            conn.rollback()
    except InspectError:
        raise
    except Exception:
        raise InspectError("Local MariaDB connection or metadata review failed; check scope, auth and server.") from None
    finally:
        del password
    report = {"version": 1, "mode": "local_mariadb_metadata_only", "tables": tables,
              "limitations": ["Ordinary explicitly granted InnoDB tables only.",
                 "No row values, SQL expressions, definitions or out-of-scope FK targets.",
                 "Bounded trusted local review; not a database-wide privilege audit."]}
    if len(json.dumps(report, ensure_ascii=True).encode("ascii")) > MAX_OUTPUT:
        raise InspectError("Metadata report exceeds output limit.")
    return report


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Error: invalid command arguments. See --help.\n")


def main(argv=None):
    parser=SafeParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--database",required=True)
    parser.add_argument("--user",required=True)
    parser.add_argument("--password-file",required=True)
    parser.add_argument("--port",type=int,default=3306)
    args=parser.parse_args(argv)
    try:
        report=inspect_database(args.database,args.user,args.password_file,args.port)
    except InspectError as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
    print(json.dumps(report,ensure_ascii=True,separators=(",",":")))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
