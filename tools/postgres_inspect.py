"""Bounded metadata-only review of an explicitly trusted loopback PostgreSQL database."""
import argparse
import json
import os
import re
import sys

IDENT = re.compile(r"[a-z_][a-z0-9_]{0,62}\Z", re.ASCII)
MAX_OUTPUT = 1_048_576
TABLE_LIMIT = 100
METADATA_LIMIT = 5000
AUTH_ENV = {"PGPASSFILE"}
OPTIONS = (
    "-c search_path=pg_catalog -c default_transaction_read_only=on "
    "-c statement_timeout=4000 -c lock_timeout=1000 "
    "-c idle_in_transaction_session_timeout=5000"
)


class InspectError(Exception):
    """An intentionally redacted operator-facing failure."""


def validate(database, role, schema, port):
    if any(not isinstance(s, str) or not IDENT.fullmatch(s)
           for s in (database, role, schema)):
        raise InspectError("Use simple lowercase database, role and schema identifiers.")
    if schema.startswith("pg_") or schema in {"information_schema", "public"}:
        raise InspectError("Select a dedicated non-system, non-public schema.")
    if type(port) is not int or not 1 <= port <= 65535:
        raise InspectError("Port must be in 1..65535.")
    # Check only names, not values. A clean environment may supply a password-file path.
    if any(k.upper().startswith("PG") and k.upper() not in AUTH_ENV for k in os.environ):
        raise InspectError("Clear PG connection environment overrides; only PGPASSFILE is accepted.")


def _bounded(cur, sql, params=(), cap=METADATA_LIMIT):
    cur.execute(sql, params)
    rows = cur.fetchmany(cap + 1)
    if len(rows) > cap:
        raise InspectError("Metadata limit exceeded; select a smaller dedicated schema.")
    return rows


def _collect(cur, role, schema):
    cur.execute("""SELECT current_user, session_user, current_setting('transaction_read_only'),
        current_setting('statement_timeout'), current_setting('lock_timeout'),
        current_setting('search_path'), host(inet_server_addr())""")
    if cur.fetchone() != (role, role, "on", "4s", "1s", "pg_catalog", "127.0.0.1"):
        raise InspectError("Local read-only session controls could not be verified.")
    cur.execute("""SELECT NOT (r.rolsuper OR r.rolcreaterole OR r.rolcreatedb
             OR r.rolreplication OR r.rolbypassrls)
        AND NOT EXISTS (SELECT 1 FROM pg_auth_members m WHERE m.member = r.oid)
        AND NOT has_database_privilege(current_database(), 'CREATE')
        AND NOT EXISTS (SELECT 1 FROM pg_database d
            WHERE d.datname = current_database() AND d.datdba = r.oid)
        FROM pg_roles r WHERE r.rolname = current_user""")
    if cur.fetchone() != (True,):
        raise InspectError("Use a dedicated non-elevated role with no role memberships.")
    cur.execute("""SELECT has_schema_privilege(n.oid, 'USAGE')
        AND NOT has_schema_privilege(n.oid, 'CREATE')
        FROM pg_namespace n WHERE n.nspname = %s""", (schema,))
    if cur.fetchone() != (True,):
        raise InspectError("Schema is unavailable or role has schema creation privilege.")
    cur.execute("""SELECT EXISTS (
        SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname=%s AND c.relkind IN ('r','p','v','m','f')
          AND (has_table_privilege(c.oid, 'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
               OR has_any_column_privilege(c.oid, 'INSERT,UPDATE,REFERENCES')
               OR c.relowner=(SELECT oid FROM pg_roles WHERE rolname=current_user))
        )""", (schema,))
    if cur.fetchone() != (False,):
        raise InspectError("Role has ownership or write-like privileges in selected schema.")

    rows = _bounded(cur, """SELECT c.oid, c.relname
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname=%s AND c.relkind='r'
          AND has_table_privilege(c.oid, 'SELECT')
        ORDER BY c.relname LIMIT 101""", (schema,), TABLE_LIMIT)
    tables = {oid: {"name": name, "columns": [], "indexes": [], "foreign_keys": []}
              for oid, name in rows}
    if not tables:
        return []
    oids = list(tables)
    columns = {}
    for oid, num, name, type_name, type_schema, not_null, generated in _bounded(
        cur, """SELECT a.attrelid, a.attnum, a.attname, t.typname, n.nspname,
        a.attnotnull, a.attgenerated <> ''
        FROM pg_attribute a JOIN pg_type t ON t.oid=a.atttypid
        JOIN pg_namespace n ON n.oid=t.typnamespace
        WHERE a.attrelid=ANY(%s::oid[]) AND a.attnum>0 AND NOT a.attisdropped
        ORDER BY a.attrelid,a.attnum LIMIT 5001""", (oids,)
    ):
        columns[(oid, num)] = name
        tables[oid]["columns"].append({"name": name, "ordinal": num,
            "type": type_name, "type_schema": type_schema,
            "nullable": not not_null, "generated": generated})
    for oid, name, unique, primary, valid, partial, keys, key_count in _bounded(
        cur, """SELECT i.indrelid,c.relname,i.indisunique,i.indisprimary,i.indisvalid,
        i.indpred IS NOT NULL,i.indkey::smallint[],i.indnkeyatts
        FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid
        WHERE i.indrelid=ANY(%s::oid[])
        ORDER BY i.indrelid,c.relname LIMIT 5001""", (oids,)
    ):
        # Zero denotes an expression; never deparse or expose the expression.
        tables[oid]["indexes"].append({"name": name, "unique": unique, "primary": primary,
            "valid": valid, "partial": partial,
            "keys": [{"column": columns.get((oid, num)), "expression": num == 0,
                      "included": pos >= key_count} for pos, num in enumerate(keys)]})
    for oid, name, target, keys, target_keys, validated in _bounded(
        cur, """SELECT conrelid, conname, confrelid, conkey, confkey, convalidated
        FROM pg_constraint WHERE contype='f' AND conrelid=ANY(%s::oid[])
          AND confrelid=ANY(%s::oid[]) ORDER BY conrelid,conname LIMIT 5001""", (oids, oids)
    ):
        tables[oid]["foreign_keys"].append({"name": name, "target": tables[target]["name"],
            "columns": [columns.get((oid, num)) for num in keys],
            "target_columns": [columns.get((target, num)) for num in target_keys],
            "validated": validated})
    return list(tables.values())


def inspect_database(database, role, schema, port=5432):
    validate(database, role, schema, port)
    try:
        import psycopg
    except ImportError:
        raise InspectError("Install the optional PostgreSQL inspector requirements.") from None
    try:
        with psycopg.connect(host="127.0.0.1", hostaddr="127.0.0.1", port=port,
                dbname=database, user=role, connect_timeout=3, options=OPTIONS,
                sslmode="disable", gssencmode="disable", require_auth="scram-sha-256",
                application_name="openlab-metadata-inspector", autocommit=False,
                prepare_threshold=None) as conn:
            if not 150000 <= conn.info.server_version < 200000:
                raise InspectError("This prototype supports PostgreSQL 15–19 only.")
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                tables = _collect(cur, role, schema)
            conn.rollback()
    except InspectError:
        raise
    except Exception:
        # Never leak connection strings, credentials, server errors, or raw data.
        raise InspectError("Local connection or metadata review failed; check role, auth, server and limits.") from None
    result = {"version": 1, "mode": "local_metadata_only", "schema": schema,
              "tables": tables,
              "limitations": [
                  "Ordinary tables with table-level SELECT grants only; no row data.",
                  "Only foreign keys between included tables; no SQL expressions or defaults.",
                  "A bounded snapshot, not a database-wide permissions or security audit."]}
    if len(json.dumps(result, ensure_ascii=True).encode("ascii")) > MAX_OUTPUT:
        raise InspectError("Metadata report exceeds output limit.")
    return result


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Error: invalid command arguments. See --help.\n")


def main(argv=None):
    parser = SafeParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--database", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--schema", required=True)
    parser.add_argument("--port", type=int, default=5432)
    args = parser.parse_args(argv)
    try:
        result = inspect_database(args.database, args.role, args.schema, args.port)
    except InspectError as exc:
        print("Error: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
