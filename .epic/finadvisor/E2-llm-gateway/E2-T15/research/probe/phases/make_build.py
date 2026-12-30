"""Copy the real kong/ files into build/ and add the probe plugin. Args: worktree, build dir."""

from __future__ import annotations

import sys
from pathlib import Path

worktree, build = Path(sys.argv[1]), Path(sys.argv[2])
kong = worktree / "kong"

docker = (kong / "Dockerfile").read_text()
assert "KONG_PLUGINS=bundled " in docker
docker = docker.replace("KONG_PLUGINS=bundled ", "KONG_PLUGINS=bundled,langfuse-tracer ")
# 0755, not 0644: --chmod also applies to the directory COPY creates, and `kong` must enter it.
docker = docker.replace(
    "ENV KONG_DATABASE=off",
    "COPY --chmod=0755 plugins/langfuse-tracer/ /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer/\n"
    "ENV KONG_DATABASE=off",
)
(build / "Dockerfile").write_text(docker)
(build / "entrypoint.sh").write_text((kong / "entrypoint.sh").read_text())

template = (kong / "kong.yml.tmpl").read_text()
key_auth = '{"name": "key-auth"'
template = template.replace(key_auth, '{"name": "langfuse-tracer", "config": {}},\n        ' + key_auth)

# Probe-only route: embeddings with request-transformer asking for identity (variant a2).
start = template.index('    {"name": "llm-embeddings"')
end = template.index("\n  ]\n}", start)
extra = (
    template[start:end]
    .replace("llm-embeddings", "llm-embeddings-id")
    .replace("~/llm/embeddings$", "~/llm/embeddings-id$")
    .replace("Accept-Encoding:gzip", "Accept-Encoding:identity")
)
template = template[:end] + ",\n" + extra + template[end:]
(build / "kong.yml.tmpl").write_text(template)
print("plugin entries:", template.count('"langfuse-tracer"'))
