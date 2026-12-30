"""The cut-reply check: a status code alone passes a cut body, so read and parse the whole reply."""

import gzip
import http.client
import json

BODY = b'{"model":"text-embedding-3-small","input":"hi"}'

for accept in (None, "identity", "gzip"):
    conn = http.client.HTTPConnection("kong", 8000, timeout=30)
    conn.putrequest("POST", "/llm/embeddings", skip_accept_encoding=True)
    conn.putheader("apikey", "demo-kong-llm-key")
    conn.putheader("Content-Type", "application/json")
    conn.putheader("Content-Length", str(len(BODY)))
    if accept:
        conn.putheader("Accept-Encoding", accept)
    conn.endheaders(BODY)
    reply = conn.getresponse()
    size = 0
    try:
        raw = reply.read()
        size = len(raw)
        if reply.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        assert len(json.loads(raw)["data"][0]["embedding"]) == 1024
        verdict = "PASS"
    except Exception as exc:  # noqa: BLE001
        verdict = "FAIL (%s)" % type(exc).__name__
    print(
        "caller Accept-Encoding=%r status=%d Content-Encoding=%r Content-Length=%r got_bytes=%d -> %s"
        % (
            accept,
            reply.status,
            reply.headers.get("Content-Encoding"),
            reply.headers.get("Content-Length"),
            size,
            verdict,
        )
    )
