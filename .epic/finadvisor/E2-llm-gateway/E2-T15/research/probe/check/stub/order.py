# research.md Tests row langfuse_failure: ok, hang, 500, 401; 5 plain calls a mode; poll 15 s for a POST.
import json, sys, time
sys.path.insert(0, "/stub")
from client import call, stub
B = json.dumps({"model": "gpt-6-luna", "messages": []}).encode()
T0 = time.monotonic()
for mode in ("ok", "hang", "500", "401"):
    stub("fa-t15k-lf", 8090, "PUT", f"/__mode/{mode}"); stub("fa-t15k-lf", 8090, "DELETE")
    slow = max(call("aux", B, {"X-FA-Request-Id": f"r-{mode}-{i}"})[3] for i in range(5))
    end = time.monotonic() + 15
    while not stub("fa-t15k-lf", 8090) and time.monotonic() < end:
        time.sleep(0.2)
    first = len(stub("fa-t15k-lf", 8090))
    time.sleep(3)  # quiet time, as the script's waiting rule
    got = stub("fa-t15k-lf", 8090)
    ids = [[a["value"]["stringValue"] for r_ in [r] for s in json.loads(r_["body"])["resourceSpans"][0]["scopeSpans"][0]["spans"]
            for a in s["attributes"] if a["key"].endswith("request_id")] for r in got]
    print(f"{time.monotonic()-T0:6.1f}s mode={mode} slowest_call={slow:.3f}s post_seen_within_15s={bool(first)} posts={len(got)}")
    for r, i in zip(got, ids):
        print("      ", r["mode"], i)
