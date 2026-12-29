import json,os,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tools.migration_readiness import CompareError, compare_reports, read_report


def pg_col(name,kind="int4",nullable=False):
    return {"name":name,"ordinal":1,"type":kind,"type_schema":"pg_catalog","nullable":nullable,"generated":False}


def my_col(name,kind="int",nullable=False):
    return {"name":name,"ordinal":1,"type":kind,"nullable":nullable,"generated":False}


def pg_index(cols):
    return {"name":"pg_idx","unique":False,"primary":False,"valid":True,"partial":False,
            "keys":[{"column":c,"expression":False,"included":False} for c in cols]}


def my_index(cols,prefix=None):
    return {"name":"my_idx","unique":False,"primary":False,"type":"BTREE",
            "keys":[{"column":c,"sequence":i+1,"prefix_length":prefix,"expression":False} for i,c in enumerate(cols)]}


def fk(target):
    return {"name":"fk","target":target,"columns":["parent_id"],"target_columns":["id"]}


def fixture_reports():
    source={"version":1,"mode":"local_metadata_only","schema":"app",
        "tables":[{"name":"parent","columns":[pg_col("id")],"indexes":[],"foreign_keys":[]},
                  {"name":"child","columns":[pg_col("id"),pg_col("parent_id"),pg_col("note","text",True),
                                               {**pg_col("custom","custom-secret-type"),"type_schema":"custom"}],
                   "indexes":[pg_index(["parent_id"])],"foreign_keys":[fk("parent")]}]}
    target={"version":1,"mode":"local_mysql_metadata_only",
        "tables":[{"name":"parent2","columns":[my_col("id","bigint")],"indexes":[],"foreign_keys":[]},
                  {"name":"child2","columns":[my_col("id","int"),my_col("parent_id","int"),
                                               my_col("note","varchar"),my_col("extra","json")],
                   "indexes":[my_index(["parent_id"]),my_index(["note"],prefix=4)],
                   "foreign_keys":[fk("parent2")]}]}
    mapping=[{"source":{"schema":"app","name":"parent"},"target":{"schema":None,"name":"parent2"}},
             {"source":{"schema":"app","name":"child"},"target":{"schema":None,"name":"child2"}}]
    return source,target,mapping


class ComparisonTests(unittest.TestCase):
    def test_explicit_mapped_detailed_shapes_and_unknown(self):
        source,target,mapping=fixture_reports()
        report=compare_reports(source,target,mapping)
        self.assertEqual(report["status"],"manual_review_required")
        self.assertEqual(report["paired_table_count"],2)
        child=next(t for t in report["tables"] if t["source"]["name"]=="child")
        self.assertEqual(child["source_only_reported_columns"],["custom"])
        self.assertEqual(child["target_only_reported_columns"],["extra"])
        note=next(c for c in child["common_columns"] if c["name"]=="note")
        self.assertEqual(note["family_status"],"same_reported_value_not_equivalence")
        self.assertEqual(note["nullable_status"],"different_reported_value_review")
        self.assertEqual(child["indexes"]["matching_shape_count"],1)
        self.assertEqual(child["indexes"]["target_uncompared_complex_indexes"],1)
        self.assertEqual(child["foreign_keys"]["matching_shape_count"],1)
        self.assertNotIn("custom-secret-type",json.dumps(report))
        self.assertNotIn("pg_idx",json.dumps(report))

    def test_unknown_schema_and_exact_matching(self):
        source,target,mapping=fixture_reports()
        self.assertEqual(compare_reports(source,target)["paired_table_count"],0)
        self.assertEqual(compare_reports(target,target)["paired_table_count"],0)
        self.assertEqual(compare_reports(source,source)["paired_table_count"],2)
        with self.assertRaises(CompareError):
            compare_reports(source,target,mapping+[mapping[0]])

    def test_not_equivalent_missing_relationship_and_unsupported(self):
        src,dst,mapping=fixture_reports()
        dst["mode"]="local_mariadb_metadata_only"
        dst["tables"][1]["foreign_keys"]=[]
        dst["tables"][1]["columns"][1]["type"]="blob"
        dst["tables"][1]["indexes"]=[]
        report=compare_reports(src,dst,mapping)
        child=next(t for t in report["tables"] if t["source"]["name"]=="child")
        self.assertEqual(len(child["indexes"]["source_shapes_not_reported_in_target"]),1)
        self.assertEqual(len(child["foreign_keys"]["source_relationships_not_reported_in_target"]),1)
        col=next(c for c in child["common_columns"] if c["name"]=="parent_id")
        self.assertEqual(col["family_status"],"different_reported_value_review")

    def test_clickhouse_unknown_structure_and_type(self):
        src,_,_=fixture_reports()
        dst={"version":1,"mode":"local_clickhouse_metadata_only","tables":[
            {"name":"parent","engine":"MergeTree","columns":[{"name":"id","type_family":"Nullable",
               "default_kind":None,"primary_key":True}]}]}
        report=compare_reports(src,dst,[{"source":{"schema":"app","name":"parent"},
                                      "target":{"schema":None,"name":"parent"}}])
        table=report["tables"][0]
        self.assertEqual(table["common_columns"][0]["family_status"],"unknown_review")
        self.assertEqual(table["indexes"]["status"],"unknown_key_shapes")
        self.assertEqual(table["foreign_keys"]["status"],"unknown_relation_metadata")
        self.assertEqual(table["target_engine_features"]["storage_engine"],"MergeTree")

    def test_malformed_and_row_report_rejected(self):
        src,dst,mapping=fixture_reports()
        dst["rows"]=[["private-sentinel"]]
        with self.assertRaises(CompareError):
            compare_reports(src,dst,mapping)
        with self.assertRaises(CompareError):
            compare_reports({"kind":"trusted_local_sqlite_snapshot_metadata","row_values_included":True,
                             "preview":{"rows":[["private-sentinel"]]},"tables":[]},src)
        del dst["rows"]
        dst["tables"][0]["columns"].append(my_col("id"))
        with self.assertRaises(CompareError):
            compare_reports(src,dst,mapping)

    def test_output_limit(self):
        source,target,mapping=fixture_reports()
        with patch("tools.migration_readiness.LIMIT",100),self.assertRaises(CompareError):
            compare_reports(source,target,mapping)

    def test_path_hash_and_actual_cli(self):
        src,dst,mapping=fixture_reports()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp,"source.json");q=Path(tmp,"target.json");m=Path(tmp,"mapping.json")
            for path,data in ((p,src),(q,dst),(m,mapping)):
                path.write_text(json.dumps(data))
            _,sha=read_report(str(p))
            run=subprocess.run([sys.executable,"-m","tools.migration_readiness","--source",str(p),
                           "--target",str(q),"--mapping",str(m)],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            out=json.loads(run.stdout)
            self.assertEqual(out["input_sha256"]["source"],sha)
            if os.environ.get("OPENLAB_MIGRATION_VIEW_CONTRACT")=="1":
                js="import fs from \"node:fs\";import {inspectMigrationReview} from \"./web/lib/migration-review-view.mjs\";let r=inspectMigrationReview(fs.readFileSync(0,\"utf8\"));if(!r.counts.paired_tables)process.exit(2);"
                checked=subprocess.run(["node","--input-type=module","-e",js],input=run.stdout,capture_output=True,text=True,timeout=10)
                self.assertEqual(checked.returncode,0,checked.stderr[:1000])
            self.assertNotIn(str(p),run.stdout)
            link=Path(tmp,"link");link.symlink_to(p)
            with self.assertRaises(CompareError):
                read_report(str(link))
            p.write_text('{"mode":1,"mode":2}')
            with self.assertRaises(CompareError):
                read_report(str(p))
            p.write_bytes(b"x"*(1_048_576+1))
            with self.assertRaises(CompareError):
                read_report(str(p))


@unittest.skipUnless(os.environ.get("OPENLAB_MIGRATION_TEST")=="1","Optional real offline fixtures only")
class ActualSnapshotReports(unittest.TestCase):
    def test_actual_sqlite_duckdb_report_comparison(self):
        import duckdb
        from tools.sqlite_inspect import inspect_snapshot as sqlite_report
        from tools.duckdb_inspect import inspect_snapshot as duck_report
        with tempfile.TemporaryDirectory() as tmp:
            sqlite_path=str(Path(tmp,"source.sqlite"))
            duck_path=str(Path(tmp,"target.duckdb"))
            with sqlite3.connect(sqlite_path) as con:
                con.execute("CREATE TABLE parent(id INTEGER PRIMARY KEY, secret TEXT DEFAULT 'private_default_sentinel')")
                con.execute("CREATE TABLE child(id INTEGER, parent_id INTEGER REFERENCES parent(id))")
                con.execute("CREATE INDEX child_idx ON child(parent_id)")
                con.execute("INSERT INTO parent VALUES (1,'private_row_sentinel')")
            con.close()
            with duckdb.connect(duck_path) as db:
                db.execute("CREATE SCHEMA app")
                db.execute("CREATE TABLE app.parent2(id BIGINT PRIMARY KEY, secret VARCHAR)")
                # Both are coarse integer family, but this engine rejects mismatched FK widths.
                with self.assertRaises(duckdb.BinderException):
                    db.execute("CREATE TABLE app.incompatible(id INTEGER REFERENCES app.parent2(id))")
                db.execute("CREATE TABLE app.child2(id INTEGER, parent_id BIGINT REFERENCES app.parent2(id))")
                db.execute("CREATE INDEX child_idx ON app.child2(parent_id)")
                db.execute("CHECKPOINT")
            src=sqlite_report(sqlite_path,trusted_offline_snapshot=True)
            dst=duck_report(duck_path,True)
            mapping=[{"source":{"schema":"main","name":"parent"},"target":{"schema":"app","name":"parent2"}},
                     {"source":{"schema":"main","name":"child"},"target":{"schema":"app","name":"child2"}}]
            report=compare_reports(src,dst,mapping)
            self.assertEqual(report["paired_table_count"],2)
            child=next(t for t in report["tables"] if t["source"]["name"]=="child")
            self.assertEqual(child["indexes"]["status"],"unknown_key_shapes")
            self.assertEqual(child["foreign_keys"]["status"],"unknown_relation_metadata")
            parent=next(t for t in report["tables"] if t["source"]["name"]=="parent")
            col=next(c for c in parent["common_columns"] if c["name"]=="id")
            self.assertEqual(col["source"]["type_basis"],"sqlite_affinity_hint")
            self.assertIsNone(col["source"]["nullable_declaration"])
            self.assertFalse(parent["source_engine_features"]["sqlite_strict"])
            self.assertTrue(parent["target_engine_features"]["duckdb_reported_primary_key"])
            self.assertNotIn("private_row_sentinel",json.dumps(report))
            self.assertNotIn("private_default_sentinel",json.dumps(report))
            partial=sqlite_report(sqlite_path,trusted_offline_snapshot=True,table="parent")
            self.assertTrue(compare_reports(partial,dst, mapping[:1])["source_scope"]["partial_table_selection"])


if __name__=="__main__":
    unittest.main()
