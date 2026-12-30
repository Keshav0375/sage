# The langfuse_failure row of research.md line 196: ok, 401, hang, 500 (argv "a"), closed port (argv "b").
import json, sys, time, collections
sys.path.insert(0, "/stub")
from client import call, stub
B = json.dumps({"model": "gpt-6-luna", "messages": []}).encode()
def ids(rec): return [a["value"]["stringValue"] for s in json.loads(rec["body"])["resourceSpans"][0]["scopeSpans"][0]["spans"] for a in s["attributes"] if a["key"].endswith("request_id")]
base = None
for mode in (("ok", "401", "hang", "500") if sys.argv[1] == "a" else ("ok",)):
    if sys.argv[1] == "a": stub("fa-t15k-lf", 8090, "PUT", f"/__mode/{mode}"); stub("fa-t15k-lf", 8090, "DELETE")
    res = [call("aux", B, {"X-FA-Request-Id": f"r-{mode}-{i}"}) for i in range(5)]
    base = base or (res[0][0], res[0][2])
    out = f"{sys.argv[1]}:{mode} same={all((r[0], r[2]) == base for r in res)} status={base[0]} max={max(r[3] for r in res):.3f}s"
    if sys.argv[1] == "a":
        t = time.monotonic()
        while not stub("fa-t15k-lf", 8090) and time.monotonic() < t + 15: time.sleep(0.2)
        waited = time.monotonic() - t; time.sleep(3)
        got = stub("fa-t15k-lf", 8090)
        n = collections.Counter(i for r in got for i in ids(r))
        out += f" posts={len(got)} first_post_after={waited:.1f}s own_ids_counts={[n[f'r-{mode}-{i}'] for i in range(5)]}"
    print(out)
