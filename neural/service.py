"""Local-only HTTP service. No public deployment or remote authentication."""
import json
import os
import hmac
import base64
import tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import BoundedSemaphore
from socketserver import ThreadingMixIn

class BoundedServer(ThreadingMixIn, HTTPServer):
    daemon_threads=True
    request_queue_size=4
    slots=BoundedSemaphore(2)
    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,address)
        except BaseException:
            self.slots.release()
            raise
    def process_request_thread(self,request,address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.slots.release()

admission=BoundedSemaphore(1)
from neural.generate import generate, validate

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def authorized(self):
        token=os.environ.get('STUDIO_PASSWORD')
        if not token:
            return self.server.server_address[0]=='127.0.0.1'
        expected='Basic '+base64.b64encode(('studio:'+token).encode()).decode()
        if hmac.compare_digest(self.headers.get('Authorization','').encode(),expected.encode()):
            return True
        self.send_response(401)
        self.send_header('WWW-Authenticate','Basic realm="Willow"')
        self.end_headers()
        return False

    def do_GET(self):
        if not self.authorized(): return
        if self.path != "/":
            self.send_error(404)
            return
        body=(Path(__file__).resolve().parent.parent/"web"/"studio.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not self.authorized(): return
        if self.path != "/synthesize":
            self.send_error(404)
            return
        if self.headers.get("Origin") != os.environ.get("STUDIO_ORIGIN","http://127.0.0.1:8765"):
            self.send_error(403)
            return
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0 < length <= 20000 or self.headers.get_content_type() != "application/json":
                raise ValueError("Invalid request size or type")
            data=json.loads(self.rfile.read(length))
            text=data["text"]
            speed=data.get("speed",.94)
            if not isinstance(text,str) or type(speed) not in (int,float):
                raise ValueError("Invalid input")
            validate(text,speed)
        except (ValueError,TypeError,KeyError):
            self.send_error(400,"Invalid synthesis request")
            return
        if not admission.acquire(blocking=False):
            self.send_error(503,'Engine busy')
            return
        try:
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/"speech.wav"
                generate(text,speed,path,"cpu")
                if path.stat().st_size > 24000000:
                    raise RuntimeError("Audio exceeds response budget")
                body=path.read_bytes()
        except Exception:
            self.send_error(503,"Synthesis unavailable")
            return
        finally:
            admission.release()
        self.send_response(200)
        self.send_header("Content-Type","audio/wav")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

if __name__=="__main__":
    host=os.environ.get("STUDIO_HOST","127.0.0.1")
    if host != "127.0.0.1" and not all(os.environ.get(k) for k in ("STUDIO_PASSWORD","STUDIO_ORIGIN")):
        raise RuntimeError("Remote preview requires password and trusted origin")
    BoundedServer((host,int(os.environ.get("PORT","8765"))),Handler).serve_forever()
