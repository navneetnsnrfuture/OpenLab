import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from tools.tests.metadata_contract import assert_metadata_contract
from tools.redis_inspect import (
    InspectError, _command, _keyspace, _selected, inspect_server, read_password_file, validate,
)


class ValidationTests(unittest.TestCase):
    def test_invalid_inputs_and_env(self):
        with patch.dict(os.environ,{},clear=True):
            validate("inspector",56379)
            for user,port in [("default",6379),("redis://example",6379),("bad;SET",6379),("reader",True)]:
                with self.subTest(user=user),self.assertRaises(InspectError):
                    validate(user,port)
        with patch.dict(os.environ,{"REDIS_URL":"private-sentinel"},clear=True):
            with self.assertRaises(InspectError) as e:
                validate("reader",6379)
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

    def test_exact_numeric_and_unknown(self):
        actual=_selected(b"# Memory\r\nused_memory:123\r\nmaxmemory:0\r\nunknown:secret\r\n",
                         b"Memory",("used_memory","maxmemory","used_memory_rss"))
        self.assertEqual(actual,{"used_memory":123,"maxmemory":0,"used_memory_rss":None})
        keys=_keyspace(b"# Keyspace\r\ndb0:keys=3,expires=1,avg_ttl=7\r\ndb2:keys=2,expires=0,unknown=42\r\n")
        self.assertEqual(keys,{"reported_db_entries":2,"reported_key_count":5,"reported_keys_with_expiry":1})
        self.assertIsNone(_keyspace(b"# Keyspace\r\ndb0:keys=3\r\n")["reported_keys_with_expiry"])
        self.assertEqual(_keyspace(b"# Keyspace\r\n")["reported_key_count"],0)

    def test_bad_and_oversize_aggregate_rejected(self):
        for raw in (b"# Memory\r\nused_memory:-1",b"# Memory\r\nused_memory:18446744073709551616",
                    b"# Memory\r\nused_memory:1\r\nused_memory:2",
                    b"# Server\r\nused_memory:1",b"x"*65537,
                    b"# Memory\r\n"+b"\r\n".join(b"x"+str(i).encode()+b":1" for i in range(513))):
            with self.assertRaises(InspectError):
                _selected(raw,b"Memory",("used_memory",))
        for raw in (b"# Keyspace\r\ndb0:keys=1,expires=2",b"# Keyspace\r\ndb0:keys=1,keys=2",
                    b"# Keyspace\r\nsecret:keys=4",b"# Keyspace\r\n"+
                      b"\r\n".join(b"db"+str(i).encode()+b":keys=1,expires=0" for i in range(129))):
            with self.assertRaises(InspectError):
                _keyspace(raw)

    def test_command_allowlist(self):
        for command in (("GET","secret"),("SCAN",0),("INFO","server"),("ACL","GETUSER","reader"),
                        ("CONFIG","GET","*"),("SET","a","b")):
            with self.assertRaises(InspectError):
                _command(None,command)

    def test_invalid_cli_no_echo(self):
        p=subprocess.run([sys.executable,"-m","tools.redis_inspect","--password","private-sentinel"],
                         capture_output=True,text=True)
        self.assertEqual(p.returncode,2)
        self.assertNotIn("private-sentinel",p.stderr)


@unittest.skipUnless(os.environ.get("OPENLAB_REDIS_TEST")=="1","Dedicated synthetic local fixture only")
class LocalRedisTests(unittest.TestCase):
    PORT=56379
    SECRET="fixture-inspector-password"
    ADMIN="fixture-admin-password"

    @classmethod
    def setUpClass(cls):
        import redis
        cls.driver=redis
        cls.admin=redis.Redis(host="127.0.0.1",port=cls.PORT,password=cls.ADMIN,
                              protocol=2,driver_info=None,socket_connect_timeout=3,socket_timeout=4)
        cls.addClassCleanup(cls.admin.close)
        cls.admin.execute_command("ACL","SETUSER","inspector","reset","on",">"+cls.SECRET,
                                  "-@all","+ping","+acl|whoami","+info")
        cls.admin.execute_command("ACL","SETUSER","denied","reset","on",">"+cls.SECRET,
                                  "-@all","+ping","+acl|whoami")
        cls.admin.set("private_key_sentinel","private_value_sentinel")
        cls.admin.set("private_expiring_key","private_value_sentinel",ex=3600)
        cls.admin.get("private_key_sentinel")
        cls.admin.get("absent_key_sentinel")
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.pw=Path(cls.temp.name,"pw")
        cls.pw.write_text(cls.SECRET+"\n")
        cls.pw.chmod(0o600)

    def inspect(self,user="inspector",password_file=None):
        with patch.dict(os.environ,{},clear=True):
            return inspect_server(user,str(password_file or self.pw),self.PORT)

    def test_real_aggregate_data_and_no_denied_hidden_commands(self):
        self.admin.execute_command("ACL","LOG","RESET")
        report=self.inspect()
        self.assertEqual(report["keyspace"]["reported_key_count"],2)
        self.assertEqual(report["keyspace"]["reported_keys_with_expiry"],1)
        self.assertGreater(report["memory_bytes"]["used_memory"],0)
        self.assertEqual(report["memory_bytes"]["maxmemory"],67108864)
        self.assertTrue(report["maxmemory_configured"])
        self.assertGreaterEqual(report["cumulative_stats"]["keyspace_hits"],1)
        self.assertGreaterEqual(report["cumulative_stats"]["keyspace_misses"],1)
        raw=json.dumps(report)
        for forbidden in ("private_key_sentinel","private_value_sentinel",self.SECRET,self.ADMIN,
                          "inspector-password","127.0.0.1"):
            self.assertNotIn(forbidden,raw)
        self.assertEqual(self.admin.execute_command("ACL","LOG"),[])

    def test_scoped_acl_denies_key_and_config_mutation_commands(self):
        with self.driver.Redis(host="127.0.0.1",port=self.PORT,username="inspector",
                password=self.SECRET,protocol=2,driver_info=None,socket_timeout=4) as client:
            for cmd in (("SET","x","y"),("SCAN",0),("KEYS","*"),("GET","private_key_sentinel"),
                        ("CONFIG","GET","*"),("ACL","GETUSER","inspector"),("FLUSHALL",)):
                with self.subTest(cmd=cmd),self.assertRaises(self.driver.exceptions.NoPermissionError):
                    client.execute_command(*cmd)
        self.assertEqual(self.admin.get("private_key_sentinel"),b"private_value_sentinel")

    def test_denied_role_and_wrong_password_redacted(self):
        with self.assertRaises(InspectError):
            self.inspect("denied")
        wrong=Path(self.temp.name,"wrong")
        wrong.write_text("wrong-private-sentinel\n")
        wrong.chmod(0o600)
        with self.assertRaises(InspectError) as e:
            self.inspect(password_file=wrong)
        self.assertNotIn("wrong-private-sentinel",str(e.exception))

    def test_actual_cli(self):
        env={k:v for k,v in os.environ.items() if not k.upper().startswith("REDIS")}
        p=subprocess.run([sys.executable,"-m","tools.redis_inspect","--user","inspector",
            "--password-file",str(self.pw),"--port",str(self.PORT)],capture_output=True,
            text=True,env=env,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["mode"],"local_redis_aggregates_only")
        assert_metadata_contract(self, p.stdout, "Redis")
        self.assertNotIn(self.SECRET,p.stdout+p.stderr)


if __name__=="__main__":
    unittest.main()
