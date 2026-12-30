"""Probe only: the S-K1 stub on http :8080 plus TLS on :443 (one-CA leaf) and :8444 (two intermediates)."""

from __future__ import annotations

import ssl
import sys
import threading
from http.server import ThreadingHTTPServer

sys.path.insert(0, "/stub")
import stub_openai as stub  # noqa: E402


def serve_tls(port: int, chain: str, key: str) -> None:
    server = ThreadingHTTPServer(("0.0.0.0", port), stub.StubHandler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(chain, key)
    context.sni_callback = lambda _s, name, _c: print(f"sni port={port} name={name}", flush=True)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()


serve_tls(443, "/tls/stub.crt", "/tls/stub.key")
serve_tls(8444, "/tls/chain.crt", "/tls/leaf2.key")
stub.main()
