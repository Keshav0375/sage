verdict: PASS
sha: eab32b2a6bdab4dda9cdc6309edb748912d62055

All runs below are the acceptance checker's own, at this sha, through `worktree.py run E2-T8`. Logs are in the session scratch folder `t8/`.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. Body is exactly model, input, dimensions 1024; cassette replay, input order, 0 live calls | met | `tests/unit/test_embed.py` 42 passed, incl. `test_request_body` (both bodies compared as whole dicts) and `test_replay`. The cassette reply lists index 1 first and the URL is `http://localhost:8000/llm/embeddings`. |
| 2. Same text twice gives one call; key holds sha256, model, dim; query path never cached | met | `test_cache_key_and_hit` and `test_query_not_cached` PASSED |
| 3. 429 x3, transport error, bad body, over the time limit give EmbedUnavailable; retriever returns full text, degraded | met | `test_failures_are_unavailable` (all cases, in the 42 passed); `test_degrades_to_fts_only` passed on real Postgres as fa_app; live composition in X3 |
| 4. OR words without a vector; websearch_to_tsquery with one; `-custody "rule` raises nothing | met | `test_or_words_without_vector` passed (`tests/integration/test_retrieval_sql.py`) |
| 5. Generations 1 retired, 2 active; gen 2 index; new tenant points at 2; up, down, up | met | `test_keys_checks_and_defaults` and `test_downgrade_of_0005` passed; `check_compose.sh` printed `ok: alembic 0008, /healthz and /readyz 200`. Index used: `test_active_generation_only_and_hnsw_used` passed. |
| 6. S3 cache: second run 0 calls; corrupt object embedded again | met | `test_second_run_zero_calls`, `test_corrupt_object_is_reembedded` passed (3 of 3 in the file) |
| 7. check_compose.sh fails when api and kong differ in EMBED_MODEL | met | Worktree: `ok: api and kong share EMBED_MODEL`, exit 0. Scratch copy with the literal restored on kong (`RUNTIME=0`): `EMBED_MODEL: {'api': 'probe-embed-model', 'kong': 'text-embedding-3-small'}`, `FAIL: api and kong do not share EMBED_MODEL`, exit 1 |
| 8. test-unit, test-integration, fit_gate --check, check_gate_committed, check_compose pass; removed names gone | met | unit 871 passed; integration 131 passed; fit_gate exit 0 (synthetic DEMO set); gate-committed exit 0; check_compose exit 0; the `git grep` prints nothing (exit 1) |
| X1. Embeddings ask for gzip; gzip reply decoded in a test | met | `test_request_body` asserts `accept-encoding` holds gzip; `test_gzip_reply` PASSED (gzipped body decoded, ledger row from its usage) |
| X2. retrieval does not import KongTransport | met | only hit: `backend/src/retrieval/embeddings.py:24: from src.llm_gateway.types import KongPost` |
| X3. Over EMBED_QUERY_TIMEOUT_MS in total gives EmbedUnavailable, then full text with degraded=True | met | own test on a scratch copy (real EmbedClient, KongTransport, Retriever, Postgres; default 350 ms, 3 attempts): back-off case and slow-attempts case both raise "deadline" at 0.352 s; retriever returns the chunk with `degraded=True`. 45 passed with the four integration files above. |
| X4. Render refused for `KONG_LOG_LEVEL="debug "`, `__` in EMBED_MODEL and in OPENAI_UPSTREAM_URL, no marker key in output | met | `kong/entrypoint.sh render` with marker keys: control exit 0; five bad values (including `a__b` and a placeholder marker) exit 1, no marker in output, no file written; `tests/kong` 10 OK |
| X5. EMBED_MODEL differs from the generation's model_id gives full text, degraded | met | `test_other_model_is_full_text_only` passed: only the word-matching chunk, `degraded`, reason `embed_model_mismatch` |

Other checks: `git status --porcelain` empty; HEAD equals the sha in tests.md and review.md; diff is ticket plus D16 work only; no TODO, FIXME, key or `.env`; no Claude attribution; the one new `noqa` pair is the replay fixture import. `ruff check`, `ruff format --check`, `mypy src/` clean; `tests/ci` 71 OK; `check_kong.sh` all ok (exit 0). The container list is unchanged from the start of this check and no compose project is left.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- UNVERIFIED (stub, no OpenAI key): real reply shape, gzip, latency against 350 ms, retrieval quality (E9-T1).
- `KONG_LOG_LEVEL_FILE` and `KONG_NGINX_PROXY_ERROR_LOG` can still turn on debug logging (`follow-ups/E2-T8-kong-debug-log-variables.md`).
- Review notes N1 to N15 in `review.md` stay open; N15 (local `.env` with `EMBED_MODEL=voyage-4`) belongs in the PR body.
- An api image rollback needs `alembic downgrade 0007` first.
- Containers from earlier tickets (`rc-e2t2-*`, `e2t1probe-kong2` and others) were there before this check and were left alone.
