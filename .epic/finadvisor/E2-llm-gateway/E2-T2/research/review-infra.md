verdict: FAIL port-8100-false-ready
sha: a487aa9c8e536f23fb0f5fdaf00ce9a6f0c7c3af
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/scripts/spikes/s_k1/up.sh:101-106 | Readiness is checked only inside the container. On OrbStack, `docker run -p 127.0.0.1:8100` also succeeds while another process already listens on 127.0.0.1:8100. | Reproduced: it prints `Kong is ready on http://127.0.0.1:8100/llm (stub)`, exits 0, and the other process answers. In `live`, the scripts would send the passages and, if set, `KONG_LLM_API_KEY` to it; they refuse only the stub's reply id (s_l1.py:426, s_e1.py:272). | After `remove_all` (line 87), before `trap cleanup EXIT`, add the 4 lines below. Tested on a copy. |
| fix | backend/scripts/spikes/s_k1/kong-live.yml:64-75 | `/llm/embeddings` has no plugin that removes `apikey`; the three chat routes do. | Stub received `/v1/embeddings` with `apikey= dummy-client-key`. In a live run with `KONG_LLM_API_KEY` exported, that key goes to api.openai.com. The only guard is the `env -u` instruction in the notes. | Add to the `llm-embeddings` route plugins: `- name: request-transformer` / `config: {remove: {headers: ["apikey"]}}`. Tested on a copy: 200, stub gets `authorization=Bearer demo-stub`, `apikey=None`. Then update the warning text at s_l1.py:603-604 and s_e1.py:392-393, the two notes under docs/spikes/, and any test that pins it. |

Fix for row 1:
```bash
if (exec 3<>/dev/tcp/127.0.0.1/8100) 2>/dev/null; then
  echo "up.sh: 127.0.0.1:8100 is already in use; nothing was started" >&2
  exit 1
fi
```

## Port conflict evidence (OrbStack, Engine 29.4.0, macOS arm64)
Listener on **127.0.0.1:8100** (my own, `server: BaseHTTP Python/3.14`):
```
up.sh: Kong is ready on http://127.0.0.1:8100/llm (stub)
up.sh exit 0
lsof: Python 15748 ... TCP 127.0.0.1:8100 (LISTEN)        <- the only listener on the host
docker: fa-s-k1-live-kong | Up ... 127.0.0.1:8100->8000/tcp   <- docker claims the port
POST http://127.0.0.1:8100/llm/answer -> HTTP/1.0 200 {"id": "SQUATTER", "who": "other host process", "choices": []}
listener log: SQUATTER got POST /llm/answer apikey= dummy-client-key
```
`http://localhost:8100` gave the same answer. No error or warning at any point.

Listener on **0.0.0.0:8100**: refuted. up.sh exit 0, both `*:8100` (Python) and `127.0.0.1:8100` (OrbStack) listen, and the POST gets `chatcmpl-stub` with `Via: 1.1 kong/3.9.5`. The listener log stayed empty. The more specific bind wins.

With the fix: first `up.sh stub` exit 0; a second one over the running stack exit 0 (no false positive); with the 127.0.0.1 listener it prints `already in use; nothing was started`, exit 1, nothing left.

## Checked and fine
- Four routes, stub mode -> answer, degrade, aux, embeddings 200; `answer/x`, `degrade/x`, `aux/x`, `embeddings/x` 404.
- Bind -> `docker ps` shows `127.0.0.1:8100->8000/tcp`; lsof shows one listener on 127.0.0.1; the LAN address is refused (curl exit 7); the stub publishes no port.
- Headers at the stub, caller sends `apikey` -> chat routes: `authorization=Bearer demo-stub`, `apikey=None`. Embeddings: forwards `apikey` (row 2).
- Caller's own `Authorization: Bearer dummy-caller-token` -> replaced by `Bearer demo-stub` on answer and embeddings.
- Blank key -> unset, empty, spaces, tab+newline: each exit 2 with `OPENAI_API_KEY is blank; nothing was started`; a logging `docker` on PATH recorded 0 calls.
- TLS (own kong:3.9.5, `--network none`, dummy key) -> CA file exists (113 certs); rendered nginx-kong.conf:108-110 has `proxy_ssl_trusted_certificate`, `proxy_ssl_verify on`, `proxy_ssl_verify_depth 5`; `proxy_ssl_server_name on`; `Kong is healthy`; `/tmp/kong.yml` is mode 0600.
- TLS is enforced -> a self-signed upstream inside that container gives 502 on answer and embeddings, log `upstream SSL certificate verify error: (18:self-signed certificate)`.
- `down` and failed starts -> no container or network with `fa.spike=s-k1-live` after `down`, after a Kong that exits (exit 1), a missing image (exit 1) and TERM during start (exit 1).
- `bash -n up.sh` 0; `shellcheck up.sh` 0.
- run.sh with the changed stub -> exit 0; all rows PASS except `response_format` FAIL, the known S-K1 row 2 (D11).
- kong-live.yml against D11/D12 -> chat routes are plain services with request-transformer, exact paths, `retries: 0`; no key literal. The ticket bullet that says `ai-proxy` for chat is superseded by D11.

## Not checked
- `up.sh live` with a non-blank key -> forbidden; its three env values were proven in my own container, not through up.sh.
- A real call to api.openai.com, and verification of its real certificate chain -> no network or key.
- Port conflict on Docker Desktop or Linux -> only OrbStack is here. There `docker run` would likely fail with "port is already allocated" instead.
- s_l1.py and s_e1.py against this stack -> they are outside the Kong and docker scope of this review.

## End state
No `fa.spike=s-k1-live` container or network, `fa-rv-infra-tls` removed, nothing listens on 8100, my listeners are stopped, worktree clean at a487aa9. The `rc-e2t2-12153-*` containers (8, all exited) and networks (3) were there before I started; I did not touch them.
