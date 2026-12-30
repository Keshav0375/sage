# E2-T2 research check, attempt 1

verdict: PASS

No key, no paid call, no request to a real provider API. Public OpenAI doc pages and SDK type files were read on 2026-12-30.

| claim or check | result | evidence |
|---|---|---|
| Criteria C1 to C5 have code facts, files and a test | ok | `research.md` Criteria, Files to change and Tests tables. Every test name in the ticket appears |
| run.sh line claims (key, render, mount, stub, readiness, flag exit) | ok | opened `run.sh` 1-809: 40, 54-57, 73-88, 18-31, 804-805 say what is claimed |
| Table of readers of stub output, against a full read of run.sh | ok, no missed check | rows 1-14, `routes_loaded`, `defaults_phase`, `fallback_lines` compared. The one extra read, `X-Kong-LLM-Model` in row 11, is a header Kong sets |
| Stub change passes through `ai-proxy` `llm/v1/chat` with JSON content (row 4 equality, usage plugin) | ok | tried: `kong.yml` plus a stub copy streaming JSON with quotes, `/` and non-ASCII: 6 of 6 `data:` payloads equal, usage line 7351 / 2467 / 5813. `run.sh` itself was not run |
| stub_openai.py, kong.yml, kong-fallback.yml claims | ok | stub 165-173 (gap, split); `kong-fallback.yml:22`; `kong.yml:28-51`; run.sh 46-51 counts `kong.yml` lines |
| conftest, ci-backend.yml, ruff.toml, Makefile, httpx pin | ok | `conftest.py:160-171`; `ci-backend.yml:60-67, 119-121`; `ruff.toml` line 100, E F I N UP B A SIM; `poetry.lock` httpx 0.28.1 |
| Callers of `s_k1`, the stub and the result test | ok | `git grep`: only `test_spike_result_files.py` (reads `S-K1.md`) and `docs/spikes/S-K1.md`. No unlisted caller |
| Arch citations and line numbers | ok | 12-ai-system.md 36, 41, 42, 48, 52, 56, 58, 118; 12-1 15, 34, 35, 38; 06:107. None is superseded text |
| Explicit cache mode and breakpoint | ok | SDK `completion_create_params.py` (`prompt_cache_options`), `chat_completion_content_part_text_param.py` (`mode: "explicit"`); caching guide: no breakpoint means no cache and no writes; 1,024 minimum. The guide's examples are Responses API only, so the Chat form rests on the SDK types |
| Strict json_schema | ok | structured outputs guide: all fields required, `additionalProperties: false`, keys in schema order, `minimum`/`maximum` on base models. SDK `response_format_json_schema.py` has `strict`. "First request is slower" was not seen on the page; it only adds a warm-up call |
| Usage fields | ok | SDK `completion_usage.py:43-47` `cache_write_tokens`, `cached_tokens`, both optional |
| Price table, effort `none`, tier limits | ok | pricing and both model pages give the same numbers as `research.md` and arch 12.3 |
| 2,000 stub calls at 7351 / 6199 / 2467 | ok | luna: $0.0021236 a call, $4.247 in total, over the $4 default |
| Expected live spend $0.19 and $2.98 | ok | recomputed $0.187 and $2.98 (stability included). `s_l1.py` stub run at the fixed usage is about $0.51, under $1 |

## Docker trial (kong:3.9.5 from the local cache)

`kong-live.yml` was written from the block in `research.md`, with the two placeholders rendered by the `sh -c` command and `umask 077`.

| point | result |
|---|---|
| Config loads, Kong starts, `bash` + `/dev/tcp` readiness | yes |
| `/llm/answer`, `/degrade`, `/aux` | 200; stub got `POST /v1/chat/completions` (no trailing slash), Kong's header, no `apikey` |
| `/llm/embeddings` (`preserve`) | 200 with the configured model or no model; stub got `POST /v1/embeddings`. Another model: 400 `cannot use own model` |
| `/llm/answer/x`, `/llm/answer/`, `/llm/answerx` | 404 |
| `/etc/ssl/certs/ca-certificates.crt`, `/usr/bin/bash` | both exist; `/tmp/kong.yml` is `-rw------- kong` |
| Three `KONG_NGINX_PROXY_PROXY_SSL_*` values | Kong starts; `nginx-kong.conf:108-110` has `proxy_ssl_trusted_certificate`, `proxy_ssl_verify on`, `proxy_ssl_verify_depth 5` |
| Verification acts, on chat and embeddings (local https stub) | system CA store and self-signed upstream: 502, "certificate verify error". Own CA and matching name: 200. Wrong name: 502, "does not match". SNI is the upstream host |

So the `research.md` Unverified rows on regex paths, the upstream path, `bash`/`/dev/tcp` and the three TLS values are now measured with a stub. Only the path to the real provider stays UNVERIFIED.

Left behind: a safety check refused the container removal, so the test containers are stopped, not removed. To remove them by hand: containers and networks with label `fa.spike=rc-e2t2-12153` (8 containers, networks `rc-e2t2-12153-net`, `-tls`, `-k1`). Scratch files, with a throwaway self-signed key, are in `/private/tmp/claude-501/s/498598513722/scratchpad/e2t2/`.

## Notes for the planner (not failures)

1. `research.md` Tests, C3: the widened verdict pattern `( \(.+\))?` adds a capture group, so `result, verdict, fallback = found.groups()` in the proposed code would raise. Use `(?: \(.+\))?`.
2. The proposed test needs a passing row's live `Fallback:` to start with `none needed`. This is only in `research/scripts-tests-ci.md`; the renderer must write it.
3. The `up.sh stub` smoke call to `/llm/embeddings` must send `text-embedding-3-small` or no model.
4. The embeddings reply has no `id`, so the `--live` refusal of the stub triggers on a chat reply only. It must end the run before the note is written.
5. The record-only items of S-L1 (schema-valid share, output tokens, `store: false` accepted, cached and write tokens) are listed in the ticket, not restated in `research.md`.

## Differences from ticket, arch or decision.md

| point | against | status |
|---|---|---|
| Chat routes are plain services with `request-transformer`, not `ai-proxy` | ticket Create list | D11, D12 win |
| Stub rows say `Verdict: FAIL (not measured)`, fallback not started | ticket "Verdict: PASS or FAIL"; `sde:spike` default | follows D5 |
| Rerank sends `max_completion_tokens: 1000` | ticket and E2-T9 body name no cap | ASSUMPTION, named in the note |
| A hedge run needs `--budget-usd 8` | ticket default 4 | default kept |
| Rate tier row passes on tokens per minute only | arch 12.15: the Build tier passes on tokens but its $500 cap is too small for L1 | matches the ticket; worth a line in `S-L1.md` |
| `apikey` is still forwarded on `/llm/embeddings` when `KONG_LLM_API_KEY` is set | ticket runs the spike Kong without `apikey` | documented (`env -u`), Decision 16 |

## Missing
None.
