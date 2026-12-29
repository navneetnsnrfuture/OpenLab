import unittest,threading,json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from tools.local_http_smoke import smoke,validate,SmokeError
class Handler(BaseHTTPRequestHandler):
    requests=[]
    def log_message(self,*_):pass
    def do_HEAD(self):
        self.requests.append(("HEAD",self.path,self.headers.get("Authorization"),self.headers.get("Cookie")))
        if self.path=="/redirect":
            self.send_response(302);self.send_header("Location","https://do-not-follow.example/secret");self.end_headers();return
        self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Set-Cookie","private=secret");self.end_headers()
    def do_GET(self):
        self.requests.append(("GET",self.path,None,None));self.send_response(200);self.send_header("Content-Type","text/plain");self.end_headers()
        try:self.wfile.write(b"PRIVATE_SYNTHETIC_BODY")
        except BrokenPipeError:pass
class SmokeTests(unittest.TestCase):
    def setUp(self):
        Handler.requests.clear();self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.port=self.server.server_address[1]
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join(timeout=3)
    def test_actual_local_head_and_redaction(self):
        result=smoke(self.port,"/health");self.assertEqual(result["observed_status"],200);self.assertTrue(result["header_presence"]["content-type"]);self.assertFalse(result["response_body_read"]);self.assertEqual(Handler.requests,[("HEAD","/health",None,None)]);self.assertNotIn("secret",json.dumps(result))
    def test_redirect_not_followed_and_get_requires_ack(self):
        result=smoke(self.port,"/redirect");self.assertTrue(result["redirect_not_followed"]);self.assertEqual(len(Handler.requests),1);self.assertNotIn("do-not-follow",json.dumps(result))
        with self.assertRaises(SmokeError):smoke(self.port,"/health","GET")
        r=smoke(self.port,"/health","GET",True);self.assertEqual(r["observed_status"],200);self.assertNotIn("PRIVATE_SYNTHETIC_BODY",json.dumps(r));self.assertEqual(len(Handler.requests),2)
    def test_invalid_path_port_method(self):
        for port,path,method,ack in [(80,"/","HEAD",False),(12345,"//example.com","HEAD",False),(12345,"/a?secret=1","HEAD",False),(12345,"/a/../b","HEAD",False),(12345,"/%2e%2e","HEAD",False),(12345,"/","POST",True),(12345,"/","HEAD",True)]:
            with self.assertRaises(SmokeError):validate(port,path,method,ack)
