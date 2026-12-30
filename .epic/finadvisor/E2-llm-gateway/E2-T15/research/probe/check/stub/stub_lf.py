import base64, json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
REC, MODE = [], ["ok"]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, data=b"{}"):
        self.send_response(code); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self): self.reply(200, json.dumps(REC).encode())
    def do_DELETE(self): REC.clear(); self.reply(200)
    def do_PUT(self): MODE[0] = self.path.rsplit("/", 1)[1]; self.reply(200)
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        REC.append({"path": self.path, "headers": dict(self.headers), "body": raw.decode(), "mode": MODE[0]})
        m = MODE[0]
        if m == "hang": time.sleep(30); m = "ok"
        self.reply(200 if m == "ok" else int(m), b"{}" if m == "ok" else b'{"message":"zqLfErrBody"}')
ThreadingHTTPServer(("0.0.0.0", 8090), H).serve_forever()
