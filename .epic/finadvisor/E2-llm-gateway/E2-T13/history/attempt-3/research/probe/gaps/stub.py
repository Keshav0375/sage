"""The provider stand-in on the host. The `user` field of the body picks the behaviour."""

from __future__ import annotations

import json
import socketserver
import time


class Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        line = self.rfile.readline()
        length = 0
        while True:
            row = self.rfile.readline()
            if row in (b"\r\n", b""):
                break
            key, _, value = row.partition(b":")
            if key.lower() == b"content-length":
                length = int(value)
        mode = json.loads(self.rfile.read(length) or b"{}").get("user", "ok")
        print(f"UPSTREAM GOT {line.split()[1].decode()} mode={mode}", flush=True)
        if mode == "close":
            return
        if mode == "hang":
            time.sleep(8)
            return
        status = int(mode) if mode.isdigit() else 200
        payload = json.dumps({"usage": {"prompt_tokens": 5}, "mode": mode}).encode()
        length = 500 if mode == "cut" else len(payload)
        self.wfile.write(
            f"HTTP/1.1 {status} X\r\nContent-Type: application/json\r\nServer: stub-provider\r\n"
            f"Content-Length: {length}\r\nConnection: close\r\n\r\n".encode()
        )
        self.wfile.write(payload[:10] if mode == "cut" else payload)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


Server(("127.0.0.1", 18435), Handler).serve_forever()
