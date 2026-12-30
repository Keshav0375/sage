"""Stands in for kong-hf.konghq.com on the internal network and prints what Kong sends. argv: port."""

import socket
import ssl
import sys
import threading

context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain("/tls/sink.crt", "/tls/sink.key")


def handle(conn):
    try:
        with context.wrap_socket(conn, server_side=True) as tls:
            while data := tls.recv(65536):
                print("RECV", data.decode("utf-8", "replace").rstrip(), flush=True)
    except Exception as exc:  # noqa: BLE001
        print("ERR", exc, flush=True)


server = socket.create_server(("0.0.0.0", int(sys.argv[1])))
print("listening", sys.argv[1], flush=True)
while True:
    client, _ = server.accept()
    print("CONNECT", flush=True)
    threading.Thread(target=handle, args=(client,), daemon=True).start()
