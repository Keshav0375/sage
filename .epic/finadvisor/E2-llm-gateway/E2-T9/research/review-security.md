verdict: PASS
sha: 40e8ed3871afe44d064d46fe0c4ee21f36f37e2b
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/config.py:142 | `RERANK_CANDIDATES` has no upper bound | Operator input, not an attacker: with it and `RETRIEVAL_CANDIDATE_LIMIT` raised to about 90 or more, the reply would pass the 1000-token cap, so each call is paid, ends `length` and is discarded (estimate, not run). Defaults 15 and 30 are safe; the request stays under 1 MiB | `le=30` |
| note | backend/src/llm_gateway/transport.py:163 | No size cap on the reply (research Decision 8, accepted) | A faulty or hostile Kong or upstream sends a very large body; it is buffered and then parsed synchronously, which `asyncio.timeout` cannot interrupt. Output tokens are capped at 1000 by the request, so this needs a broken upstream | A byte cap in the transport, in a later ticket; nothing needed here |

No blocker, no fix.

## Checked and fine

Leak probes ran on a scratch script: real `KongTransport` on `httpx.MockTransport`, markers in the query, passage, reply and error message. Failures: 500, 302, non-JSON body, 200,000-deep body, ConnectError, InvalidURL, bad gzip, non-JSON content, extra key, repeated key, `null`, string reply, `finish_reason=length`, 401-digit score, handler past the deadline, lone surrogate.

| Probe of sde:review-security | Evidence |
|---|---|
| Secrets | `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: 2 commits scanned, no leaks found. Cassette `openai_rerank.json` has no headers and no key; `.env.example` and compose only remove the Voyage lines and add `RERANK_CANDIDATES`; the integration test uses the throwaway `unit-kong-llm-key` |
| Secret in output | All failures gave `rerank failed: <HTTP n, deadline exceeded, class name or unexpected response>`; no marker, key or host in `str`, `repr` of the error or client; key not in `repr(settings)` |
| Exception chain | `__cause__` and `__context__` are `None` in every case (rerank.py:152 raises after the `try` statement, outside every handler) |
| Identity spoofing | does not apply: no tenant, user, role or `as_of` is read; `rerank_passages` has no caller in `src/` (grep) |
| Authorization | does not apply: no new route |
| Text leak | rerank.py:168 logs `str(exc)` only (status or class); `ledger_usage_missing` holds ids and counts. No marker in structlog output or stdlib DEBUG capture; httpx's INFO line holds the Kong URL and status only, no body. `tests/unit/test_rerank.py` passed |
| Injection (hostile passage) | Passages with `"}]}`, `\"`, U+2028, NUL, `</s>` and nested JSON: the user content `json.loads` back to exactly `{question, candidates}`, 2 messages, no extra top-level body key. Ids outside 0..n-1 never index a list (rerank.py:90); scores are strict ints 0 to 100. A passage can still argue for its own high score, which no schema stops (research Decision 4) |
| Outbound requests | Only `{KONG_LLM_BASE_URL}/aux` (transport.py:247); no redirect followed (302 case fails); `trust_env=False`; Voyage host and its key path removed |
| Unbounded use: time | rerank.py:135 `asyncio.timeout(RERANK_TIMEOUT_MS)`, field `gt=0, le=60000`, default 1500; slow handler gave `deadline exceeded` |
| Unbounded use: size | 1.1 MB question gave local 413 with 0 requests sent; `max_completion_tokens` 1000 |
| Unbounded use: count | One `post_json` call, no loop; `llm-aux` has `"retries": 0` (kong/kong.yml.tmpl:29); candidates sliced at rerank.py:163 |
| Unbounded use: budget reservation | does not apply here: no caller yet; wiring is E2-T11 |
| Exposure | does not apply: no port, path or security group change |
| CI trust | does not apply: no workflow change |
| Dependencies | does not apply: `poetry.lock` unchanged (only a comment line left `pyproject.toml`) |
| Images | does not apply: no Dockerfile change |

### Settings validators, before (origin/master) and after

Run on a scratch script that loads both `config.py` files. Every row was identical before and after.

| Key | blank | non-ASCII | placeholder `REPLACE_ME` |
|---|---|---|---|
| `KONG_LLM_API_KEY` | refused, empty | refused, printable ASCII | refused, placeholder |
| `KONG_LLM_BASE_URL` | refused | `kéy` refused; `https://hé.example` accepted (as before) | refused |
| `COGNITO_JWKS_URL` (with the Cognito trio) | unset | `kéy` refused; `https://hé.example` accepted (as before) | refused |
| `PERSIST_BUCKET` | unset | `kéy` accepted (as before) | unset |

Also identical: remote http and userinfo URLs are refused for both URL keys; a newline in the key or a URL is refused. The new `RERANK_MODEL == AUX_MODEL` check adds a refusal and weakens nothing; its message holds key names only.

`pytest tests/unit/test_rerank.py tests/test_settings.py`: 142 passed. Worktree clean after all runs.

## Not checked
| check | why |
|---|---|
| `make test-integration`, `tests/integration/test_rerank_stub_kong.py`, docker compose | the tester owns that stack |
| Live OpenAI or Kong behaviour, including whether a model follows an injected instruction | no key; no live or paid call. UNVERIFIED |
| Kong access log whitelist for `/llm/aux` | `kong/` is not in this diff |
| PII redaction, `llm_egress_ack`, budget reservation | E2-T11; no caller of the client exists yet, so the diff opens no egress path |
| Ledger row for a call cut by the deadline | known gap owned by E2-T13 |
