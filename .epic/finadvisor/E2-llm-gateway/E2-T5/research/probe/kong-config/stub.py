"""Probe stub upstream: records headers, gzips JSON when asked, 500 on {"fail": true}."""

import gzip
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RECORDS = []


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        return

    def reply(self, status, data, encoding=None):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        if encoding:
            self.send_header("Content-Encoding", encoding)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.reply(200, json.dumps(RECORDS).encode())

    def do_DELETE(self):
        RECORDS.clear()
        self.reply(200, b"[]")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        RECORDS.append({"path": self.path, "headers": [[k.lower(), v] for k, v in self.headers.items()]})
        if body.get("fail"):
            return self.reply(500, b'{"error":{"message":"stub 500"}}')
        if body.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for n in range(4):
                data = b"data: %d\n\n" % n
                self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))
                self.wfile.flush()
                time.sleep(0.4)
            self.wfile.write(b"0\r\n\r\n")
            return
        data = json.dumps({"data": [{"embedding": [0.1] * 1024}], "usage": {"prompt_tokens": 7}}).encode()
        if "gzip" in self.headers.get("Accept-Encoding", ""):
            return self.reply(200, gzip.compress(data), "gzip")
        self.reply(200, data)


ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
