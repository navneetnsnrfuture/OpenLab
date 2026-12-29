import base64,http.client,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tools.tests.metadata_contract import assert_metadata_contract
from tools.clickhouse_inspect import InspectError, Transport, _type_family, _verify_grants, inspect_database,make_tls_context, read_password_file,validate


class ValidationTests(unittest.TestCase):
    def test_input_env_and_types(self):
        with patch.dict(os.environ,{},clear=True):
            validate("fixturedb","reader",58443)
            for vals in [("https://x","reader",8443),("system","reader",8443),
                         ("fixturedb","default",8443),("fixturedb","reader",True)]:
                with self.assertRaises(InspectError):
                    validate(*vals)
        with patch.dict(os.environ,{"CLICKHOUSE_PASSWORD":"private-sentinel"},clear=True):
            with self.assertRaises(InspectError) as e:
                validate("fixturedb","reader",58443)
            self.assertNotIn("private-sentinel",str(e.exception))
        self.assertEqual(_type_family("Enum8('private-sentinel'=1)"),"Enum8")
        self.assertEqual(_type_family("Tuple(private_field String)"),"Tuple")

    def test_command_boundary_without_io(self):
        t=Transport('reader','synthetic-only',None,58443,'fixturedb')
        with self.assertRaises(InspectError):
            t.query('SELECT * FROM fixturedb.ordinary',1)

    def test_path_policy(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp,"pw")
            p.write_text("synthetic-only\n")
            p.chmod(0o600)
            self.assertEqual(read_password_file(str(p)),"synthetic-only")
            link=Path(temp,"symlink")
            link.symlink_to(p)
            with self.assertRaises(InspectError):
                read_password_file(str(link))
            p.chmod(0o644)
            with self.assertRaises(InspectError):
                read_password_file(str(p))

    def test_strict_grants_parser(self):
        _verify_grants([{"g":"GRANT SHOW TABLES, SHOW COLUMNS ON fixturedb.* TO reader"}],"fixturedb","reader")
        for other in ("GRANT SELECT ON fixturedb.* TO reader","GRANT role1 TO reader",
                      "GRANT SHOW TABLES ON *.* TO reader",
                      "GRANT SHOW TABLES ON fixturedb.* TO reader WITH GRANT OPTION"):
            with self.assertRaises(InspectError):
                _verify_grants([{"g":other}],"fixturedb","reader")


@unittest.skipUnless(os.environ.get("OPENLAB_CH_TEST")=="1","Isolated synthetic fixture only")
class LocalClickHouseTests(unittest.TestCase):
    PORT=58443
    ADMIN="fixture-admin-password"
    PW="fixture-reader-password"

    @classmethod
    def query(cls,sql,user="fixtureadmin",password=None,host="127.0.0.1",ca=None):
        conn=http.client.HTTPSConnection(host,cls.PORT,context=make_tls_context(ca or cls.ca),timeout=7)
        try:
            creds=base64.b64encode((user+":"+(password or cls.ADMIN)).encode()).decode()
            conn.request("POST","/",sql.encode(),{"Authorization":"Basic "+creds})
            resp=conn.getresponse()
            body=resp.read(100000)
            return resp.status,body
        finally:
            conn.close()

    @classmethod
    def setUpClass(cls):
        cls.ca=os.environ["OPENLAB_CH_CA"]
        cls.wrong_ca=os.environ["OPENLAB_CH_WRONG_CA"]
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.pw=Path(cls.temp.name,"password")
        cls.pw.write_text(cls.PW+"\n")
        cls.pw.chmod(0o600)
        statements=[
            "CREATE DATABASE fixturedb",
            "CREATE DATABASE otherdb",
            "CREATE TABLE fixturedb.ordinary (id UInt64, secret String DEFAULT 'private_default_sentinel', status Enum8('private_enum_sentinel'=1), n UInt64 MATERIALIZED id+1) ENGINE=MergeTree ORDER BY id",
            "INSERT INTO fixturedb.ordinary(id,secret,status) VALUES (1,'private_row_sentinel','private_enum_sentinel')",
            "CREATE TABLE fixturedb.memory_table (id UInt64) ENGINE=Memory",
            "CREATE VIEW fixturedb.hidden_view AS SELECT * FROM fixturedb.ordinary",
            "CREATE TABLE fixturedb.null_table (id UInt64) ENGINE=Null",
            "CREATE DATABASE cappedfixture",
            "CREATE TABLE otherdb.outside_scope (id UInt64) ENGINE=Memory",
            "CREATE ROLE fixture_role",
            "GRANT SHOW TABLES, SHOW COLUMNS ON fixturedb.* TO fixture_role",
        ]
        settings=" SETTINGS readonly=1 READONLY,max_execution_time=4,max_result_rows=5001,max_result_bytes=1048576,max_memory_usage=134217728,max_threads=1,timeout_before_checking_execution_speed=0,result_overflow_mode='throw',timeout_overflow_mode='throw'"
        for user in ("reader","broad","crossscope","memberreader","denied","writer"):
            cfg=settings if user!="writer" else settings.replace("readonly=1","readonly=0")
            statements.append("CREATE USER "+user+" IDENTIFIED WITH sha256_password BY 'fixture-reader-password' HOST IP '127.0.0.1'"+cfg)
        for user in ("reader","broad","crossscope","memberreader","writer"):
            statements.append("GRANT SHOW TABLES, SHOW COLUMNS ON fixturedb.* TO "+user)
        statements.extend(["GRANT SELECT ON fixturedb.* TO broad",
                           "GRANT SHOW TABLES, SHOW COLUMNS ON otherdb.* TO crossscope",
                           "GRANT fixture_role TO memberreader"])
        statements.append("CREATE USER capreader IDENTIFIED WITH sha256_password BY 'fixture-reader-password' HOST IP '127.0.0.1'"+settings)
        statements.append("GRANT SHOW TABLES, SHOW COLUMNS ON cappedfixture.* TO capreader")
        for i in range(101):
            statements.append("CREATE TABLE cappedfixture.table_"+str(i)+" (id UInt64) ENGINE=Memory")
        for sql in statements:
            status,body=cls.query(sql)
            if status!=200:
                raise AssertionError("Synthetic fixture setup failed: "+body.decode(errors="replace")[:500])

    def inspect(self,user="reader",ca=None):
        with patch.dict(os.environ,{},clear=True):
            return inspect_database("fixturedb",user,str(self.pw),ca or self.ca,self.PORT)

    def test_actual_metadata_and_no_records(self):
        calls=[]
        original=Transport.query
        def spy(transport,key,cap):
            calls.append(key)
            return original(transport,key,cap)
        with patch.object(Transport,"query",spy):
            report=self.inspect()
        self.assertEqual(calls,["identity","roles","grants","tables","columns"])
        tables={t["name"]:t for t in report["tables"]}
        self.assertEqual(set(tables),{"ordinary","memory_table"})
        columns={c["name"]:c for c in tables["ordinary"]["columns"]}
        self.assertTrue(columns["id"]["primary_key"])
        self.assertTrue(columns["id"]["sorting_key"])
        self.assertEqual(columns["status"]["type_family"],"Enum8")
        self.assertEqual(columns["n"]["default_kind"],"MATERIALIZED")
        raw=json.dumps(report)
        for s in ("private_default_sentinel","private_row_sentinel","private_enum_sentinel",
                  "hidden_view","null_table","outside_scope",self.PW,self.ADMIN,"127.0.0.1"):
            self.assertNotIn(s,raw)

    def test_role_grants_and_write_read_denial(self):
        for user in ("broad","crossscope","memberreader","denied","writer"):
            with self.subTest(user=user),self.assertRaises(InspectError):
                self.inspect(user)
        for sql in ("SELECT * FROM fixturedb.ordinary","SELECT * FROM otherdb.outside_scope",
                    "INSERT INTO fixturedb.memory_table VALUES (1)","SET readonly=0"):
            status,_=self.query(sql,user="reader",password=self.PW)
            self.assertNotEqual(status,200)

    def test_actual_tls_wrong_ca_and_hostname(self):
        with self.assertRaises(InspectError):
            self.inspect(ca=self.wrong_ca)
        import ssl
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.query("SELECT 1",user="reader",password=self.PW,host="localhost")

    def test_actual_table_cap(self):
        with patch.dict(os.environ,{},clear=True),self.assertRaisesRegex(InspectError,"Metadata row limit"):
            inspect_database("cappedfixture","capreader",str(self.pw),self.ca,self.PORT)

    def test_actual_cli(self):
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("CLICKHOUSE","SSL_CERT","SSLKEYLOGFILE"))}
        r=subprocess.run([sys.executable,"-m","tools.clickhouse_inspect","--database","fixturedb",
            "--user","reader","--password-file",str(self.pw),"--ca-file",self.ca,"--port",str(self.PORT)],
            capture_output=True,text=True,env=env,timeout=25)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["mode"],"local_clickhouse_metadata_only")
        assert_metadata_contract(self, r.stdout, "ClickHouse")


if __name__=="__main__":
    unittest.main()
