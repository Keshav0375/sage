"""Probe client, run inside a container on the probe network. argv[1] picks the checks."""

import gzip
import http.client
import json
import sys
import time

KEY = "demo-kong-llm-key"
NEXT = "demo-kong-llm-key-next"
CHAT = ["/llm/answer", "/llm/degrade", "/llm/aux", "/llm/offline"]
EMBED = "/llm/embeddings"


def stub(method="GET"):
    conn = http.client.HTTPConnection("openai-stub", 8080, timeout=10)
    conn.request(method, "/__requests")
    return json.loads(conn.getresponse().read())


def call(path, headers=(), body=None, method="POST"):
    data = json.dumps(body if body is not None else {"input": "hi"}).encode()
    conn = http.client.HTTPConnection("kong", 8000, timeout=30)
    conn.putrequest(method, path, skip_accept_encoding=True)
    conn.putheader("Content-Type", "application/json")
    conn.putheader("Content-Length", str(len(data)))
    for name, value in headers:
        conn.putheader(name, value)
    conn.endheaders(data)
    r = conn.getresponse()
    try:
        raw, cut = r.read(), ""
    except http.client.IncompleteRead as exc:
        raw, cut = exc.partial, " INCOMPLETE_READ"
    return r, raw, cut


def body_state(r, raw):
    try:
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        json.loads(raw)
        return "json_ok"
    except Exception as exc:  # noqa: BLE001
        return "BROKEN(%s)" % type(exc).__name__


def seen():
    records = stub()
    if not records:
        return "stub not called"
    wanted = ("authorization", "apikey", "accept-encoding", "x-consumer-username", "host")
    got = [(k, v) for k, v in records[-1]["headers"] if k in wanted]
    return "calls=%d path=%s %s" % (len(records), records[-1]["path"], got)


def routes(paths):
    for path in paths:
        stub("DELETE")
        r, raw, cut = call(path)
        print(path, "no apikey ->", r.status, seen())
        stub("DELETE")
        r, raw, cut = call(path, [("apikey", "wrong")])
        print(path, "wrong apikey ->", r.status)
        stub("DELETE")
        r, raw, cut = call(path, [("apikey", KEY), ("Authorization", "Bearer evil"), ("Accept-Encoding", "br")])
        print(path, "apikey+caller Authorization+Accept-Encoding br ->", r.status, seen())
        stub("DELETE")
        r, raw, cut = call(path, [("APIKey", KEY)])
        print(path, "APIKey upper case, no other header ->", r.status, seen())


def encodings():
    for value in (None, "gzip", "identity", "br", "gzip, deflate"):
        stub("DELETE")
        headers = [("apikey", KEY)] + ([("Accept-Encoding", value)] if value else [])
        r, raw, cut = call(EMBED, headers)
        print(
            "embeddings caller AE=%r -> %d CE=%r CL=%r TE=%r got_bytes=%d %s%s | %s"
            % (value, r.status, r.headers.get("Content-Encoding"), r.headers.get("Content-Length"),
               r.headers.get("Transfer-Encoding"), len(raw), body_state(r, raw), cut, seen())
        )


def main():
    what = sys.argv[1]
    if what == "main":
        routes(CHAT[:3] + [EMBED])
        for path in ("/llm/offline", "/v1/me", "/llm/answer/", "/llm/answer/x", "/llm/answerx", "/llm"):
            r, raw, cut = call(path, [("apikey", KEY)])
            print("path", path, "->", r.status)
        print("GET /llm/answer ->", call("/llm/answer", [("apikey", KEY)], method="GET")[0].status)
        print("apikey only in query ->", call("/llm/answer?apikey=" + KEY)[0].status)
        stub("DELETE")
        r, raw, cut = call("/llm/answer?apikey=zzz&probe=secret123", [("apikey", KEY)])
        print("header apikey + ?apikey&probe ->", r.status, seen())
        r, raw, cut = call("/llm/answer", [("apikey", KEY)])
        print("rate headers:", [(k, v) for k, v in r.headers.items() if "ratelimit" in k.lower()])
        r, raw, cut = call(EMBED, [("apikey", NEXT)])
        print("next key while unset ->", r.status)
        for path in ("/llm/answer", EMBED):
            stub("DELETE")
            r, raw, cut = call(path, [("apikey", KEY)], {"fail": True})
            time.sleep(1)
            print(path, "stub 500 ->", r.status, "stub calls:", len(stub()))
        conn = http.client.HTTPConnection("kong", 8000, timeout=30)
        conn.request("POST", "/llm/answer", json.dumps({"stream": True}).encode(),
                     {"apikey": KEY, "Content-Type": "application/json", "Accept-Encoding": "gzip"})
        r = conn.getresponse()
        times = [time.monotonic() for line in iter(r.readline, b"") if line.startswith(b"data:")]
        print("SSE", r.status, "CE=%r" % r.headers.get("Content-Encoding"), "events=%d first_to_last=%.2fs"
              % (len(times), times[-1] - times[0] if times else 0))
        print("status from another container ->", end=" ")
        conn = http.client.HTTPConnection("kong", 8100, timeout=10)
        conn.request("GET", "/status/ready")
        print(conn.getresponse().status)
        encodings()
    elif what == "keys":
        for name, key in (("current", KEY), ("next", NEXT)):
            for path in ("/llm/offline", EMBED):
                print(name, "key", path, "->", call(path, [("apikey", key)])[0].status)
        routes(["/llm/offline"])
    elif what == "encodings":
        encodings()
    elif what == "down":
        for path in ("/llm/answer", EMBED):
            r, raw, cut = call(path + "?probe=secret456" + path[-3:], [("apikey", KEY)])
            print("stub down", path, "->", r.status)
    elif what == "few":
        for path in ("/llm/answer", EMBED):
            print(path, call(path, [("apikey", KEY)])[0].status, call(path, [("apikey", "bad")])[0].status)


main()
