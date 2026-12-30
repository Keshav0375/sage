verdict: FAIL voyage-post-unpinned
sha: eab32b2a6bdab4dda9cdc6309edb748912d62055

Product code: no wrong result found. The one failing item is lost test coverage on code that stays until E2-T9.

Paths are under `context/.runtime/sde/worktrees/E2-T8/`. `E` = `backend/src/retrieval/embeddings.py`, `R` = `backend/src/retrieval/retriever.py`, `UT` = `backend/tests/unit/test_embed.py`, `IT` = `backend/tests/integration`.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/src/retrieval/embeddings.py:64-77 | Deleting `test_voyage_embed.py` left three behaviours of `voyage_post` (still live for rerank) with no test. Proved by mutation: 78/78 in `test_rerank.py` + `test_embed.py` still pass with each. | (a) Drop `headers=headers` at :67: every rerank call is unauthenticated, falls back to RRF for ever, CI green. (b) Narrow `except httpx.RequestError` (:73) to `TransportError`: a corrupt-gzip reply raises `DecodingError` out of `rerank_passages`. (c) `failure = str(exc)` (:74): transport error text goes into the `retrieval_degraded` log field `error`. | One new test (in `test_embed.py` or a new file; the ticket keeps `test_rerank.py` unchanged): handler records `authorization == "Bearer unit-voyage-key"`; a second handler returns bad gzip and a third raises `ConnectError(f"boom {KEY}")`, both expecting `RerankUnavailable` without `boom` or the key in its text. |
| note | E:276-281 | A 5xx whose body cannot be decoded is not retried (`DecodingError` breaks the loop). The old code retried it, and the ticket says retry 5xx. | Kong answers 503, `content-encoding: gzip`, corrupt body: 1 call instead of 3, then `EmbedUnavailable` (probe: calls=1). Degrades safely. Plan decision 5 covers only a broken 2xx. | Leave, or record the 5xx case in decision 5. |
| note | UT:223-245 | No test for a duplicate index or a missing `index` key; `set(indexes) == set(range(count))` passes all of `test_embed.py`. The code is correct today (probe). No direct outer-cancel test either (a swallowed cancel is caught indirectly by 3 tests). | A later loosening could accept `[0,0,1]` for two inputs. | Add `"dup-index"` to `FAILURES` with two inputs. |
| note | docs/spikes/S-V1.md:20, :99 | Still says to run `scripts/spikes/s_v1_voyage.py`, which this diff deletes. The ticket keeps the file. | Someone follows the doc and gets file not found. | One line: "script removed in E2-T8". |
| note | R:122-123 | `_ACTIVE_GEN` now reads `embedding_generations` outside the statement timeout, and the ACCESS SHARE lock lasts until the caller's transaction ends. | A `register` step (`lock_timeout` 2 s) can fail while a request transaction stays open; queries queue behind a waiting one. Documented at `generations.py:80-81`. | None now; E2-T11 should keep this transaction short. |
| note | R:146 | With OR words the full-text leg can exceed `RETRIEVAL_TIMEOUT_MS` on a large corpus, and that `DBAPIError` is not caught (FTS-only never caught it). | Embeddings down plus common words: retrieval raises. Marked `shortcut:` at R:54. | Revisit at E4 data size. |

## Acceptance criteria

| # | met | code | test |
|---|---|---|---|
| 1 body exactly model/input/dimensions; cassette in order, 0 live calls | met | E:262-266, E:288-305 | UT::test_request_body, ::test_replay (gzip: ::test_gzip_reply) |
| 2 document path cached by sha256/model/dim; query never cached | met | E:80-81, E:235-257, E:216-233 | UT::test_cache_key_and_hit, ::test_query_not_cached |
| 3 429x3, transport, bad body, timeout -> `EmbedUnavailable`; FTS with `degraded=True` | met | E:268-286, E:225-233; R:117-121, R:143-148 | UT::test_failures_are_unavailable (20 cases); IT/test_retrieval_sql.py::test_degrades_to_fts_only |
| 4 OR words only without a vector; `-custody "rule` raises nothing | met | R:51-58, R:89-97, R:145 | IT/test_retrieval_sql.py::test_or_words_without_vector |
| 5 generations rows, gen 2 index, new tenant on 2; up/down/up | met | backend/migrations/versions/0008_openai_embed_generation.py:23-53 | IT/test_v3_schema.py::test_keys_checks_and_defaults; IT/test_generations.py::test_downgrade_of_0005 |
| 6 second run 0 calls; corrupt object embedded again | met | E:235-257 | IT/test_embedding_cache_s3.py::test_second_run_zero_calls, ::test_corrupt_object_is_reembedded |
| 7 check_compose fails if api and kong differ | met | docker-compose.yml:151; tests/compose/check_compose.sh:94-102 | script passes; restoring the literal in a temp copy gave `api=probe-embed-model, kong=text-embedding-3-small`, which the check rejects |
| 8 suites, gate scripts, compose, grep | met | - | see Commands |
| D16 hardening | met | kong/entrypoint.sh:42, :50, :54-58 | tests/kong/test_render.py:154, :168; anchored regex in tests/ci/test_ci_workflow.py |
| Model guard (research Decision 1) | met | R:124-127 | IT/test_retrieval_sql.py::test_other_model_is_full_text_only |

## Commands (all through `worktree.py run E2-T8`)

- pytest on test_embed, test_rerank, test_generations_sql, test_settings, llm_gateway, helpers, test_service_gate, retrieval_static, import rules and boundary, no_hardcoded_models, spikes, test_migrations: `562 passed, 8 skipped in 22.90s`
- ruff check `All checks passed!`; format check `138 files already formatted`; mypy `Success: no issues found in 41 source files`
- `make test-unit`: `871 passed, 131 deselected`
- `make test-integration` (slot integration): `131 passed, 871 deselected`. Earlier runs showed errors (`database system is shutting down`, connection refused), which I read as another run sharing the compose project; the clean rerun passed. The five touched files alone: `72 passed`
- `check_compose.sh`: exit 0, including `ok: api and kong share EMBED_MODEL` and `ok: alembic 0008`
- `tests/kong` unittest `Ran 10 tests OK`; `check_kong.sh`: `ok: check_kong.sh all`; `tests/ci` `Ran 71 tests OK`
- model_lifecycle, `fit_gate.py --check`, `check_gate_committed.py`: exit 0; the removed-names grep prints nothing
- not run: `backend/tests/docker/check_image.sh` (known red on master, plan); `scripts/coverage_gate.sh origin/master`

Mutation copies were outside the worktree. One probe by mistake wrote into another temp copy in the shared scratchpad (`mut.1l3zd872`); I removed the two probe files and its `docker-compose.yml` again equals `f7d5395~3` exactly. The reviewed worktree was not changed.

## Deleted tests

`test_voyage_embed.py` (18 functions):

| old test | behaviour | code still exists | pinned now by |
|---|---|---|---|
| test_cache_hit_skips_call | only misses sent, order kept | yes, EmbedClient | UT::test_cache_hit_skips_call |
| test_dim_mismatch_raises | wrong length raises, not cached | yes | UT::test_dim_mismatch_raises |
| test_retry_then_unavailable | 429/5xx retried with jitter backoff | yes (embed); voyage is one try | UT::test_retries_then_succeeds, failures[429, 5xx]; rerank::test_http_errors_fall_back_no_retry |
| test_query_not_cached | query never cached | yes | UT::test_query_not_cached |
| test_request_shape_batches_and_spend | URL, Bearer header, body, batches, spend | yes: URL, header, spend for rerank | body/batches UT::test_request_body, ::test_batches_keep_input_order; URL rerank::test_top6_by_score; spend rerank::test_spend_callback_runs_before_validation; **Bearer header: GAP** |
| test_empty_input_makes_no_call | no call | yes | UT::test_empty_input_makes_no_call; rerank::test_empty_list_makes_no_call |
| test_other_status_not_retried | 400/401/302 once | yes | failures[400, 307], UT::test_key_not_leaked; rerank::test_other_status_falls_back |
| test_transport_error_retried_then_unavailable | retried; no key, no cause | yes | failures[connect, read-timeout] (embed); rerank::test_transport_error_falls_back_no_retry (**no-key-in-text for voyage_post: GAP**) |
| test_query_deadline_covers_the_whole_call | query and document limits are separate | yes | failures[hang], UT::test_document_batch_deadline; rerank::test_timeout_falls_back_to_rrf |
| test_query_deadline_spans_batches | one limit over batches | yes | UT::test_query_deadline_spans_batches |
| test_bad_response_is_unavailable | non-JSON, no data, wrong index | yes | failures[html, no-data, only-index-1]; rerank::test_invalid_reply_falls_back |
| test_corrupt_cache_entry_is_reembedded | bad entry re-embedded | yes | UT::test_corrupt_cache_entry_is_reembedded |
| test_undecodable_body_retried_then_unavailable | DecodingError handled | yes | failures[broken-gzip] (embed, no retry by design); **voyage_post: GAP** |
| test_spend_recorded_when_vectors_are_rejected | paid call recorded even if rejected | yes, now the transport | `post_json` records in `finally` before returning (transport.py); tests/llm_gateway/test_transport_ledger.py::test_stream_and_post_json_append |
| test_cached_per_batch | earlier batches kept | yes | UT::test_cached_per_batch |
| test_cache_failure_keeps_the_embedding | broken cache ignored | yes | UT::test_cache_failure_keeps_the_embedding |
| test_missing_key_is_unavailable_without_a_call | no key, no call | yes, voyage_post | rerank::test_no_key_falls_back_without_a_call |
| test_key_not_leaked | key absent from errors, repr, output | yes | UT::test_key_not_leaked; rerank::test_no_query_document_or_key_in_logs (429 only); tests/test_settings.py::test_voyage_key_loaded |

`test_s_v1_script.py` (4 functions):

| old test | behaviour | code still exists | pinned now by |
|---|---|---|---|
| test_s_v1_script_measures_all_items | spike measurements | no (script deleted) | none needed; doc pinned by test_spike_result_files.py::test_s_v1_has_numbers_and_verdict |
| test_s_v1_script_retries_rate_limit | spike retry | no | none needed |
| test_s_v1_script_exits_clearly_without_printing_the_key | spike key safety | no | none needed |
| test_s_v1_script_hides_the_key_on_transport_error | spike key safety | no | none needed |

## EmbedClient failure paths

| input | result | test (UT) or probe |
|---|---|---|
| 429 x3; 5xx x3 | EmbedUnavailable after 3 calls | failures[429, 5xx] |
| other 4xx, 3xx | EmbedUnavailable, 1 call | failures[400, 307] |
| local 413 (over 1 MiB) | EmbedUnavailable, 0 calls | failures[over-cap] |
| ConnectError, ReadTimeout | EmbedUnavailable after 3 | failures[connect, read-timeout] |
| broken gzip 200 | EmbedUnavailable, 1 call | failures[broken-gzip] |
| bad URL | EmbedUnavailable | failures[bad-url] |
| non-JSON, deep JSON, list, `{}` | EmbedUnavailable | failures[html, deep-json, list, no-data] |
| `data: null`, reply string or null, extra item | EmbedUnavailable | probe |
| bad or bool index | EmbedUnavailable | failures[only-index-1, bool-index] |
| missing or duplicate index | EmbedUnavailable | probe only (no test) |
| NaN, -inf, bools, base64 | EmbedUnavailable | failures[nan, bools, base64]; -inf probe |
| over 65504 | EmbedUnavailable (65504 accepted, probe) | failures[over-halfvec] |
| wrong length | **EmbedDimMismatch** (by design; the retriever does not catch it) | test_dim_mismatch_raises |
| deadline in a call / in back-off / across batches / document batch | EmbedUnavailable | failures[hang], test_deadline_covers_attempts_and_backoff, test_query_deadline_spans_batches, test_document_batch_deadline |
| outer cancel, both methods | CancelledError | probe |
| lone surrogate, query path | EmbedUnavailable | probe |
| lone surrogate, document path | **UnicodeEncodeError** from `cache_key` (no retriever caller; same before this diff) | probe |

On the query path the only other types that reach the retriever are `EmbedDimMismatch` and `CancelledError`. I found no provider failure that escapes as something else.

## Checked and fine

- Stale callers and pins: repo-wide `git grep` for cache_key, InputType, input_type, `.embed(`, embed_documents, statement(, voyage_post, VoyageClient, voyage_max/backoff, VOYAGE_(MAX|BACK), s_v1, test_voyage_embed, voyage-4, EMBED_MODEL, `voyage` in *.md, docs and .github. Only `retriever.py` calls `embed`; `VoyageClient` users call `rerank` only; `answer_cache.cache_key` is a different function; old names remain only in migration 0002, `docs/spikes/S-V1.md` and tests that assert the retired row.
- OR rewrite against real Postgres (pgvector 0.8.5-pg17): 120,000 random strings cast without error and keep the node count; hyphenated words use `&` in `plainto_tsquery`, so OR applies; 8192 one-letter words and 2730 `a-b-c` words cast.
- Grants: fa_app, fa_eval (0003) and fa_worker (0005) can read `embedding_generations`, so the join in `_ACTIVE_GEN` works for every querying role.
- Migration: FORCE RLS restored both ways (asserted); FK `chunks.embed_gen` makes the downgrade fail when gen 2 chunks exist (read, not run).
- Names and defaults match arch 12.10 and 12.2 stage 5.
- No new skip, noqa or lowered limit; the one `# type: ignore[arg-type]` is in unchanged `_finite`.

## Not checked

- A live OpenAI call through Kong: no key; UNVERIFIED until E9-T1.
- Whether a developer's local `.env` still has `EMBED_MODEL=voyage-4` (the PR text should say to update it; not seen).
