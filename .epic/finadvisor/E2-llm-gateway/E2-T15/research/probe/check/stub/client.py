import gzip, http.client, json, sys, time
def call(route, body, headers=None, chunked=False, path=None):
    c = http.client.HTTPConnection("fa-t15k-kong", 8000, timeout=40)
    h = {"apikey": "demo-kong-llm-key", "Content-Type": "application/json", **(headers or {})}
    t = time.monotonic()
    c.request("POST", path or f"/llm/{route}", iter([body]) if chunked else body, h, encode_chunked=chunked)
    r = c.getresponse(); d = r.read()
    return r.status, dict(r.getheaders()), d, time.monotonic() - t
def stub(host, port, method="GET", path="/__requests"):
    c = http.client.HTTPConnection(host, port, timeout=10); c.request(method, path); return json.loads(c.getresponse().read() or b"null")
FA = {"X-FA-Request-Id": "req-chat-1", "X-FA-Tenant-Hash": "9f86d081884c7d65", "X-FA-Prompt-Version": "static_policy_v1",
      "traceparent": "00-0af7651916cd43dd8448eb211c80319c-00f067aa0ba902b7-01", "X-Request-Extra": "keep"}
chat = json.dumps({"model": "gpt-6.1-terra", "stream": True, "stream_options": {"include_usage": True},
                   "messages": [{"role": "user", "content": "zqUserMarker"}]}).encode()
emb = json.dumps({"model": "text-embedding-3-small", "input": "zqEmbMarker", "dimensions": 1024}).encode()
def attrs(span): return {a["key"].removeprefix("langfuse.observation."): a["value"]["stringValue"] for a in span["attributes"]}
def spans():
    out = []
    for r in stub("fa-t15k-lf", 8090):
        for rs in json.loads(r["body"])["resourceSpans"]:
            for ss in rs["scopeSpans"]:
                out += ss["spans"]
    return out
if __name__ == "__main__":
    stub("fa-t15k-lf", 8090, "DELETE"); stub("fa-t15k-openai", 8080, "DELETE")
    s, h, d, t = call("answer", chat, FA)
    print("chat", s, len(d), f"{t:.2f}s", "usage in reply", b'"usage"' in d)
    s, h, d, t = call("embeddings", emb, {"X-FA-Request-Id": "req-emb-1"})
    print("emb", s, h.get("Content-Encoding"), len(d), f"{t:.3f}s")
    time.sleep(3)
    for sp in spans():
        print("SPAN", sp["name"], sp["traceId"], sp.get("parentSpanId"), sp["spanId"], sp["startTimeUnixNano"], sp["endTimeUnixNano"], attrs(sp))
    r = stub("fa-t15k-lf", 8090)
    print("POSTs", len(r), r[0]["path"], r[0]["headers"].get("Authorization", "")[:12], r[0]["headers"].get("x-langfuse-ingestion-version"))
    print("markers in OTLP", [m for m in ("zqUserMarker", "zqEmbMarker", "part1") for x in r if m in x["body"]])
    print("x-fa at openai", [k for x in stub("fa-t15k-openai", 8080) for k in x["headers"] if k.lower().startswith("x-fa")])
    base_s, _, base_d, _ = call("aux", json.dumps({"model": "gpt-6-luna", "messages": []}).encode())
    time.sleep(2)
    for mode in ("401", "hang", "500"):
        stub("fa-t15k-lf", 8090, "PUT", f"/__mode/{mode}"); stub("fa-t15k-lf", 8090, "DELETE")
        res = []
        for i in range(5):
            s, _, d, t = call("aux", json.dumps({"model": "gpt-6-luna", "messages": []}).encode(), {"X-FA-Request-Id": f"req-{mode}-{i}"})
            res.append((s, len(d) == len(base_d), round(t, 3)))
            time.sleep(0.4)
        time.sleep(3)
        print(mode, res, "POSTs", len(stub("fa-t15k-lf", 8090)))
    stub("fa-t15k-lf", 8090, "PUT", "/__mode/ok")
