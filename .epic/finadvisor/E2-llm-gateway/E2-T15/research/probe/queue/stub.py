"""Stub upstream and stub Langfuse for the E2-T15 queue probe."""

import json
import re
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def log(text):
    print(f"{time.time():.3f} {text}", flush=True)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        log(f"GET {self.server.server_port} {self.path}")
        self.reply(200, b"{}")

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        if self.path.startswith("/v1/"):
            if json.loads(body or "{}").get("stream"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                for i in range(3):
                    data = f'data: {{"i":{i},"t":"T15Q-REPLY-MARKER"}}\n\n'.encode()
                    self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))
                    self.wfile.flush()
                    time.sleep(0.05)
                self.wfile.write(b"0\r\n\r\n")
            else:
                self.reply(200, b'{"t":"T15Q-REPLY-MARKER","usage":{"prompt_tokens":1}}')
            return
        seqs = ",".join(re.findall(r'"seq":(\d+)', body))
        log(f"HIT {self.server.server_port} {self.path} seqs={seqs}")
        try:
            if self.path == "/lf/slow":
                time.sleep(3)
                self.reply(200, b"{}")
            elif self.path == "/lf/hang":
                time.sleep(30)
                self.reply(200, b"{}")
            elif self.path == "/lf/500":
                self.reply(500, b'{"e":"T15Q-STUB-ERROR-BODY"}')
            else:
                self.reply(200, b"{}")
        except (BrokenPipeError, ConnectionResetError):
            log(f"CLIENT-GONE {self.path} seqs={seqs}")


def serve(port, chain=None, key=None):
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    if chain:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(chain, key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()


serve(8080)
serve(8443, "/probe/certs/chain1.pem", "/probe/certs/leaf1.key")
serve(8444, "/probe/certs/chain2.pem", "/probe/certs/leaf2.key")
serve(8445, "/probe/certs/chainw.pem", "/probe/certs/wrong.key")
log("stub ready")
while True:
    time.sleep(3600)
