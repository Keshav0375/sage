"""Probe only: the patched S-K1 stub, plus TLS on :8443 and upstream faults picked by X-Stub-Mode."""

from __future__ import annotations

import base64
import os
import ssl
import sys
import threading
import time
from http.server import ThreadingHTTPServer

sys.path.insert(0, "/stub")
import stub_openai as stub  # noqa: E402


class Handler(stub.StubHandler):
    def do_POST(self) -> None:
        mode = self.headers.get("X-Stub-Mode")
        if not mode:
            super().do_POST()
            return
        raw = self._read_body()
        stub.RECORDS.append({"path": self.path, "body_b64": base64.b64encode(raw).decode()})
        self.close_connection = True
        if mode == "slow":
            time.sleep(75)
        elif mode == "cut":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "1000")
            self.end_headers()
            self.wfile.write(b'{"data":[')
        # "close": no reply at all


def serve(port: int, tls: bool = False) -> None:
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    if tls:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(os.environ["STUB_TLS_CERT"], os.environ["STUB_TLS_KEY"])
        server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()


serve(8080)
if os.environ.get("STUB_TLS_CERT"):
    serve(8443, tls=True)
threading.Event().wait()
