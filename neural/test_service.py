import base64
import http.client
import json
import os
import threading
import unittest
from unittest.mock import patch
from http.server import HTTPServer
from neural.service import Handler

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"STUDIO_PASSWORD":"test-only","STUDIO_ORIGIN":"https://studio.example"})
        self.env.start()
        self.server=HTTPServer(("127.0.0.1",0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.auth="Basic "+base64.b64encode(b"studio:test-only").decode()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.env.stop()

    def request(self,method,path,body=None,headers=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            conn.request(method,path,body,headers or {})
            response=conn.getresponse()
            return response.status,response.read()
        finally:
            conn.close()

    def test_auth_and_studio(self):
        self.assertEqual(self.request("GET","/")[0],401)
        status,body=self.request("GET","/",headers={"Authorization":self.auth})
        self.assertEqual(status,200)
        self.assertIn(b"Willow",body)

    def test_reject_invalid_requests(self):
        headers={"Authorization":self.auth,"Content-Type":"application/json"}
        self.assertEqual(self.request("POST","/synthesize","{}",headers)[0],403)
        headers["Origin"]="https://studio.example"
        for data in ({},{"text":""},{"text":"hi","speed":True},{"text":"hi","speed":2}):
            self.assertEqual(self.request("POST","/synthesize",json.dumps(data),headers)[0],400)

    def test_engine_failure_and_delivery(self):
        headers={"Authorization":self.auth,"Content-Type":"application/json","Origin":"https://studio.example"}
        body=json.dumps({"text":"hello"})
        with patch("neural.service.generate",side_effect=RuntimeError):
            self.assertEqual(self.request("POST","/synthesize",body,headers)[0],503)
        def fake(text,speed,path,device):
            path.write_bytes(b"test audio")
        with patch("neural.service.generate",side_effect=fake):
            self.assertEqual(self.request("POST","/synthesize",body,headers),(200,b"test audio"))
