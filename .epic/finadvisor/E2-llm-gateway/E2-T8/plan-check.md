verdict: PASS

E2-T8 plan check, attempt 1. Base: worktree at `f7d5395`, clean. `W/` = `context/.runtime/sde/worktrees/E2-T8/`.
No pytest, Docker or SQL was run here. One probe was run: B9 applied to a scratch copy of `kong/`, rendered with marker keys.
No blocker. Notes N1 to N4 are optional edits for the test-writer or editor.

| check | result | evidence (file:line or command) |
|---|---|---|
| AC1 body, replay | ok | `test_embed.py::test_request_body`, `::test_replay` (plan A1, A3); `test_gzip_reply` for D11/D13 |
| AC2 cache key, query not cached | ok | `::test_cache_key_and_hit`, `::test_query_not_cached` |
| AC3 failures, full text | ok | `::test_failures_are_unavailable`, three deadline tests; `test_retrieval_sql.py::test_degrades_to_fts_only` exists (`:105-240` block) |
| AC4 OR words | ok | `test_retrieval_sql.py::test_or_words_without_vector` (A5) |
| AC5 generations, up/down/up | ok | `test_v3_schema.py::test_keys_checks_and_defaults`, `test_generations.py::test_downgrade_of_0005` as `fa_owner`, `::test_rollback` |
| AC6 S3 cache | ok | `test_embedding_cache_s3.py::test_second_run_zero_calls`, `::test_corrupt_object_is_reembedded` |
| AC7 one EMBED_MODEL | ok | probe in `check_compose.sh` (A14), `test_render.py::test_compose_model_env`; red run A17 while `docker-compose.yml:151` is still a literal |
| AC8 suites, removed names | ok | plan commands 1-14; the AC grep hits only files that B2, B4, B7, B8, A2 change or delete |
| model guard | ok | `test_retrieval_sql.py::test_other_model_is_full_text_only`; `fa_app`, `fa_eval` may read the table (`0003_roles_rls.py:77-78,237`) |
| D16 `KONG_LOG_LEVEL` allow-list | ok | `test_render.py::test_debug_log_level_refused` (extended) |
| D16 `__` refused | ok | `test_render.py::test_placeholder_in_value_refused` |
| D16 anchored CI checks | ok | `test_ci_workflow.py::test_kong_jobs_run_the_checks`; lines match `ci-kong.yml:46,47,56`. Matches the two items of `follow-ups/E2-T5-entrypoint-hardening.md` |
| D13 full batch passes the cap (execution.md) | ok | existing `tests/kong/http_cases.py:201` `case_batch`, run by plan command 12 (see N3) |
| D5, D6, D11 | ok | 350 ms unchanged; migration 0008 and pins at `test_migrations.py:36`, `check_compose.sh:141,144`, `check_image.sh:139-140`; gzip test |
| "vectors of two models never compared" | ok (read side) | only comparison is `retriever.py:39,43`; guard B5 covers it; cache key has model and dim; Kong refuses a different `model` on `preserve` under the cap (`docs/spikes/S-K1.md:28`, stub) and the client refuses over-cap bodies (`transport.py:257`). Old image on 0008: docstring rule only. Write side: E4 |
| "failed or late embedding ends in full text" | ok, one corner (N1) | except list in B4 against `transport.py:146-168,249-258`; one `asyncio.timeout` per query; retriever catches `EmbedUnavailable`. `EmbedDimMismatch` propagates by arch 12.2 stage 6 |
| "wrong Kong value never prints or exposes the key" | ok for the D16 values, run | scratch probe: `debug`, `debug `, ` debug`, `DEBUG`, `verbose`, newline form, `__OPENAI_API_KEY__`/`__KONG_LLM_API_KEY__`/`__RATE__` in both variables: rc 1, no file, no marker; empty, seven levels and the stub URL: rc 0. `KONG_NGINX_*` logging is out of scope (E7-T8) |
| removed and changed names, grep | ok | `git grep --untracked` for `InputType|input_type`, `VOYAGE_(MAX_ATTEMPTS|BACKOFF_MS)`, `VoyageClient|voyage_post`, `.embed(`, `cache_key(`, `statement(`, `voyage-4`, `s_v1_voyage`, `0007`, `EMBED_MODEL`, `embed_gen|embedding_generations`: every live use is in an edit or deletion; `docs/spikes/S-V1.md` is history |
| callers of most shared symbols | ok | `embed`: only `retriever.py:105` in product code; `cache_key` (embeddings): `embeddings.py:234` and tests listed |
| tests the new seed could break | ok | `test_generations.py` renumbering (A9), `test_leak_matrix.py:161`, `test_cassettes.py:82`, `test_v3_schema.py:556`; `test_retrieval_static.py` still matches `FROM chunks, {words} q`; `test_import_rules.py` allows `llm_gateway.types` |
| paths and symbols | ok | opened: embeddings, retriever, transport, entrypoint, config, compose, check_compose, the test files named; `new_database` in `tests/integration/conftest.py:18`; `_settings_env`, `_run`, `_execute` in `test_migrations.py:57-147` |
| change-together table | ok | config, `.env.example`, compose; new keys optional; count 16 to 18 (`test_service_gate.py:44`); no new job, folder, dependency or table |
| arch match | ok | 12.2 stage 5 (3 calls, OR words), 12.10 keys, 12.6 cache key, 05-1 5.14, ADR-056 |
| stale providers, map rules, scope | ok | no provider added; no text in logs; additions beyond the ticket are the guard and D16 |
| prove-it commands | ok | `Makefile:21,41` (`PYTEST`), `scripts/check_no_litellm.sh`, `backend/scripts/{coverage_gate.sh,fit_gate.py,check_gate_committed.py}` exist |

## Fix
None required. Optional:
- N1 (B4 `_vectors`, A1): a finite value above the halfvec range (65504) passes `_finite`, then the SQL cast should fail with a `DBAPIError` the retriever does not catch (not run; real OpenAI vectors are unit length). To close it, treat such a value as `EmbedUnavailable` and add one case to `test_failures_are_unavailable`.
- N2 (A9 table): the row `:243, :244` means lines `:242` `retire (3,)` and `:243` `rollback (public, 3)`; `:244` is `activate` generation 3.
- N3 (Criteria): name `tests/kong/http_cases.py::case_batch` as the D13 proof.
- N4 (PR text): a local `.env` with `EMBED_MODEL=voyage-4` gives full text only until it is updated (plan "Also touched" already asks to say so).
