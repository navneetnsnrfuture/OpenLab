"""Experimental metadata-only inspector for a trusted direct-loopback MySQL 8.4."""
import argparse
import json
import os
import re
import stat
import ssl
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
    if any(k.upper().startswith(("MYSQL", "MARIADB", "SSL_CERT", "SSLKEYLOGFILE")) for k in os.environ):
        raise InspectError("Clear MySQL and TLS environment overrides.")


def _read_protected_file(path, limit):
    """Read only an explicit local POSIX owner-only file; never print path or content."""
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
                    or info.st_nlink != 1 or not 1 <= info.st_size <= limit):
                raise ValueError()
            raw = os.read(fd, limit + 1)
            after = os.fstat(fd)
            if (len(raw) != info.st_size or after.st_size != info.st_size
                    or after.st_mtime_ns != info.st_mtime_ns):
                raise ValueError()
        finally:
            os.close(fd)
        return raw
    except (OSError, ValueError, UnicodeError):
        raise InspectError("Use absolute regular POSIX credential/CA files owned by you, mode 0600 or 0400.") from None


def read_password_file(path):
    raw = _read_protected_file(path, 4096).removesuffix(b"\n")
    if not raw or any(c in raw for c in (b"\n",b"\r",b"\x00")):
        raise InspectError("Invalid single-line password file.")
    try:
        return raw.decode("utf-8")
    except UnicodeError:
        raise InspectError("Invalid password file encoding.") from None


def make_tls_context(ca_file):
    # Only the explicitly supplied CA is trusted; no system trust fallback.
    try:
        ca = _read_protected_file(ca_file, 65536).decode("ascii")
        if "-----BEGIN CERTIFICATE-----" not in ca or "PRIVATE KEY" in ca:
            raise ValueError()
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.verify_mode = ssl.CERT_REQUIRED
        context.check_hostname = True
        context.hostname_checks_common_name = False
        context.load_verify_locations(cadata=ca)
        return context
    except InspectError:
        raise
    except (ValueError, UnicodeError, ssl.SSLError):
        raise InspectError("Invalid trusted CA certificate file.") from None


def _quoted(name):
    escaped = re.escape(name)
    return "(?:\x60" + escaped + "\x60|'" + escaped + "')"


def _validate_grants(rows, database, user):
    """Only exact local account USAGE and per-table SELECT."""
    account = _quoted(user) + "@" + _quoted("127.0.0.1")
    usage = re.compile(r"GRANT USAGE ON \*\.\* TO " + account + r"\Z")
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
            # Do not echo raw grant metadata.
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


def _start_read_only(cur, conn):
    cur.execute("SET SESSION max_execution_time=4000")
    cur.execute("SET SESSION lock_wait_timeout=1")
    cur.execute("SET SESSION innodb_lock_wait_timeout=1")
    cur.execute("SET SESSION TRANSACTION READ ONLY")
    cur.execute("START TRANSACTION READ ONLY")
    # MySQL 8.4 protocol server status flags IN_TRANS=1, IN_TRANS_READONLY=8192.
    if conn.server_status & 8193 != 8193:
        raise InspectError("Server did not confirm an active read-only transaction.")
    cur.execute("""SELECT @@transaction_read_only, @@max_execution_time,
                          @@lock_wait_timeout, @@innodb_lock_wait_timeout""")
    if cur.fetchone() != (1,4000,1,1):
        raise InspectError("Could not verify read-only session controls.")


def _collect(cur, conn, database, user):
    cur.execute("SELECT VERSION(), @@version_comment, CURRENT_USER(), CURRENT_ROLE(), DATABASE(), @@GLOBAL.mandatory_roles")
    version, comment, current, role, db, mandatory = cur.fetchone()
    if (not version.startswith("8.4.") or not comment.startswith("MySQL Community Server")
            or current != user + "@127.0.0.1" or role != "NONE"
            or db != database or mandatory != ""):
        raise InspectError("Use the dedicated local MySQL Community 8.4 account with no active or mandatory roles.")
    cur.execute("SHOW SESSION STATUS LIKE 'Ssl_cipher'")
    tls = cur.fetchone()
    if not tls or not tls[1]:
        raise InspectError("Verified TLS session was not confirmed.")
    grants = _limited(cur, "SHOW GRANTS FOR CURRENT_USER", cap=MAX_TABLES + 1)
    names = _validate_grants(grants, database, user)
    del grants
    _start_read_only(cur, conn)

    rows = _limited(cur, """SELECT TABLE_NAME, ENGINE
      FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_TYPE='BASE TABLE'
      AND ENGINE='InnoDB' ORDER BY TABLE_NAME LIMIT 101""", (database,), MAX_TABLES)
    tables = {name: {"name": name, "engine": engine, "columns": [], "indexes": [], "foreign_keys": []}
              for name, engine in rows if name in names}
    if not tables:
        raise InspectError("No supported ordinary granted InnoDB tables found.")
    for name, ordinal, column, dtype, nullable, generated in _limited(cur, """SELECT
       TABLE_NAME, ORDINAL_POSITION, COLUMN_NAME, DATA_TYPE, IS_NULLABLE, GENERATION_EXPRESSION <> ''
       FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=%s
       ORDER BY TABLE_NAME,ORDINAL_POSITION LIMIT 5001""", (database,)):
        if name in tables:
            tables[name]["columns"].append({"name": column, "ordinal": ordinal,
                "type": dtype, "nullable": nullable=="YES", "generated": bool(generated)})
    indexes = {}
    for name, index, sequence, column, non_unique, prefix, kind, expression in _limited(cur, """SELECT
       TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX, COLUMN_NAME, NON_UNIQUE, SUB_PART, INDEX_TYPE, EXPRESSION IS NOT NULL
       FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=%s
       ORDER BY TABLE_NAME,INDEX_NAME,SEQ_IN_INDEX LIMIT 5001""", (database,)):
        if name not in tables:
            continue
        key = (name,index)
        if key not in indexes:
            indexes[key] = {"name":index,"unique":not bool(non_unique),
                            "primary":index=="PRIMARY","type":kind,"keys":[]}
            tables[name]["indexes"].append(indexes[key])
        indexes[key]["keys"].append({"column":column,"sequence":sequence,"prefix_length":prefix,"expression":bool(expression)})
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


def inspect_database(database, user, password_file, ca_file, port=3306):
    validate(database, user, port)
    try:
        import pymysql
    except ImportError:
        raise InspectError("Install the optional MySQL requirements.") from None
    context = make_tls_context(ca_file)
    password = read_password_file(password_file)
    try:
        with pymysql.connect(host="127.0.0.1", port=port, user=user, password=password.encode("utf-8"),
                database=database, connect_timeout=3, read_timeout=6, write_timeout=3,
                charset="utf8mb4", autocommit=True, ssl=context, ssl_disabled=False,
                local_infile=False, read_default_file=None, unix_socket=None) as conn:
            with conn.cursor() as cur:
                tables = _collect(cur, conn, database, user)
            conn.rollback()
    except InspectError:
        raise
    except Exception:
        raise InspectError("Local MySQL connection or metadata review failed; check trusted TLS, role and server.") from None
    finally:
        del password
    report = {"version": 1, "mode": "local_mysql_metadata_only", "tables": tables,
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
    parser.add_argument("--ca-file",required=True)
    parser.add_argument("--port",type=int,default=3306)
    args=parser.parse_args(argv)
    try:
        report=inspect_database(args.database,args.user,args.password_file,args.ca_file,args.port)
    except InspectError as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
    print(json.dumps(report,ensure_ascii=True,separators=(",",":")))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
