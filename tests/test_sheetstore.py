# 앱스크립트처럼 "POST를 받으면 302로 넘기고, 넘긴 주소(GET)에서 결과를 주는" 가짜 서버로 SheetStore를 검증
import json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from core.store import SheetStore

LAST = {}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8")
        LAST["body"], LAST["ctype"] = json.loads(body), self.headers["Content-Type"]
        self.send_response(302); self.send_header("Location", "/done"); self.end_headers()
    def do_GET(self):
        data = json.dumps({"ok": True, "echo": LAST["body"]["action"]} if self.path == "/done" else {"ok": False}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(data)

def test_redirect_and_payload():
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    s = SheetStore(f"http://127.0.0.1:{srv.server_port}/exec", "KEY")
    r = s.call("reserve", nickname="한글닉", date="2026-12-21")
    srv.shutdown()
    assert r == {"ok": True, "echo": "reserve"}
    assert LAST["body"]["key"] == "KEY" and LAST["body"]["nickname"] == "한글닉"
    assert LAST["ctype"].startswith("text/plain")

def test_unreachable_and_bad_response():
    r = SheetStore("http://127.0.0.1:9/exec", "K").call("state")
    assert r["ok"] is False and "연결" in r["error"]
