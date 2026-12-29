import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.tests.metadata_contract import assert_metadata_contract
from tools.postgres_inspect import (
    InspectError, OPTIONS, _collect, inspect_database, validate,
)


class ValidationTests(unittest.TestCase):
    def test_reject_invalid_inputs(self):
        with patch.dict(os.environ, {}, clear=True):
            for vals in [
                ("postgres://example", "reader", "fixture", 5432),
                ("db", "x;drop", "fixture", 5432),
                ("db", "reader", "pg_catalog", 5432),
                ("db", "reader", "public", 5432),
                ("db", "reader", "a' OR 1=1", 5432),
                ("db", "reader", "fixture", True),
            ]:
                with self.subTest(vals=vals), self.assertRaises(InspectError):
                    validate(*vals)
            validate("db", "reader", "fixture", 5432)

    def test_reject_libpq_overrides_without_reflection(self):
        for name in ("PGHOST", "PGHOSTADDR", "PGSERVICE", "PGOPTIONS", "PGPASSWORD",
                     "PGSSLMODE", "PGSERVICEFILE", "PGDATABASE"):
            with patch.dict(os.environ, {name: "secret-never-echo"}, clear=True):
                with self.assertRaises(InspectError) as e:
                    validate("db", "reader", "fixture", 5432)
                self.assertNotIn("secret-never-echo", str(e.exception))

    def test_cli_invalid_arguments_redacted(self):
        run = subprocess.run([sys.executable, "-m", "tools.postgres_inspect",
            "--password", "secret-never-echo"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertNotIn("secret-never-echo", run.stderr)


@unittest.skipUnless(os.environ.get("OPENLAB_POSTGRES_TEST") == "1",
                     "Run only with dedicated synthetic CI fixture")
class LocalPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        cls.driver = psycopg
        cls.port = 55432
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        passfile = Path(cls.temp.name, "pgpass")
        passfile.write_text("127.0.0.1:55432:fixturedb:*:fixture-password-only\n")
        passfile.chmod(0o600)
        cls.env = {"PGPASSFILE": str(passfile)}
        with cls.connect("fixtureadmin", autocommit=True) as db:
            db.execute("""CREATE ROLE reader LOGIN PASSWORD 'fixture-password-only';
            CREATE ROLE elevated LOGIN CREATEDB PASSWORD 'fixture-password-only';
            CREATE ROLE memberreader LOGIN PASSWORD 'fixture-password-only';
            GRANT reader TO memberreader;
            CREATE ROLE denied LOGIN PASSWORD 'fixture-password-only';
            CREATE ROLE writer LOGIN PASSWORD 'fixture-password-only';
            CREATE ROLE schemawriter LOGIN PASSWORD 'fixture-password-only';
            CREATE SCHEMA fixture;
            CREATE SCHEMA inaccessible;
            CREATE TABLE fixture.parent(id integer PRIMARY KEY, value text DEFAULT 'hidden_default');
            CREATE TABLE fixture.child(id integer PRIMARY KEY,
              parent_id integer REFERENCES fixture.parent(id), hidden text);
            CREATE INDEX expression_idx ON fixture.child ((lower(hidden))) WHERE hidden <> 'secret_predicate';
            CREATE INDEX include_idx ON fixture.child(parent_id) INCLUDE (hidden);
            CREATE TABLE fixture.hidden_table(id integer PRIMARY KEY);
            CREATE TABLE fixture.hidden_fk(id integer REFERENCES fixture.hidden_table(id));
            CREATE VIEW fixture.v AS SELECT * FROM fixture.child;
            CREATE MATERIALIZED VIEW fixture.mv AS SELECT * FROM fixture.child;
            INSERT INTO fixture.parent VALUES (1,'private_row_sentinel');
            INSERT INTO fixture.child VALUES (1,1,'private_row_sentinel');
            GRANT USAGE ON SCHEMA fixture TO reader,writer,memberreader,elevated,schemawriter;
            GRANT SELECT ON fixture.parent,fixture.child,fixture.hidden_fk,fixture.v,fixture.mv
                TO reader,writer,elevated,schemawriter;
            GRANT UPDATE(hidden) ON fixture.child TO writer;
            GRANT CREATE ON SCHEMA fixture TO schemawriter;""")

    @classmethod
    def connect(cls, role, **kwargs):
        return cls.driver.connect(host="127.0.0.1", hostaddr="127.0.0.1",
                    port=cls.port, dbname="fixturedb", user=role,
                    password="fixture-password-only", sslmode="disable", **kwargs)

    def inspect(self, role="reader", schema="fixture"):
        with patch.dict(os.environ, self.env, clear=True):
            return inspect_database("fixturedb", role, schema, self.port)

    def test_actual_metadata_schema_filters(self):
        data = self.inspect()
        tables = {t["name"]:t for t in data["tables"]}
        self.assertEqual(set(tables), {"child","parent","hidden_fk"})
        self.assertEqual(tables["child"]["foreign_keys"][0]["target"], "parent")
        self.assertEqual(tables["child"]["foreign_keys"][0]["columns"], ["parent_id"])
        self.assertEqual(tables["hidden_fk"]["foreign_keys"], [])
        self.assertEqual(tables["parent"]["columns"][0]["nullable"], False)
        indexes = {i["name"]:i for i in tables["child"]["indexes"]}
        self.assertTrue(indexes["expression_idx"]["partial"])
        self.assertTrue(indexes["expression_idx"]["keys"][0]["expression"])
        self.assertTrue(indexes["include_idx"]["keys"][1]["included"])
        report = json.dumps(data)
        for forbidden in ("fixture-password-only","fixturedb","private_row_sentinel",
                          "hidden_default","secret_predicate","hidden_table","127.0.0.1"):
            self.assertNotIn(forbidden, report)

    def test_denied_elevated_writable_and_member_roles(self):
        for role in ("fixtureadmin","elevated","memberreader","denied","writer","schemawriter"):
            with self.subTest(role=role), self.assertRaises(InspectError):
                self.inspect(role)
        with self.assertRaises(InspectError):
            self.inspect(schema="inaccessible")

    def test_actual_read_only_transaction_controls(self):
        with self.connect("reader", options=OPTIONS) as db:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            with db.cursor() as cur:
                self.assertTrue(_collect(cur, "reader", "fixture"))
            with self.assertRaises(self.driver.errors.ReadOnlySqlTransaction):
                db.execute("UPDATE fixture.child SET hidden='changed'")
            db.rollback()
        with self.connect("reader") as db:
            with self.assertRaises(self.driver.errors.InsufficientPrivilege):
                db.execute("UPDATE fixture.child SET hidden='changed'")
            db.rollback()

    def test_cli_actual_loopback(self):
        env = {k:v for k,v in os.environ.items() if not k.upper().startswith("PG")}
        env.update(self.env)
        run = subprocess.run([sys.executable, "-m", "tools.postgres_inspect",
            "--database", "fixturedb", "--role", "reader", "--schema", "fixture",
            "--port", str(self.port)], capture_output=True, text=True, env=env, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["mode"], "local_metadata_only")
        assert_metadata_contract(self, run.stdout, "PostgreSQL")

    def test_missing_database_error_is_redacted(self):
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaises(InspectError) as e:
                inspect_database("no_such_database","reader","fixture", self.port)
        self.assertNotIn("no_such_database", str(e.exception))
        self.assertNotIn("fixture-password-only", str(e.exception))


if __name__ == "__main__":
    unittest.main()
