verdict: PASS
sha: b9d8964474381cb2d19e691c58bf1533e2387a87

Security lens, attempt 2. Scope: `a487aa9..b9d8964`. Paths are in the worktree; `K1/` = `backend/scripts/spikes/s_k1/`.

## First-review findings
| # | state | evidence (produced in this review) |
|---|---|---|
| 2 apikey on `/llm/embeddings` | fixed (by config reading; docker proof is the infra reviewer's) | Parsed K1/kong-live.yml route by route: answer, degrade, aux remove `Authorization`, `apikey`; embeddings removes `apikey` only. No global or service plugins. `Authorization` on embeddings still comes from `ai-proxy` `auth.header_name` (K1/kong-live.yml:72-78), and request-transformer (priority 801) runs before ai-proxy (770) (priorities from knowledge). |
| 3 proxy gets apikey and prompts | fixed | Local proxy listener in HTTP_PROXY, HTTPS_PROXY, ALL_PROXY (both cases), no NO_PROXY; `stub_openai.py` handler on a second free port; dummy key. HEAD `s_l1.py`: exit 0, proxy 0 connections, stub 8 requests. HEAD `s_e1.py`: exit 0, proxy 0, stub 8. Control with the a487aa9 scripts: each sent its first POST to the proxy (1 connection, stub 0). |
| 8 recipe never says `up.sh down` | fixed | `down` is the last live step in s_l1.py:5-6, s_e1.py:5-6, the render code (s_l1.py `_note`, s_e1.py `_note`), docs/spikes/S-L1.md:173 and docs/spikes/S-E1.md:104, with the same wording in code and notes. Path `scripts/spikes/s_k1/up.sh` is right from `backend/`, the folder both the notes and docstrings name. `down` needs no env (K1/up.sh `down)` branch). |

## What `trust_env=False` drops (httpx 0.28.1)
Proxy env variables and the system proxy (`_client.py:685,1399`), and `SSL_CERT_FILE` / `SSL_CERT_DIR` (`_config.py:34-37`). netrc is not applied automatically in this version (only through `NetRCAuth`). The scripts call plain http on 127.0.0.1, so they need none of it. Only a `KONG_LLM_BASE_URL` set to an https host with a private CA, or reachable only through a proxy, would now fail; neither is in the ticket.

## New findings from the fix commit
No leak or new exposure found.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | K1/kong-live.yml:68-71 | No test holds the four `apikey` removals (no test under backend/tests/spikes reads kong-live.yml or up.sh, so the port check is untested too). | A later editor drops the block, and `s_e1.py --live` run with KONG_LLM_API_KEY exported and without `env -u` sends the consumer key to OpenAI with a green suite. | Assert it in E2-T5's Kong checks (arch 08 line 48). |

## Checked and fine
- gitleaks: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` -> "3 commits scanned", "no leaks found".
- Error messages: `NOT_THE_STUB` is a fixed string (s_l1.py), no key, prompt or reply body. The `--out` message holds only the path the user typed. The port-check message in K1/up.sh is fixed text.
- Notes: the changed lines hold no key, header, URL or reply text.
- Without `--live` against a non-stub: by reading, the run stops after the first 200 chat reply in both scripts (S-E1 before any embedding call).
- `--out`: checked while parsing, before any request.
- Port check (K1/up.sh:81-85): runs after `remove_all` and before the trap, network and containers, so on refusal the key has not reached a container. It probes 127.0.0.1, the address the scripts use.
- `pytest tests/spikes`: 77 passed. Worktree `git status` clean afterwards.
- Lock files and Dockerfiles: not changed.

## Not checked
- Anything in a running Kong (header removal, ai-proxy Authorization) and the port check against a real listener: no docker and no port 8100, the infra reviewer owns both.
- `up.sh live` and `--live` against a real host: not allowed.
- The notes from the first review (KONG_LLM_BASE_URL in the live line, `sed` argv, mutable Kong tag, `down` hiding errors): untouched by the fixes, not looked at again.
