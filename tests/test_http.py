import http.client
import json
import threading
import unittest
from jolt.__main__ import make_server

class Http(unittest.TestCase):
    def setUp(self):
        self.s=make_server()
        self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start()
    def tearDown(self):
        self.s.shutdown();self.s.server_close();self.t.join()
    def request(self,method,path,headers=None,body=None):
        c=http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=3)
        c.request(method,path,body=body,headers=headers or {})
        r=c.getresponse();status=r.status;data=r.read();c.close();return status,data
    def test_host(self):
        self.assertEqual(self.request("GET","/",{"Host":"evil.invalid"})[0],403)
    def test_token(self):
        self.assertEqual(self.request("GET","/api/location")[0],403)
    def test_status(self):
        status,data=self.request("GET","/api/location",{"X-Jolt-Token":self.s.token})
        self.assertEqual(status,200);self.assertFalse(json.loads(data)["enabled"])
    def test_origin(self):
        self.assertEqual(self.request("POST","/api/location/set",{"X-Jolt-Token":self.s.token,"Origin":"http://evil.invalid"})[0],403)
    def test_disabled_write(self):
        h={"X-Jolt-Token":self.s.token,"Origin":"http://"+self.s.authority,"Content-Type":"application/json"}
        self.assertEqual(self.request("POST","/api/location/set",h,"{}")[0],400)

    def test_mobile_setup_browser_denied(self):
        h={"X-Jolt-Token":self.s.token,"Origin":"http://"+self.s.authority,"Content-Type":"application/json"}
        self.assertEqual(self.request("POST","/api/mobile/setup",h,"{}")[0],403)
    def test_mobile_setup_token_required(self):
        self.assertEqual(self.request("GET","/api/mobile/setup")[0],403)
