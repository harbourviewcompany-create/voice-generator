"""Local-only HTTP service. No public deployment or remote authentication."""
import json
import tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from neural.generate import generate, validate

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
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
        if self.path != "/synthesize":
            self.send_error(404)
            return
        if self.headers.get("Origin") != "http://127.0.0.1:8765":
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
        try:
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/"speech.wav"
                generate(text,speed,path,"cpu")
                body=path.read_bytes()
        except Exception:
            self.send_error(503,"Synthesis unavailable")
            return
        self.send_response(200)
        self.send_header("Content-Type","audio/wav")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

if __name__=="__main__":
    HTTPServer(("127.0.0.1",8765),Handler).serve_forever()
