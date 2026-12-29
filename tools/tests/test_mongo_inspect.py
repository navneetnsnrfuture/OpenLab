import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from tools.tests.metadata_contract import assert_metadata_contract
from tools.mongo_inspect import InspectError, _batch, _index_summary, _verify_identity, inspect_database, read_password_file, validate


class ValidationTests(unittest.TestCase):
    def test_inputs_and_env(self):
        with patch.dict(os.environ,{},clear=True):
            validate("fixturedb","reader",57017)
            for vals in [("mongodb://x","reader",27017),("admin","reader",27017),
                         ("fixturedb","x;--",27017),("fixturedb","reader",True)]:
                with self.subTest(vals=vals),self.assertRaises(InspectError):
                    validate(*vals)
        with patch.dict(os.environ,{"MONGODB_URI":"private-sentinel"},clear=True):
            with self.assertRaises(InspectError) as e:
                validate("fixturedb","reader",57017)
            self.assertNotIn("private-sentinel",str(e.exception))

    def test_password_file_policy(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp,"pw")
            path.write_text("synthetic-only\n")
            path.chmod(0o600)
            self.assertEqual(read_password_file(str(path)),"synthetic-only")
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

    def test_role_identity_exact(self):
        valid={"authInfo":{"authenticatedUsers":[{"user":"reader","db":"fixturedb"}],
                           "authenticatedUserRoles":[{"role":"read","db":"fixturedb"}]}}
        _verify_identity(valid,"fixturedb","reader")
        for bad in ([{"role":"readWrite","db":"fixturedb"}],
                    [{"role":"read","db":"fixturedb"},{"role":"read","db":"otherdb"}],
                    [{"role":"read","db":"otherdb"}]):
            valid["authInfo"]["authenticatedUserRoles"]=bad
            with self.assertRaises(InspectError):
                _verify_identity(valid,"fixturedb","reader")

    def test_cursor_and_index_bounds(self):
        self.assertEqual(_batch({"cursor":{"id":0,"firstBatch":[{"name":"a"}]}},1),[{"name":"a"}])
        for response in ({"cursor":{"id":1,"firstBatch":[]}},
                         {"cursor":{"id":0,"firstBatch":[{},{}]}},
                         {"cursor":{"id":0,"firstBatch":[42]}}):
            with self.assertRaises(InspectError):
                _batch(response,1)
        out=_index_summary({"name":"idx","key":{"a":1,"b":-1,"c":{"raw":"private-expression"}},
                             "partialFilterExpression":{"secret":"private-filter"}})
        self.assertEqual(out,{"name":"idx","keys":[{"field":"a","kind":"ascending"},
                         {"field":"b","kind":"descending"},{"field":"c","kind":"other"}]})
        self.assertNotIn("private",json.dumps(out))
        with self.assertRaises(InspectError):
            _index_summary({"name":"idx","key":{str(i):1 for i in range(33)}})

    def test_invalid_cli_no_echo(self):
        p=subprocess.run([sys.executable,"-m","tools.mongo_inspect","--password","private-sentinel"],
                         capture_output=True,text=True)
        self.assertEqual(p.returncode,2)
        self.assertNotIn("private-sentinel",p.stderr)


@unittest.skipUnless(os.environ.get("OPENLAB_MONGO_TEST")=="1","Dedicated isolated fixture only")
class LocalMongoTests(unittest.TestCase):
    PORT=57017
    READER_PW="fixture-reader-password"
    ADMIN_PW="fixture-admin-password"

    @classmethod
    def setUpClass(cls):
        import pymongo
        cls.driver=pymongo
        cls.admin=cls.connect("fixtureadmin",cls.ADMIN_PW,"admin")
        cls.addClassCleanup(cls.admin.close)
        db=cls.admin.fixturedb
        db.create_collection("ordinary",validator={"$jsonSchema":{"bsonType":"object",
                                    "properties":{"secret":{"description":"private_validator_sentinel"}}}})
        db.ordinary.insert_one({"secret":"private_row_sentinel","x":1})
        db.ordinary.create_index([("x",1),("secret",-1)],name="compound",
                                 partialFilterExpression={"secret":{"$eq":"private_filter_sentinel"}})
        db.create_collection("other")
        db.create_collection("hidden_view",viewOn="ordinary",
                             pipeline=[{"$match":{"secret":"private_pipeline_sentinel"}}])
        db.create_collection("hidden_timeseries",timeseries={"timeField":"time"})
        cls.admin.otherdb.create_collection("outside_scope")
        for user,roles in (
            ("reader",[{"role":"read","db":"fixturedb"}]),
            ("writer",[{"role":"readWrite","db":"fixturedb"}]),
            ("extra",[{"role":"read","db":"fixturedb"},{"role":"read","db":"otherdb"}]),
            ("denied",[]),
            ("other",[{"role":"read","db":"otherdb"}]),
            ("adminrole",[{"role":"dbAdmin","db":"fixturedb"}]),
        ):
            db.command("createUser",user,pwd=cls.READER_PW,roles=roles)
        large=cls.admin.cappedfixture
        for i in range(101):
            large.create_collection("collection"+str(i))
        large.command("createUser","reader",pwd=cls.READER_PW,
                      roles=[{"role":"read","db":"cappedfixture"}])
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.pw=Path(cls.temp.name,"pw")
        cls.pw.write_text(cls.READER_PW+"\n")
        cls.pw.chmod(0o600)

    @classmethod
    def connect(cls,user,pw,source):
        return cls.driver.MongoClient(host="127.0.0.1",port=cls.PORT,username=user,password=pw,
            authSource=source,authMechanism="SCRAM-SHA-256",directConnection=True,tls=False,
            serverSelectionTimeoutMS=3000)

    def inspect(self,user="reader",database="fixturedb",pw=None):
        with patch.dict(os.environ,{},clear=True):
            return inspect_database(database,user,str(pw or self.pw),self.PORT)

    def test_metadata_only_and_wire_command_allowlist(self):
        from pymongo import monitoring
        observed=[]
        class Listener(monitoring.CommandListener):
            def started(self,event):
                observed.append(event.command_name)
            def succeeded(self,event):
                pass
            def failed(self,event):
                pass
        original=self.driver.MongoClient
        def factory(*args,**kwargs):
            kwargs["event_listeners"]=[Listener()]
            return original(*args,**kwargs)
        with patch.object(self.driver,"MongoClient",factory):
            report=self.inspect()
        names={c["name"]:c for c in report["collections"]}
        self.assertEqual(set(names),{"ordinary","other"})
        compounds={i["name"]:i for i in names["ordinary"]["indexes"]}
        self.assertEqual(compounds["compound"]["keys"],
            [{"field":"x","kind":"ascending"},{"field":"secret","kind":"descending"}])
        for forbidden in ("private_row_sentinel","private_filter_sentinel","private_validator_sentinel",
                          "private_pipeline_sentinel","hidden_view","hidden_timeseries","outside_scope",
                          self.READER_PW,self.ADMIN_PW,"127.0.0.1"):
            self.assertNotIn(forbidden,json.dumps(report))
        self.assertIn("connectionStatus",observed)
        self.assertIn("listCollections",observed)
        self.assertEqual(observed.count("listIndexes"),2)
        self.assertEqual(set(observed)-{"connectionStatus","listCollections","listIndexes","endSessions",
                        "saslStart","saslContinue","hello","ismaster","isMaster"},set())

    def test_elevated_cross_scope_and_missing_roles_denied(self):
        for user in ("writer","extra","denied","other","adminrole"):
            with self.subTest(user=user),self.assertRaises(InspectError):
                self.inspect(user)

    def test_actual_scoped_read_role_write_denied(self):
        with self.connect("reader",self.READER_PW,"fixturedb") as client:
            for write in (
                lambda:client.fixturedb.ordinary.insert_one({"synthetic":"forbidden"}),
                lambda:client.fixturedb.ordinary.create_index("forbidden"),
                lambda:client.otherdb.outside_scope.find_one(),
            ):
                with self.assertRaises(self.driver.errors.OperationFailure) as e:
                    write()
                self.assertEqual(e.exception.code,13)

    def test_actual_collection_cap(self):
        with self.assertRaisesRegex(InspectError,"Metadata limit"):
            self.inspect(database="cappedfixture")

    def test_actual_cli_and_wrong_password(self):
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("MONGO","PYMONGO"))}
        p=subprocess.run([sys.executable,"-m","tools.mongo_inspect","--user","reader",
            "--database","fixturedb","--password-file",str(self.pw),"--port",str(self.PORT)],
            capture_output=True,text=True,env=env,timeout=20)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["mode"],"local_mongodb_metadata_only")
        assert_metadata_contract(self, p.stdout, "MongoDB")
        self.assertNotIn(self.READER_PW,p.stdout+p.stderr)
        wrong=Path(self.temp.name,"wrong")
        wrong.write_text("wrong-private-sentinel\n")
        wrong.chmod(0o600)
        with self.assertRaises(InspectError) as e:
            self.inspect(pw=wrong)
        self.assertNotIn("wrong-private-sentinel",str(e.exception))


if __name__=="__main__":
    unittest.main()
