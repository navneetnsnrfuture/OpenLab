import base64,hashlib,hmac,http.client,json,os,ssl,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from tools.tests.metadata_contract import assert_metadata_contract
from tools.qdrant_inspect import InspectError, Transport, _claims,_list_names,_summary,inspect_metadata,make_tls_context,read_token_file,validate

SECRET="fixture-only-jwt-signing-secret-0123456789-abcdef-0123456789"
ADMIN="fixture-only-admin-api-key-abcdef0123456789-abcdef0123456789"


def encode(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def token(payload,secret=SECRET):
    head=encode(json.dumps({"alg":"HS256","typ":"JWT"},separators=(",",":")).encode())
    body=encode(json.dumps(payload,separators=(",",":")).encode())
    sig=encode(hmac.new(secret.encode(),(head+"."+body).encode(),hashlib.sha256).digest())
    return head+"."+body+"."+sig


def scoped(name="allowed",access="r"):
    return {"exp":int(time.time())+3600,"access":[{"collection":name,"access":access}]}


class ValidationTests(unittest.TestCase):
    def test_scope_and_claim_rejection(self):
        self.assertEqual(_claims(token(scoped())),{"allowed"})
        for payload in (
            scoped(access="rw"),{"access":"r","exp":int(time.time())+3600},
            {"exp":int(time.time())+3600},scoped(name="../secret"),
            {"exp":int(time.time())-1,"access":scoped()["access"]},
            {"exp":int(time.time())+90000,"access":scoped()["access"]},
            {**scoped(),"value_exists":{"collection":"secret","matches":[]}},
            {**scoped(),"access":scoped()["access"]*2},
        ):
            with self.assertRaises(InspectError):
                _claims(token(payload))
        with self.assertRaises(InspectError):
            _claims("raw-admin-key")

    def test_paths_env_and_command_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp,"token")
            p.write_text("synthetic-only\n")
            p.chmod(0o600)
            self.assertEqual(read_token_file(str(p)),"synthetic-only")
            link=Path(tmp,"link")
            link.symlink_to(p)
            with self.assertRaises(InspectError):
                read_token_file(str(link))
            p.chmod(0o644)
            with self.assertRaises(InspectError):
                read_token_file(str(p))
        with patch.dict(os.environ,{"QDRANT_API_KEY":"private-sentinel"},clear=True):
            with self.assertRaises(InspectError) as e:
                validate(6333)
            self.assertNotIn("private-sentinel",str(e.exception))
        t=Transport("synthetic",None,6333,{"allowed"})
        for args in (("get_points",None),("collection","other"),("collection","../allowed")):
            with self.assertRaises(InspectError):
                t.get(*args)

    def test_summary_omits_raw_configs_and_bounds(self):
        report=_summary("allowed",{"status":"ok","result":{"status":"green","points_count":2,
            "config":{"params":{"vectors":{"private_vector_name":{"size":3,"distance":"Dot"}}}},
            "payload_schema":{"private_payload_field":{"type":"keyword"}},"metadata":{"secret":"private-sentinel"}}})
        self.assertEqual(report["dense_vector_config_count"],1)
        self.assertEqual(report["payload_index_field_count"],1)
        self.assertIsNone(report["reported_segments_count"])
        self.assertNotIn("private",json.dumps(report))
        with self.assertRaises(InspectError):
            _summary("allowed",{"status":"ok","result":{"points_count":-1}})
        with self.assertRaises(InspectError):
            _list_names({"status":"ok","result":{"collections":[{"name":"c"+str(i)} for i in range(21)]}})


@unittest.skipUnless(os.environ.get("OPENLAB_QDRANT_TEST")=="1","Disposable local synthetic fixture only")
class LocalQdrantTests(unittest.TestCase):
    PORT=56333

    @classmethod
    def request(cls,method,path,body=None,credential=ADMIN,host="127.0.0.1",ca=None):
        conn=http.client.HTTPSConnection(host,cls.PORT,context=make_tls_context(ca or cls.ca),timeout=6)
        try:
            headers={"Content-Type":"application/json"}
            if credential is not None:
                headers["Authorization"]="Bearer "+credential
            conn.request(method,path,None if body is None else json.dumps(body),headers)
            result=conn.getresponse()
            return result.status,result.read(1_048_576)
        finally:
            conn.close()

    @classmethod
    def setUpClass(cls):
        cls.ca=os.environ["OPENLAB_QDRANT_CA"]
        cls.wrong_ca=os.environ["OPENLAB_QDRANT_WRONG_CA"]
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.jwt=token(scoped())
        cls.token_file=Path(cls.temp.name,"token")
        cls.token_file.write_text(cls.jwt+"\n")
        cls.token_file.chmod(0o600)
        for name in ("allowed","outside_scope"):
            status,_=cls.request("PUT","/collections/"+name,{"vectors":{"private_vector_name":{"size":3,"distance":"Dot"}}})
            if status!=200:
                raise AssertionError("Synthetic collection setup failed.")
        status,_=cls.request("PUT","/collections/allowed/points?wait=true",{"points":[{"id":1,
           "vector":{"private_vector_name":[0.1,0.2,0.3]},"payload":{"private_payload_field":"private_row_sentinel"}}]})
        if status!=200:
            raise AssertionError("Synthetic point setup failed.")
        status,_=cls.request("PUT","/collections/allowed/index?wait=true",
                             {"field_name":"private_payload_field","field_schema":"keyword"})
        if status!=200:
            raise AssertionError("Synthetic payload index setup failed.")

    def inspect(self,path=None,ca=None):
        with patch.dict(os.environ,{},clear=True):
            return inspect_metadata(str(path or self.token_file),ca or self.ca,self.PORT)

    def test_actual_metadata_and_command_sequence(self):
        ops=[]
        original=Transport.get
        def spy(t,operation,collection=None):
            ops.append((operation,collection))
            return original(t,operation,collection)
        with patch.object(Transport,"get",spy):
            report=self.inspect()
        self.assertEqual(ops,[("anonymous_list",None),("version",None),("scope_list",None),
                              ("global_denial",None),("collection","allowed")])
        self.assertEqual(len(report["collections"]),1)
        item=report["collections"][0]
        self.assertEqual(item["name"],"allowed")
        self.assertEqual(item["reported_points_count"],1)
        self.assertEqual(item["dense_vector_config_count"],1)
        self.assertEqual(item["payload_index_field_count"],1)
        raw=json.dumps(report)
        for s in (self.jwt,SECRET,ADMIN,"private_vector_name","private_payload_field","private_row_sentinel",
                  "outside_scope","127.0.0.1"):
            self.assertNotIn(s,raw)

    def test_actual_scope_readonly_and_signature(self):
        self.assertEqual(self.request("GET","/collections",credential=None)[0],401)
        self.assertEqual(self.request("GET","/cluster",credential=self.jwt)[0],403)
        self.assertEqual(self.request("GET","/collections/outside_scope",credential=self.jwt)[0],403)
        self.assertEqual(self.request("PUT","/collections/allowed/points",{"points":[{"id":2,
            "vector":{"private_vector_name":[1,2,3]}}]},credential=self.jwt)[0],403)
        self.assertEqual(self.request("GET","/collections",credential=token({"exp":int(time.time())+3600}))[0],401)
        self.assertIn(self.request("GET","/collections",credential=token(scoped(),secret=ADMIN))[0],(401,403))
        self.assertIn(self.request("GET","/collections",credential=token(scoped(),secret="wrong-synthetic-signature-key"))[0],(401,403))
        bad=Path(self.temp.name,"bad")
        bad.write_text(token(scoped(),secret="wrong-synthetic-signature-key")+"\n")
        bad.chmod(0o600)
        with self.assertRaises(InspectError):
            self.inspect(path=bad)
        self.assertEqual(self.inspect()["collections"][0]["reported_points_count"],1)

    def test_actual_tls_ca_and_hostname(self):
        with self.assertRaises(InspectError):
            self.inspect(ca=self.wrong_ca)
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.request("GET","/",credential=self.jwt,host="localhost")

    def test_actual_cli(self):
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("QDRANT","SSL_CERT","SSLKEYLOGFILE"))}
        r=subprocess.run([sys.executable,"-m","tools.qdrant_inspect","--token-file",str(self.token_file),
                         "--ca-file",self.ca,"--port",str(self.PORT)],capture_output=True,text=True,env=env,timeout=30)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["mode"],"local_qdrant_metadata_only")
        assert_metadata_contract(self, r.stdout, "Qdrant")
        self.assertNotIn(self.jwt,r.stdout+r.stderr)


if __name__=="__main__":
    unittest.main()
