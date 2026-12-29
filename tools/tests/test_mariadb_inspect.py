import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from tools.tests.metadata_contract import assert_metadata_contract
from tools.mariadb_inspect import InspectError, _start_read_only, _validate_grants, inspect_database, read_password_file, validate


class ValidationTests(unittest.TestCase):
    def test_input_and_env(self):
        with patch.dict(os.environ, {}, clear=True):
            validate("fixturedb", "reader", 53306)
            for vals in [("mysql://x", "reader", 3306), ("fixturedb", "x';--", 3306),
                         ("mysql", "reader", 3306), ("fixturedb", "reader", True)]:
                with self.subTest(vals=vals), self.assertRaises(InspectError):
                    validate(*vals)
        with patch.dict(os.environ, {"MYSQL_PWD":"private-sentinel"}, clear=True):
            with self.assertRaises(InspectError) as e:
                validate("fixturedb", "reader", 53306)
            self.assertNotIn("private-sentinel", str(e.exception))

    def test_secure_password_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp,"pw")
            path.write_text("fixture-synthetic\n")
            path.chmod(0o600)
            self.assertEqual(read_password_file(str(path)), "fixture-synthetic")
            link=Path(temp,"link")
            link.symlink_to(path)
            for invalid in (link,path.parent/".."/path.parent.name/path.name):
                with self.assertRaises(InspectError):
                    read_password_file(str(invalid))
            path.chmod(0o644)
            with self.assertRaises(InspectError):
                read_password_file(str(path))
            path.chmod(0o600)
            path.write_bytes(b"x"*4097)
            with self.assertRaises(InspectError):
                read_password_file(str(path))

    def test_strict_grants_no_hash_echo(self):
        account="\x60reader\x60@\x60127.0.0.1\x60"
        usage=("GRANT USAGE ON *.* TO "+account+" IDENTIFIED BY PASSWORD '*"+"A"*40+"'",)
        good=("GRANT SELECT ON \x60fixturedb\x60.\x60parent\x60 TO "+account,)
        self.assertEqual(_validate_grants((usage,good),"fixturedb","reader"),{"parent"})
        for bad in ["GRANT SELECT ON *.* TO "+account,
                    "GRANT SELECT ON \x60fixturedb\x60.* TO "+account,
                    good[0]+" WITH GRANT OPTION",
                    "GRANT UPDATE ON \x60fixturedb\x60.\x60parent\x60 TO "+account,
                    "GRANT \x60elevated\x60 TO "+account,
                    "GRANT SELECT ON \x60other\x60.\x60parent\x60 TO "+account]:
            with self.subTest(bad=bad),self.assertRaises(InspectError) as e:
                _validate_grants((usage,good,(bad,)),"fixturedb","reader")
            self.assertNotIn("A"*40,str(e.exception))

    def test_invalid_cli_redacted(self):
        p=subprocess.run([sys.executable,"-m","tools.mariadb_inspect","--password",
                         "private-sentinel"],capture_output=True,text=True)
        self.assertEqual(p.returncode,2)
        self.assertNotIn("private-sentinel",p.stderr)


@unittest.skipUnless(os.environ.get("OPENLAB_MARIADB_TEST")=="1","Dedicated ephemeral CI fixture only")
class LocalMariaDBTests(unittest.TestCase):
    PORT=53306
    PASSWORD="fixture-password-only"

    @classmethod
    def setUpClass(cls):
        import pymysql
        cls.driver=pymysql
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.password_file=Path(cls.temp.name,"password")
        cls.password_file.write_text(cls.PASSWORD+"\n")
        cls.password_file.chmod(0o600)
        with cls.connect("root",database=None) as db:
            with db.cursor() as cur:
                statements=[
                    "CREATE DATABASE fixturedb",
                    "CREATE DATABASE otherdb",
                    "CREATE TABLE fixturedb.parent(id INT PRIMARY KEY, secret VARCHAR(80) DEFAULT 'private_default') ENGINE=InnoDB",
                    "CREATE TABLE fixturedb.child(id INT PRIMARY KEY, parent_id INT, hidden VARCHAR(80), FOREIGN KEY (parent_id) REFERENCES fixturedb.parent(id), INDEX hidden_idx(hidden(4))) ENGINE=InnoDB",
                    "CREATE TABLE fixturedb.hidden_table(id INT PRIMARY KEY) ENGINE=InnoDB",
                    "CREATE TABLE fixturedb.hidden_fk(id INT, FOREIGN KEY (id) REFERENCES fixturedb.hidden_table(id)) ENGINE=InnoDB",
                    "CREATE TABLE fixturedb.unhandled(id INT) ENGINE=MyISAM",
                    "CREATE VIEW fixturedb.v AS SELECT * FROM fixturedb.child",
                    "CREATE TABLE otherdb.t(id INT)",
                    "INSERT INTO fixturedb.parent(id,secret) VALUES (1,'private_row_sentinel')",
                    "INSERT INTO fixturedb.child VALUES (1,1,'private_row_sentinel')",
                    "CREATE ROLE fixture_role",
                    "GRANT SELECT ON fixturedb.parent TO fixture_role",
                ]
                for account in ("reader","writer","broad","denied","memberreader","otherreader","globalreader","grantreader","columnreader"):
                    statements.append("CREATE USER '"+account+"'@'127.0.0.1' IDENTIFIED BY 'fixture-password-only'")
                for table in ("parent","child","hidden_fk","v","unhandled"):
                    statements.append("GRANT SELECT ON fixturedb."+table+" TO 'reader'@'127.0.0.1'")
                statements.extend([
                    "GRANT SELECT,UPDATE ON fixturedb.parent TO 'writer'@'127.0.0.1'",
                    "GRANT SELECT ON fixturedb.* TO 'broad'@'127.0.0.1'",
                    "GRANT SELECT ON fixturedb.parent TO 'memberreader'@'127.0.0.1'",
                    "GRANT fixture_role TO 'memberreader'@'127.0.0.1'",
                    "GRANT SELECT ON fixturedb.parent TO 'otherreader'@'127.0.0.1'",
                    "GRANT SELECT ON otherdb.t TO 'otherreader'@'127.0.0.1'",
                    "GRANT SELECT ON *.* TO 'globalreader'@'127.0.0.1'",
                    "GRANT SELECT ON fixturedb.parent TO 'grantreader'@'127.0.0.1' WITH GRANT OPTION",
                    "GRANT SELECT (id) ON fixturedb.parent TO 'columnreader'@'127.0.0.1'",
                ])
                for sql in statements:
                    cur.execute(sql)

    @classmethod
    def connect(cls,user,database="fixturedb"):
        return cls.driver.connect(host="127.0.0.1",port=cls.PORT,user=user,
            password=cls.PASSWORD,database=database,autocommit=True,
            connect_timeout=3,ssl_disabled=True,local_infile=False)

    def inspect(self,user="reader",database="fixturedb"):
        with patch.dict(os.environ, {}, clear=True):
            return inspect_database(database,user,str(self.password_file),self.PORT)

    def test_actual_metadata_and_exclusions(self):
        report=self.inspect()
        tables={t["name"]:t for t in report["tables"]}
        self.assertEqual(set(tables),{"parent","child","hidden_fk"})
        self.assertEqual(tables["child"]["foreign_keys"][0]["target"],"parent")
        self.assertEqual(tables["hidden_fk"]["foreign_keys"],[])
        indexes={i["name"]:i for i in tables["child"]["indexes"]}
        self.assertEqual(indexes["hidden_idx"]["keys"][0]["prefix_length"],4)
        raw=json.dumps(report)
        for s in ("private_default","private_row_sentinel","hidden_table","fixture-password-only","127.0.0.1"):
            self.assertNotIn(s,raw)

    def test_denied_broad_roles(self):
        for user in ("root","writer","broad","denied","memberreader","otherreader","globalreader","grantreader","columnreader"):
            with self.subTest(user=user),self.assertRaises(InspectError):
                self.inspect(user)

    def test_public_grants_fail_closed(self):
        with self.connect("root") as db:
            with db.cursor() as cur:
                cur.execute("GRANT SELECT ON fixturedb.hidden_table TO PUBLIC")
                try:
                    with self.assertRaises(InspectError):
                        self.inspect()
                finally:
                    cur.execute("REVOKE SELECT ON fixturedb.hidden_table FROM PUBLIC")

    def test_read_only_session_and_role_write_denial(self):
        with self.connect("writer") as db:
            with db.cursor() as cur:
                _start_read_only(cur)
                with self.assertRaises(self.driver.MySQLError) as e:
                    cur.execute("UPDATE fixturedb.parent SET secret='changed'")
                self.assertEqual(e.exception.args[0],1792)
            db.rollback()
        with self.connect("reader") as db:
            with db.cursor() as cur:
                with self.assertRaises(self.driver.MySQLError) as e:
                    cur.execute("UPDATE fixturedb.parent SET secret='changed'")
                self.assertEqual(e.exception.args[0],1142)

    def test_actual_cli_loopback(self):
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("MYSQL","MARIADB"))}
        run=subprocess.run([sys.executable,"-m","tools.mariadb_inspect","--database","fixturedb",
            "--user","reader","--password-file",str(self.password_file),"--port",str(self.PORT)],
            capture_output=True,text=True,env=env,timeout=15)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertEqual(json.loads(run.stdout)["mode"],"local_mariadb_metadata_only")
        assert_metadata_contract(self, run.stdout, "MariaDB")

    def test_missing_database_redacted(self):
        with self.assertRaises(InspectError) as e:
            self.inspect(database="missingdb")
        self.assertNotIn("missingdb",str(e.exception))


if __name__=="__main__":
    unittest.main()
