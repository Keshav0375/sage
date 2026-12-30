verdict: FAIL consumer-key-and-proxy-exposure
sha: a487aa9c8e536f23fb0f5fdaf00ce9a6f0c7c3af

Paths are in the worktree. `K1/` = `backend/scripts/spikes/s_k1/`. No path was found by which OPENAI_API_KEY reaches git, a note, a host log, an argv on the host or a server other than api.openai.com (see the trace; docker itself not run).

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | K1/kong-live.yml:57-80 | `/llm/embeddings` has `ai-proxy` `preserve` only, nothing removes `apikey` (the three chat routes do, lines 20, 37, 54). No key-auth here, so no `hide_credentials` either. | A user with KONG_LLM_API_KEY exported follows the docstring (`s_l1.py:5`, `s_e1.py:5`: "up.sh live, then add --live", no `env -u`) and `s_e1.py --live` sends the FinAdvisor consumer key to api.openai.com on every embedding call. | Add `request-transformer` with `remove.headers: ["apikey"]` to the embeddings route (it runs before ai-proxy) and assert in a test that every route removes it; then drop or shorten the `env -u` note. The note is not enough: it is prose that a person must remember, it is missing from both docstrings, and arch 08 line 48 requires that the consumer key is not sent to OpenAI. The pass-through is by reading plus the diff's own note; not run here. |
| fix | backend/scripts/spikes/s_l1.py:98-103 | `httpx.AsyncClient` keeps `trust_env=True`, so proxy variables apply to the `http://127.0.0.1:8100` base URL too. | A user whose shell has HTTP_PROXY or ALL_PROXY set and no NO_PROXY for 127.0.0.1 runs either script: the proxy receives the `apikey` header and every prompt in clear text. Proven: httpx 0.28.1 picks `proxy.invalid:3128` for `http://127.0.0.1:8100/llm/answer`. (It would also distort the latency numbers.) | `trust_env=False` in `make_client`, one argument; both scripts use it. |
| note | backend/scripts/spikes/s_l1.py:99 | `KONG_LLM_BASE_URL` is used as given (any host, plain http). | A shell that still exports the URL of another Kong sends the key and the synthetic prompts there. It is the documented knob, so the user asked by setting it. | Add `-u KONG_LLM_BASE_URL` to the live command in the notes. |
| note | backend/scripts/spikes/s_l1.py:605-607, s_e1.py:394-396 | The live recipe never says `up.sh down`. | Kong stays on 127.0.0.1:8100 with the real key and no apikey: any local process or user can spend it until someone runs `down`. | Add `down` as the last step of the live command. |
| note | K1/up.sh:95-96 | `sed` gets the expanded key in its argv inside the container. | Visible for milliseconds in `docker top`; on a Linux host, to any local user through `/proc/<pid>/cmdline`. Not visible to host users on Docker Desktop for macOS. | Accept for a spike, or render with a shell builtin; consider in E2-T5. |
| note | K1/up.sh:12 | `kong:3.9.5` is a mutable tag (the python image is pinned by digest); `S_K1_KONG_IMAGE` may replace it. | The image receives the real key in its environment. | Pin the digest. |
| note | K1/up.sh:67-71 | `down` hides every `docker rm` error and exits 0. | If `down` runs against another docker context than `up` did, or `rm` fails, the container that holds the key stays and nothing says so. | After removal, fail if `docker ps -aq --filter label=fa.spike=s-k1-live` is not empty. |
| note | K1/up.sh:44 | The mask covers `Bearer <chars without space or quote>` only. | A key pasted with a space or `"` would be partly unmasked if Kong echoed the config value. Real OpenAI keys hold neither. | None needed. |

## OPENAI_API_KEY through `up.sh live`
- 54-58: blank or whitespace-only key exits 2 before any docker call. Only the variable name is printed.
- 60: exported as `S_K1_AUTH_HEADER`; upstream is the constant `https://api.openai.com` (61) and overrides any inherited value. `stub` overwrites the header with `demo-stub` (50-51) and passes no key to a container.
- 98-102: `-e S_K1_AUTH_HEADER` by name only, so no key in the host argv. `docker inspect` shows it (accepted, D11, stated at up.sh:5-6).
- 95-97: single-quoted, expands in the container. `umask 077` before `/tmp/kong.yml`. `sh -c` argv holds the variable name, not the value; `sed` argv holds the value (note above).
- Odd characters (`|`, `&`, `\`, newline, `"`) would break or corrupt the render. OpenAI keys use letters, digits, `-`, `_`. GNU sed errors report a position, not the expression (from knowledge, not run here).
- Failure: `set -e` or `wait_ready` -> EXIT trap (30) removes containers; `docker run` errors do not print environment values; container logs go through the mask (44). HUP/INT/TERM are trapped (83). `kill -9` leaves the container.
- Success: the container keeps running with the key until `down`.
- TLS: proxy certificate verification is switched on for live (63-65).

## KONG_LLM_API_KEY: who receives `apikey`
| route | first receiver | OpenAI gets it |
|---|---|---|
| answer, degrade, aux | spike Kong (or the KONG_LLM_BASE_URL host, or a proxy) | no, removed (kong-live.yml:20, 37, 54) |
| embeddings | same | yes (row 1) |
In `stub` mode the stub records the header in memory; it has no published port.

## Ports and reach
- Kong: `-p 127.0.0.1:8100:8000` only, no apikey. Every local process and user can call `/llm/*`. 8443 and the admin port are not published.
- Status listener: 127.0.0.1:8100 inside the container. Stub: no published port, reachable from the Kong container on `fa-s-k1-live-net` only; it is removed before a live start (80).
- Other containers on other docker networks have no route by name or network; a container can reach host loopback publishes only if the docker setup allows it (not tested).

## Checked and fine
- Secrets in git -> `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: 2 commits, no leaks. `.env` and `backend/.env` are ignored.
- Redirects -> `follow_redirects` is False; a canned 307 to another host was not followed.
- Error output -> scripts print status codes only, request exceptions are caught without their text; both test files assert a 401 body is not echoed (read, not run by me).
- Notes and `--out` -> hold argv (no key option exists) and numbers; no header, URL or environment value. Committed notes hold no key.
- Passages file -> 30 generic invented policy texts and 7 questions; no firm name, person, address, account number, URL or key.
- Outbound hosts in live mode -> api.openai.com only, both for the plain services and `ai-proxy` (kong-live.yml placeholders).
- Worktree -> clean after the probe (probe script in the scratchpad).

## Not checked
- Anything in a running Kong: embeddings header pass-through, whether the `KONG_NGINX_PROXY_PROXY_SSL_*` values take effect (including host name check on the ai-proxy route), Kong log content with a bad key -> no docker (infra reviewer owns it).
- `up.sh live` and `--live` -> not allowed.
- GNU sed and Kong YAML error text with odd key characters -> no docker, no gsed.
- Kong anonymous usage reports (on by default) -> not looked at; they are not known to carry config values.
