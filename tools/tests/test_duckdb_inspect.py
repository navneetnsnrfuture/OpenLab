import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from tools.tests.metadata_contract import assert_metadata_contract
from tools.duckdb_inspect import InspectError, CONFIG, _guard, _open, _type_family, inspect_snapshot


class ValidationTests(unittest.TestCase):
    def test_type_families_no_raw_values(self):
        for raw,expected in [("VARCHAR","VARCHAR"),("DECIMAL(10, 2)","DECIMAL"),
              ("ENUM('private-sentinel')","ENUM"),("STRUCT(secret VARCHAR)","STRUCT"),
              ("VARCHAR[]","ARRAY"),("unknown-private-sentinel","OTHER")]:
            self.assertEqual(_type_family(raw),expected)

    def test_path_and_sidecar_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            f=Path(temp,"snapshot.duckdb")
            f.write_bytes(b"\x00"*8+b"DUCK"+b"\x00"*16)
            with _guard(str(f)) as verify:
                verify()
            link=Path(temp,"link.duckdb")
            link.symlink_to(f)
            for invalid in (link, f.parent/".."/f.parent.name/f.name):
                with self.assertRaises(InspectError):
                    with _guard(str(invalid)):
                        pass
            hard=Path(temp,"hard.duckdb")
            os.link(f,hard)
            with self.assertRaises(InspectError):
                with _guard(str(f)):
                    pass
            hard.unlink()
            wal=Path(str(f)+".wal")
            wal.symlink_to(Path(temp,"missing"))
            with self.assertRaises(InspectError):
                with _guard(str(f)):
                    pass
            wal.unlink()
            Path(str(f)+".tmp").mkdir()
            with self.assertRaises(InspectError):
                with _guard(str(f)):
                    pass

    def test_guard_detects_changes_and_size(self):
        with tempfile.TemporaryDirectory() as temp:
            f=Path(temp,"snapshot.duckdb")
            f.write_bytes(b"\x00"*8+b"DUCK"+b"\x00"*16)
            with self.assertRaises(InspectError):
                with _guard(str(f)):
                    with f.open("ab") as stream:
                        stream.write(b"changed")
            with f.open("r+b") as stream:
                stream.truncate(64*1024*1024+1)
            with self.assertRaises(InspectError):
                with _guard(str(f)):
                    pass

    def test_confirmation_env_and_invalid_cli_redacted(self):
        with self.assertRaises(InspectError):
            inspect_snapshot("/missing",False)
        with patch.dict(os.environ,{"DUCKDB_SECRET":"private-sentinel"},clear=True):
            with self.assertRaises(InspectError) as e:
                inspect_snapshot("/missing",True)
            self.assertNotIn("private-sentinel",str(e.exception))
        run=subprocess.run([sys.executable,"-m","tools.duckdb_inspect","--query",
                           "private-sentinel"],capture_output=True,text=True)
        self.assertEqual(run.returncode,2)
        self.assertNotIn("private-sentinel",run.stderr)


@unittest.skipUnless(os.environ.get("OPENLAB_DUCKDB_TEST")=="1","Dedicated synthetic fixture only")
class RealDuckDBTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import duckdb
        cls.driver=duckdb
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.path=str(Path(cls.temp.name,"snapshot.duckdb"))
        cls.external=Path(cls.temp.name,"external.csv")
        cls.external.write_text("id,value\n1,private_external_sentinel\n")
        with duckdb.connect(cls.path) as conn:
            conn.execute("CREATE SCHEMA app")
            conn.execute("CREATE TABLE app.parent(id INTEGER PRIMARY KEY, secret VARCHAR DEFAULT 'private_default_sentinel')")
            conn.execute("INSERT INTO app.parent VALUES (1,'private_row_sentinel')")
            conn.execute("CREATE TABLE app.child(id INTEGER, parent_id INTEGER REFERENCES app.parent(id), n INTEGER GENERATED ALWAYS AS (id+1) VIRTUAL)")
            conn.execute("CREATE INDEX child_idx ON app.child(parent_id)")
            conn.execute("CREATE TABLE app.enum_table(status ENUM('private_enum_sentinel','other'))")
            conn.execute("CREATE VIEW app.ordinary_view AS SELECT * FROM app.parent")
            # This synthetic CSV is valid while the view is created; delete it before review.
            escaped=str(cls.external).replace("'","''")
            conn.execute("CREATE VIEW app.external_view AS SELECT * FROM read_csv_auto('"+escaped+"')")
            conn.execute("CREATE MACRO main.duckdb_tables() AS TABLE SELECT 'private_macro_sentinel' AS bogus")
            conn.execute("CHECKPOINT")
        cls.external.unlink()

    def inspect(self):
        with patch.dict(os.environ,{},clear=True):
            return inspect_snapshot(self.path,True)

    def test_real_catalog_only_and_no_private_definitions(self):
        data=self.inspect()
        tables={t["name"]:t for t in data["tables"]}
        self.assertEqual(set(tables),{"parent","child","enum_table"})
        self.assertTrue(tables["parent"]["has_primary_key"])
        self.assertEqual(tables["child"]["secondary_indexes"],[{"name":"child_idx","unique":False}])
        generated=next(c for c in tables["child"]["columns"] if c["name"]=="n")
        self.assertTrue(generated["generated"])
        self.assertEqual(tables["enum_table"]["columns"][0]["type_family"],"ENUM")
        raw=json.dumps(data)
        for forbidden in ("private_row_sentinel","private_default_sentinel","private_enum_sentinel",
                          "private_external_sentinel","private_macro_sentinel","ordinary_view","external_view",
                          self.path,str(self.external)):
            self.assertNotIn(forbidden,raw)

    def test_effective_allowlists(self):
        with self.driver.connect(self.path,read_only=True,config=CONFIG) as conn:
            paths=conn.execute("SELECT system.main.current_setting('allowed_paths'), system.main.current_setting('allowed_directories')").fetchone()
            self.assertEqual(set(paths[0]),{self.path,self.path+'.wal',self.path+'.wal.recovery',self.path+'.wal.checkpoint'})
            self.assertEqual(set(paths[1]),{self.path+'.tmp/'})

    def test_verified_config_readonly_external_access(self):
        with _open(self.path) as conn:
            with self.assertRaises(self.driver.Error):
                conn.execute("INSERT INTO app.parent VALUES (2,'forbidden')")
            # Recreate a synthetic file for an explicit external scan denial test.
            self.external.write_text("id\n1\n")
            try:
                path=str(self.external).replace("'","''")
                with self.assertRaises(self.driver.Error):
                    conn.execute("SELECT * FROM read_csv_auto('"+path+"')").fetchall()
                with self.assertRaises(self.driver.Error):
                    conn.execute("ATTACH '"+path+".duckdb' AS forbidden")
                self.assertFalse(Path(path+".duckdb").exists())
                with self.assertRaises(self.driver.Error):
                    conn.execute("LOAD httpfs")
                with self.assertRaises(self.driver.Error):
                    conn.execute("SET enable_external_access=true")
            finally:
                self.external.unlink()
        self.assertFalse(Path(self.path+".wal").exists())
        self.assertFalse(Path(self.path+".tmp").exists())

    def test_actual_output_and_table_limit(self):
        with patch("tools.duckdb_inspect.MAX_OUTPUT",1),self.assertRaises(InspectError):
            self.inspect()
        path=str(Path(self.temp.name,"capped.duckdb"))
        with self.driver.connect(path) as db:
            for i in range(101):
                db.execute("CREATE TABLE table_"+str(i)+"(id INTEGER)")
            db.execute("CHECKPOINT")
        with self.assertRaisesRegex(InspectError,"Catalog metadata limit"):
            inspect_snapshot(path,True)

    def test_actual_cli(self):
        env={k:v for k,v in os.environ.items() if not k.upper().startswith("DUCKDB")}
        p=subprocess.run([sys.executable,"-m","tools.duckdb_inspect","--db",self.path,
                          "--trusted-offline-snapshot"],capture_output=True,text=True,env=env,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["mode"],"local_duckdb_snapshot_metadata_only")
        assert_metadata_contract(self, p.stdout, "DuckDB")


if __name__=="__main__":
    unittest.main()
