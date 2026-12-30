"""Writes the DB-less Kong config of the E2-T15 queue probe to stdout."""

import json

STUB = "fa-t15q-stub"
OK = f"http://{STUB}:8080/lf/ok"


def route(name, plugin=None, buffering=False):
    out = {"name": name, "paths": [f"/{name}"], "response_buffering": buffering, "plugins": []}
    if plugin is not None:
        out["plugins"] = [{"name": "t15q", "config": {"name": name, **plugin}}]
    return out


routes = [
    route("nop"),
    route("ok", {"endpoint": OK}),
    route("hang", {"endpoint": f"http://{STUB}:8080/lf/hang"}),
    route("e500", {"endpoint": f"http://{STUB}:8080/lf/500"}),
    route("dns", {"endpoint": "http://nohost.invalid/lf"}),
    route("refused", {"endpoint": f"http://{STUB}:9/lf"}),
    route("blackhole", {"endpoint": "http://10.255.255.1/lf"}),
    route("throw", {"endpoint": OK, "mode": "throw", "max_retry_time": -1}),
    route("full", {"endpoint": f"http://{STUB}:8080/lf/slow", "max_entries": 3}),
    route("logsunbuf", {"endpoint": OK, "log_probe": True}),
    route("logsbuf", {"endpoint": OK, "log_probe": True}, buffering=True),
    route("coal", {"endpoint": OK, "max_batch_size": 100, "max_coalescing_delay": 30}),
    route("reload", {"endpoint": f"http://{STUB}:8080/lf/500", "max_retry_time": 20}),
    route("stop", {"endpoint": f"http://{STUB}:8080/lf/hang"}),
    route("tls1", {"endpoint": f"https://{STUB}:8443/lf/ok", "max_retry_time": -1}),
    route("tls2", {"endpoint": f"https://{STUB}:8444/lf/ok", "max_retry_time": -1}),
    route("tlswrong", {"endpoint": f"https://{STUB}:8445/lf/ok", "max_retry_time": -1}),
    route("pubeu", {"endpoint": "https://cloud.langfuse.com/api/public/health", "mode": "get"}),
    route("pubus", {"endpoint": "https://us.cloud.langfuse.com/api/public/health", "mode": "get"}),
]

print(
    json.dumps(
        {
            "_format_version": "3.0",
            "services": [
                {"name": "up", "url": f"http://{STUB}:8080/v1/chat/completions", "retries": 0, "routes": routes}
            ],
        },
        indent=1,
    )
)
