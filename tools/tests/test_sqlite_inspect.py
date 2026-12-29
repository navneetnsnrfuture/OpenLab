import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from tools.tests.metadata_contract import assert_metadata_contract
from tools.sqlite_inspect import (
    MAX_FILE_BYTES,
    InspectionError,
    _Budget,
    _Reader,
    _Snapshot,
    inspect_snapshot,
)

WEIRD = 'odd\'"; DROP TABLE parents; --'
SECRET = "PRIVATE_SYNTHETIC_ROW_VALUE_NOT_FOR_DEFAULT_OUTPUT"
DEFAULT_SECRET = "PRIVATE_SYNTHETIC_DEFAULT_NOT_FOR_OUTPUT"


def quoted(value):
    return '"' + value.replace('"', '""') + '"'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture(path):
    con = sqlite3.connect(path)
    try:
        con.execute("CREATE TABLE parents (id INTEGER PRIMARY KEY, note TEXT DEFAULT '" + DEFAULT_SECRET + "')")
        con.execute("""CREATE TABLE children (
            id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES parents(id),
            contact TEXT, payload BLOB, large INTEGER, ratio REAL, long_text TEXT,
            generated TEXT GENERATED ALWAYS AS (contact || 'generated') VIRTUAL
        )""")
        con.execute("CREATE INDEX idx_child_contact ON children(contact)")
        con.execute("CREATE INDEX idx_child_expression ON children(lower(contact)) WHERE contact IS NOT NULL")
        con.execute("CREATE VIEW child_view AS SELECT contact FROM children")
        con.execute("CREATE TABLE dangling (ref INTEGER REFERENCES absent_target(id))")
        con.execute("CREATE TABLE strict_data (x ANY) STRICT")
        con.execute("CREATE TABLE " + quoted(WEIRD) + " (" + quoted('weird"column') + " TEXT)")
        con.execute("INSERT INTO " + quoted(WEIRD) + " VALUES (?)", ("synthetic weird identifier data",))
        con.execute("INSERT INTO parents(id,note) VALUES (?,?)", (1, SECRET + "_PARENT"))
        con.execute("INSERT INTO children(id,parent_id,contact,payload,large,ratio,long_text) VALUES (?,?,?,?,?,?,?)",
                    (1, 1, SECRET, b"synthetic blob", 9007199254740993, float("inf"), "x" * 300))
        con.execute("CREATE TABLE many_rows(id INTEGER PRIMARY KEY)")
        con.executemany("INSERT INTO many_rows(id) VALUES (?)", ((i,) for i in range(1, 31)))
        # Exercise a real virtual table and its real shadow tables, not mock labels.
        con.execute("CREATE VIRTUAL TABLE search_index USING fts5(content)")
        con.execute("INSERT INTO search_index(content) VALUES (?)", (SECRET + "_FTS",))
        con.commit()
    finally:
        con.close()


class SQLiteInspectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = Path(self.tmp.name).resolve()
        self.path = self.directory / "trusted.sqlite"
        fixture(self.path)
        self.before = digest(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def inspect(self, **kwargs):
        return inspect_snapshot(self.path, trusted_offline_snapshot=True, **kwargs)

    def test_metadata_no_rows_defaults_or_schema_expressions(self):
        report = self.inspect()
        data = json.dumps(report)
        self.assertEqual(report["kind"], "trusted_local_sqlite_snapshot_metadata")
        self.assertFalse(report["row_values_included"])
        self.assertIsNone(report["preview"])
        assert_metadata_contract(self, ok.stdout, "SQLite")
        preview = subprocess.run(cmd + ["--trusted-offline-snapshot", "--table", "parents", "--include-row-values", "--limit", "1"],capture_output=True,text=True,check=False,timeout=15)
        self.assertEqual(preview.returncode,0,preview.stderr)
        assert_metadata_contract(self,preview.stdout,"SQLite",reject=True)
        self.assertEqual(report["ordinary_table_count"], 6)
        self.assertEqual(report["inspected_table_count"], 6)
        self.assertGreaterEqual(report["excluded_schema_objects"]["internal"], 1)
        self.assertEqual(report["excluded_schema_objects"]["view"], 1)
        self.assertEqual(report["excluded_schema_objects"]["virtual"], 1)
        self.assertGreater(report["excluded_schema_objects"]["shadow"], 0)
        self.assertNotIn(SECRET, data)
        self.assertNotIn(DEFAULT_SECRET, data)
        self.assertNotIn("synthetic blob", data)
        self.assertNotIn("search_index_", data)
        self.assertNotIn("child_view", data)
        self.assertNotIn("lower(contact)", data)
        self.assertNotIn(str(self.path), data)
        self.assertEqual(digest(self.path), self.before)
        tables = {t["name"]: t for t in report["tables"]}
        parent_note = next(c for c in tables["parents"]["columns"] if c["name"] == "note")
        self.assertTrue(parent_note["default_present"])
        fk = tables["children"]["foreign_keys"][0]
        self.assertEqual(fk["referenced_table"], "parents")
        self.assertEqual(fk["from_column"], "parent_id")
        self.assertEqual(fk["to_column"], "id")
        self.assertTrue(fk["target_in_scope"])
        missing = tables["dangling"]["foreign_keys"][0]
        self.assertFalse(missing["target_in_scope"])
        self.assertIsNone(missing["referenced_table"])
        expr = next(i for i in tables["children"]["indexes"] if i["name"] == "idx_child_expression")
        self.assertTrue(expr["partial"])
        self.assertTrue(any(c["kind"] == "expression" and c["column"] is None for c in expr["columns"]))
        self.assertEqual(tables["strict_data"]["columns"][0]["type_affinity_hint"], "ANY")

    def test_selected_table_metadata_and_opt_in_preview(self):
        meta = self.inspect(table="children")
        self.assertEqual(meta["ordinary_table_count"], 6)
        self.assertEqual(meta["inspected_table_count"], 1)
        self.assertIsNone(meta["preview"])
        self.assertNotIn(SECRET, json.dumps(meta))
        report = self.inspect(table="children", include_row_values=True, limit=25)
        self.assertTrue(report["row_values_included"])
        preview = report["preview"]
        self.assertEqual(preview["row_count"], 1)
        self.assertFalse(preview["may_have_more_rows"])
        self.assertNotIn("generated", preview["columns"])
        many = self.inspect(table="many_rows", include_row_values=True, limit=25)["preview"]
        self.assertEqual(many["row_count"], 25)
        self.assertTrue(many["may_have_more_rows"])
        # The query has no ORDER BY; this fixture has one child row.
        columns = preview["columns"]
        rows = [dict(zip(columns, row)) for row in preview["rows"]]
        row = next(r for r in rows if r["id"] == {"type": "integer", "value": "1"})
        self.assertEqual(row["contact"], {"type": "text", "value": SECRET})
        self.assertEqual(row["large"], {"type": "integer", "value": "9007199254740993"})
        self.assertEqual(row["payload"], {"type": "blob", "omitted": True, "size_bytes": 14})
        self.assertEqual(row["long_text"], {"type": "text", "omitted": True, "size_bytes": 300})
        self.assertEqual(row["ratio"], {"type": "real", "omitted": True})
        self.assertEqual(digest(self.path), self.before)

    def test_quoted_names_and_invalid_selection(self):
        out = self.inspect(table=WEIRD, include_row_values=True, limit=1)
        self.assertEqual(out["preview"]["columns"], ['weird"column'])
        self.assertEqual(out["preview"]["rows"][0][0]["value"], "synthetic weird identifier data")
        for name in ("parents'; DROP TABLE children; --", "child_view", "search_index", "search_index_data", "sqlite_schema", "missing"):
            with self.subTest(name=name):
                with self.assertRaises(InspectionError) as failure:
                    self.inspect(table=name, include_row_values=True)
                self.assertNotIn(name, str(failure.exception))
        self.assertEqual(digest(self.path), self.before)
        self.assertEqual(self.inspect()["ordinary_table_count"], 6)

    def test_confirmation_and_limits_required(self):
        with self.assertRaisesRegex(InspectionError, "Confirm"):
            inspect_snapshot(self.path)
        with self.assertRaisesRegex(InspectionError, "explicit"):
            self.inspect(include_row_values=True)
        for limit in (0, 26, True, "25"):
            with self.assertRaisesRegex(InspectionError, "1 to 25"):
                self.inspect(table="parents", include_row_values=True, limit=limit)

    def test_policy_default_deny_and_readonly_layers(self):
        with _Snapshot(self.path) as snapshot:
            with _Reader(snapshot) as reader:
                reader.list_tables()
                reader.metadata("parents")
                reader.preview("parents", 1)
                con = reader.con
                for sql in (
                    "INSERT INTO parents(id) VALUES (2)",
                    "DELETE FROM parents",
                    "DROP TABLE children",
                    "ATTACH DATABASE ':memory:' AS extra",
                    "PRAGMA query_only=OFF",
                    "PRAGMA main.table_list",
                    "SELECT id,note FROM parents LIMIT 1",
                    "SELECT load_extension('unsupported')",
                ):
                    with self.subTest(sql=sql):
                        with self.assertRaises(sqlite3.Error):
                            con.execute(sql)
                self.assertEqual(reader.policy.pragma, None)
                self.assertEqual(reader.policy.preview, None)
                # Active preview permits only exactly scoped read columns.
                reader.policy.preview = ("parents", frozenset({"id"}))
                # Trace only this known synthetic fixture if the narrow policy fails.
                denied_actions = []
                def trace(action, first, second, db, source):
                    decision = reader.policy(action, first, second, db, source)
                    if decision != sqlite3.SQLITE_OK:
                        denied_actions.append((action, first, second, db, source))
                    return decision
                con.set_authorizer(trace)
                try:
                    try:
                        row = con.execute("SELECT id FROM main.parents LIMIT 1").fetchone()
                    except sqlite3.Error:
                        self.fail(f"Synthetic rowid-alias authorizer denial: {denied_actions}")
                    self.assertEqual(row, (1,))
                    self.assertEqual(reader.policy(sqlite3.SQLITE_READ, "parents", "", None, None), sqlite3.SQLITE_OK)
                    self.assertEqual(reader.policy(sqlite3.SQLITE_READ, "children", "", None, None), sqlite3.SQLITE_DENY)
                    self.assertEqual(reader.policy(sqlite3.SQLITE_READ, "parents", "note", "main", None), sqlite3.SQLITE_DENY)
                    self.assertEqual(reader.policy(sqlite3.SQLITE_READ, "parents", "id", "temp", None), sqlite3.SQLITE_DENY)
                    with self.assertRaises(sqlite3.Error):
                        con.execute("SELECT note FROM main.parents LIMIT 1")
                    with self.assertRaises(sqlite3.Error):
                        con.execute("DELETE FROM main.parents")
                finally:
                    reader.policy.preview = None
                    con.set_authorizer(reader.policy)
                # Verify other independent connection controls on this disposable fixture.
                con.set_authorizer(None)
                self.assertEqual(con.execute("PRAGMA query_only").fetchone(), (1,))
                self.assertEqual(con.execute("PRAGMA trusted_schema").fetchone(), (0,))
                with self.assertRaises(sqlite3.Error):
                    con.execute("INSERT INTO parents(id) VALUES (2)")
                con.execute("PRAGMA query_only=OFF")
                with self.assertRaises(sqlite3.Error):
                    con.execute("INSERT INTO parents(id) VALUES (2)")  # immutable URI still read-only
        self.assertEqual(digest(self.path), self.before)

    def test_actual_progress_budget_and_deadline(self):
        with _Snapshot(self.path) as snapshot:
            with self.assertRaisesRegex(InspectionError, "budget"):
                with _Reader(snapshot, budget=_Budget(seconds=10, max_callbacks=1), progress_interval=1) as reader:
                    reader.list_tables()
        with _Snapshot(self.path) as snapshot:
            with self.assertRaisesRegex(InspectionError, "budget"):
                with _Reader(snapshot, budget=_Budget(seconds=0)) as reader:
                    reader.list_tables()
        self.assertEqual(digest(self.path), self.before)

    def test_symlink_path_parent_and_sidecars(self):
        symlink = self.directory / "link.sqlite"
        symlink.symlink_to(self.path)
        with self.assertRaises(InspectionError):
            inspect_snapshot(symlink, trusted_offline_snapshot=True)
        folder = self.directory / "real"
        folder.mkdir()
        inside = folder / "nested.sqlite"
        inside.write_bytes(self.path.read_bytes())
        alias = self.directory / "alias"
        alias.symlink_to(folder, target_is_directory=True)
        with self.assertRaises(InspectionError):
            inspect_snapshot(alias / "nested.sqlite", trusted_offline_snapshot=True)
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(self.path) + suffix)
            sidecar.write_bytes(b"")
            try:
                with self.assertRaisesRegex(InspectionError, "sidecar"):
                    self.inspect()
            finally:
                sidecar.unlink()
        dangling = Path(str(self.path) + "-wal")
        dangling.symlink_to(self.directory / "notfound")
        with self.assertRaisesRegex(InspectionError, "sidecar"):
            self.inspect()

    def test_wal_header_live_sidecar_and_file_size(self):
        wal = self.directory / "walformat.sqlite"
        con = sqlite3.connect(wal)
        try:
            self.assertEqual(con.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
            con.execute("CREATE TABLE a(x)")
            con.commit()
            with self.assertRaisesRegex(InspectionError, "sidecar"):
                inspect_snapshot(wal, trusted_offline_snapshot=True)
        finally:
            con.close()
        self.assertEqual(wal.read_bytes()[18:20], b"\x02\x02")
        with self.assertRaisesRegex(InspectionError, "WAL-mode"):
            inspect_snapshot(wal, trusted_offline_snapshot=True)
        huge = self.directory / "oversize.sqlite"
        with huge.open("wb") as file:
            file.truncate(MAX_FILE_BYTES + 1)
        with self.assertRaisesRegex(InspectionError, "64 MiB"):
            inspect_snapshot(huge, trusted_offline_snapshot=True)
        invalid = self.directory / "invalid.sqlite"
        invalid.write_bytes(b"x" * 4096)
        with self.assertRaisesRegex(InspectionError, "header"):
            inspect_snapshot(invalid, trusted_offline_snapshot=True)

    def test_file_uri_characters_do_not_change_open_mode(self):
        odd_path = self.directory / "odd?mode=rw#file.sqlite"
        odd_path.write_bytes(self.path.read_bytes())
        report = inspect_snapshot(odd_path, trusted_offline_snapshot=True, table="parents")
        self.assertEqual(report["inspected_table_count"], 1)
        self.assertNotIn("mode=rw", json.dumps(report))
        self.assertEqual(digest(odd_path), self.before)

    def test_snapshot_change_detection(self):
        copy = self.directory / "mutable.sqlite"
        copy.write_bytes(self.path.read_bytes())
        with _Snapshot(copy) as snapshot:
            # Synthetic file only; demonstrate that the inspector rejects changed identity/stat.
            os.utime(copy, ns=(copy.stat().st_atime_ns, copy.stat().st_mtime_ns - 1_000_000))
            with self.assertRaisesRegex(InspectionError, "changed"):
                snapshot.verify()

    def test_real_cli_sanitized_and_no_preview_without_opt_in(self):
        cmd = [sys.executable, "-m", "tools.sqlite_inspect", "--db", str(self.path)]
        denied = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=15)
        self.assertEqual(denied.returncode, 2)
        self.assertNotIn(str(self.path), denied.stderr)
        ok = subprocess.run(cmd + ["--trusted-offline-snapshot", "--table", "parents"],
                            capture_output=True, text=True, check=False, timeout=15)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        report = json.loads(ok.stdout)
        self.assertIsNone(report["preview"])
        self.assertNotIn(SECRET, ok.stdout)
        bad_arg = subprocess.run(cmd + ["--trusted-offline-snapshot", "--PRIVATE_SYNTHETIC_VALUE"],
                                 capture_output=True, text=True, check=False, timeout=15)
        self.assertEqual(bad_arg.returncode, 2)
        self.assertNotIn("PRIVATE_SYNTHETIC_VALUE", bad_arg.stderr)


if __name__ == "__main__":
    unittest.main()
