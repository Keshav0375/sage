# E2-T9 research: rerank by gpt-6-luna through Kong

W = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T9`. Paths without a prefix are relative to W. `src/` and `tests/` without `backend/` mean `backend/src/`, `backend/tests/`. Parts: `research/reply-failures.md`, `research/removal-and-config.md`, `research/design-and-body.md`. The parts only read code. Marked "(run)" are results the checker got on scratch copies (`research-check.md`).

## Criteria

| # | Criterion | Test |
|---|---|---|
| 1 | 30 passages: the first 15 in RRF order are sent, one call, also after a 500 | `tests/unit/test_rerank.py::test_sends_first_15_once` |
| 2 | Cassette: 6 passages by score, `rerank_score` = score / 100, 0 live calls; exact body | `::test_replay_keeps_top_6`, `::test_request_body` |
| 3 | Extra id 99 is ignored | `::test_unknown_id_ignored` |
| 4 | Every bad reply gives RRF order, `degraded=True`, no score; defaults 1500 and 15 | `::test_failures_keep_rrf_order`; `tests/test_settings.py::test_rerank_defaults` |
| 5 | `RERANK_MODEL` != `AUX_MODEL`: boot fails and names both keys | `tests/test_settings.py::test_rerank_model_must_equal_aux_model` |
| 6 | Gate scripts exit 0; thresholds say `gpt-6-luna`, `demo_set: true` | `tests/unit/test_gate.py::test_committed_config_loads_and_is_labelled_demo`, plus the two scripts |
| 7 | The grep for `voyage|rerank-3` prints nothing; `make test-unit` passes | the grep and the command |
| 8 | Gate, lifecycle and probe tests pass with the boot check | the three files named in the ticket |
| 9 | Client over a real `KongTransport` and a stub server; a slow stub raises `RerankUnavailable` | `tests/integration/test_rerank_stub_kong.py::test_rerank_through_stub_kong` and the count pin |

## Code today

- `src/retrieval/rerank.py:25-41` `rerank_passages`: sends every passage; the sort at `:39` runs over `range(len(passages))`, so with 30 passages and 15 scores it raises `KeyError`. The fallback (`:32-37`) already sets `rerank_score=None` and `retrieval_degraded=True` on `passages[:top_n]` and logs `str(exc)`.
- `src/retrieval/embeddings.py`: old code at `:27`, `:32-33`, `:42-77`, `:152-202`. `EmbedClient._request` (`:260-286`) is the merged pattern for a safe `post_json` call: it catches `HTTPStatusError`, then `(httpx.HTTPError, httpx.InvalidURL, ValueError, RecursionError)`.
- `src/llm_gateway/transport.py:146-169` `post_json`: one call, no retry; `raise_for_status` at `:160`, `response.json()` at `:163`, then up to 0.1 s wait for the ledger write (`:167-169`). It returns lists and strings unchecked.
- `src/llm_gateway/types.py:146-151` `KongPost`: the Protocol to use. No helper for a non-streamed chat body exists (`openai_adapter.py:74-100` reads stream deltas; `parser.py:75-82` `_unique_keys` is private and off limits for `retrieval`).
- Nothing in `src/` calls `rerank_passages` or builds the client. E2-T11 wires it, so `main.py` does not change.
- Nothing after the client checks a score: `Passage.rerank_score` has no range (`src/retrieval/interfaces.py:27`). The client is the only guard.
- `src/config.py:135,137,139`: `rerank-3-lite`, 700, top 6. No `RERANK_CANDIDATES`.

### Every hit of `voyage|rerank-3` (case-insensitive, hidden files included)

| File:lines | Action | What breaks or pins it |
|---|---|---|
| `.env.example:81` | change to `gpt-6-luna` | boot check; `test_settings.py:386-398` and `tests/compose/check_compose.sh:47` boot from this file, so it goes in the same commit as `config.py` |
| `.env.example:109,111,112` (and `110`) | delete; move the "PERSIST_BUCKET is optional" sentence to `:125-126` | `test_settings.py:319-322,393` |
| `docker-compose.yml:34,35` | delete | no pin |
| `backend/pyproject.toml:23` | delete the comment line | `poetry check --lock` should stay green (comment only; UNVERIFIED) |
| `src/config.py:135` | change default | `test_gate.py:103` |
| `src/config.py:163,165,166` (and `164`) | delete | tests below |
| `src/config.py:255,263,272` | drop the Voyage name from each decorator | tests below |
| `src/retrieval/embeddings.py:1` | reword docstring | - |
| `src/retrieval/embeddings.py:27,46,47,50,57,59,61-64,77,152,153,176,183,185` | delete with their blocks | `rerank.py:12,26`, `test_rerank.py:19,80-82,151` |
| `src/retrieval/rerank.py:12,26` | change | - |
| `src/retrieval/gate_thresholds.json:4` | change, by the refit only | `test_gate.py:103`, `test_fit_gate.py:197-199` |
| `backend/scripts/gate_demo_set.json:4` | change | hash changes, so refit in the same commit |
| `tests/fixtures/cassettes/voyage_rerank.json:2,6,10` | delete the file | only `test_rerank.py:148,154` uses it |
| `tests/unit/test_rerank.py:1,19,25,29-31,62,80,82,106,110,148,151,152,154,235,279,282,284,295` | rewrite the file | - |
| `tests/unit/test_gate.py:22,103` | change to `gpt-6-luna` | - |
| `tests/test_settings.py:148-187,312-353` | delete or rewrite, see Same-file risk | - |
| `README.md:91` | delete the bullet | no pin |
| `backend/migrations/versions/0002_v3_schema.py:39`, `0008_openai_embed_generation.py:3,5,39` | keep: history | not in criterion 7's paths |
| `tests/integration/test_generations.py:448,459`, `test_v3_schema.py:615` | keep: they assert those rows | not in the paths |
| `docs/spikes/S-V1.md` (all hits) | keep: ticket excludes `docs/spikes/` | not in the paths |

No hit in `.github/`, `CLAUDE.md`, `kong/`, `scripts/`, root `tests/`, `.env.integration`.

Names without those words: delete `PROVIDER`, `SpendCallback` and the import `Callable` (`embeddings.py:15`). Keep `_header_safe` (the Kong key uses it), `_unfilled_is_unset` (`persist_bucket`), `_url_safe` and `LOCAL_HTTP_HOSTS` (JWKS URL; E2-T15 uses the constant), `_finite`, `InMemoryEmbeddingCache`.

### What the check `RERANK_MODEL == AUX_MODEL` breaks

`src/model_lifecycle.py:68-73` does not check `rerank_model`, so no expected problem list changes. The error text must hold both key names in upper case (`model_lifecycle.py:25,86-89`).

| Place | Breaks | Edit |
|---|---|---|
| `tests/test_model_lifecycle.py:64,69,78,83,85,90,99,107` (via `_settings`) | yes (run) | set `RERANK_MODEL` to the same id |
| `tests/test_model_lifecycle.py:137,144,151` (CLI) | yes (run) | `monkeypatch.setenv("RERANK_MODEL", ...)` same id |
| `tests/test_probes.py:136` (the only AUX case there) | yes (run) | same |
| **`tests/llm_gateway/test_payload.py:134-138` `test_model_matches_route`, 4 cases** | yes (run): it sets `AUX_MODEL` as `f"{name.upper()}_MODEL"` to `m-aux`. **Not in the ticket** | after the loop (`:137`) add `monkeypatch.setenv("RERANK_MODEL", ROLE_MODELS["aux"])`; 4 passed (run) |
| `tests/unit/test_gate.py:169` (stale value) | yes (run): stderr would not name the model | also set `AUX_MODEL` |
| `tests/unit/test_gate.py:166` (fresh value) | no, equal to the default after the refit | set `AUX_MODEL` too, as the ticket asks |
| `tests/unit/test_gate.py:134` (`RERANK_MODEL=" "`) | no: the field validator fails first | none |
| `.env.example:70,81` | yes, until `:81` changes | above |
| `docker-compose.yml:23,28` (pass-through), `:149` (kong) | no by default; setting only one of the two now fails boot, as intended | none |
| `.github/workflows/ci-backend.yml:29-37`, `.env.integration`, `tests/conftest.py` `TEST_ENV` | set neither | none |
| `tests/kong/check_kong.sh:23`, `tests/kong/test_render.py:252` | Kong only, no `Settings` | none |
| `backend/scripts/check_gate_committed.py:22` | reads `Settings()`; a mismatch prints "config invalid" and exits 1 | none |
| a developer's `.env` with `RERANK_MODEL=rerank-3-lite` | boot fails | owner note in the follow-ups |

The list is complete for unit tests: the checker ran the whole unit suite with the check added, and no other test failed because of it. For built key names, a grep of `backend/**/*.py` for `.upper()` finds only `test_payload.py:137` for models; the other hits are `_PASSWORD` keys (`test_generations.py:429`, `test_llm_ledger.py:103`, `test_rls_roles.py:246`, `test_rls.py:53`).

### Every way a reply can be bad

Exception bases: `HTTPStatusError`, `DecodingError`, `ReadError` and `ConnectError` are all `httpx.HTTPError`; `httpx.InvalidURL` is a plain `Exception`; httpx timeouts are not the builtin `TimeoutError` (httpx 0.28.1 `_exceptions.py:74-271`).

| Input | Raised where, class | Ledger row |
|---|---|---|
| 500, 429, 401, 3xx | `post_json:160`, `HTTPStatusError` | no |
| request over 1 MiB | local 413 (`transport.py:257-258`), `HTTPStatusError` | no |
| connect or read error, httpx timeout | `send`, `httpx.TransportError` | no |
| bad gzip | `send`, `httpx.DecodingError` | no, though a 2xx is paid (E2-T7 limit) |
| bad base URL (`http://kong:abc/llm` boots) | `build_request`, `httpx.InvalidURL` (run) | no |
| lone surrogate in the question or a passage | `build_request` (httpx `_content.py:177-179` encodes utf-8), `UnicodeEncodeError`, a `ValueError` (run); reachable because the inner JSON is not ASCII-escaped (Decision 4) | no |
| body not JSON, not UTF-8, or an int literal over Python's digit limit | `post_json:163`, `ValueError` family (run) | yes, estimated |
| body nested too deep | `post_json:163`, `RecursionError` (run: 200,000 levels raise, 5,000 do not) | yes, estimated |
| slower than `RERANK_TIMEOUT_MS` | our `asyncio.timeout`, builtin `TimeoutError` | no (E2-T13 adds it) |
| caller cancel | `CancelledError`: must propagate | no before the reply |
| list, string, number or null at top level | nothing raises; our check | yes, estimated |
| `choices` missing, empty, not a list; `message` or `content` null or wrong type | nothing raises; our check | yes |
| `refusal` set; `finish_reason` other than `stop` (`length`, `content_filter`, null) | our check | yes |
| content not JSON, nested too deep, or a huge int literal | our `json.loads(content)`: `ValueError` or `RecursionError` | yes |
| content a list, extra or missing keys, `scores` not a list, item not an object, repeated JSON key | our check | yes |
| oversized reply | nothing limits it, see Decisions 8 | yes |

| Id or score | Result |
|---|---|
| score `true`, `1.0`, `"5"`, null, NaN, Infinity | unavailable (a strict int refuses them; run) |
| score -1, 101, `10**400` | unavailable (range; a strict int accepts `10**400`, so the range check is needed; compare as int before dividing) |
| id `true`, `1.0`, `"5"`, null | unavailable; check the type before any set or dict use, because `True == 1 == 1.0` |
| id -1, 15, 99, `10**400` with an int score | ignored; never index a list with it (-1 would hit the last passage) |
| repeated id inside the set, also with equal scores | unavailable |
| a candidate without a score | unavailable |

## Arch rules

- One call scores 15 candidates, `{id, score 0-100}`, effort `none`, keep 6; "Ids not in the candidate set are ignored; missing or malformed scores count as a rerank failure" (12-ai-system.md 12.2, `:56`). "Hard timeout 1,500 ms (`RERANK_TIMEOUT_MS`). One call, no retry" (`:58`); no second call (D5).
- Explicit prompt cache mode with no breakpoint (12.4, `:118`).
- `RERANK_MODEL` "must equal `AUX_MODEL`, boot check" (12.10, `:174`). Kong no longer refuses a different model (D12), so this check is the only guard.
- No rerank score means passages only (12.11 `:193-199`, ADR-061). Merged `gate.py:74-80` still answers with `DEGRADED`; E2-T11 changes that. Do not edit `gate.py`.
- `check_gate_committed.py` compares the fitted model with `RERANK_MODEL` (12.11 `:191`). The golden-set fit is E5-T10 (13.12).
- `retrieval` may import only `src.llm_gateway.types` or `.interfaces` (`tests/unit/test_import_rules.py:38-49`; `:74` uses `rerank.py` importing `KongTransport` as its bad case). The string `kong_llm_base_url` may not appear in `rerank.py` (`tests/test_import_boundary.py:10-17`).

## Library facts

- httpx 0.28.1 (`backend/poetry.lock:1263`): redirects are not followed; `json=` refuses NaN, so tests that send NaN build the body with `json.dumps`.
- pydantic 2.13.4 (`poetry.lock:2157`): `strict=True, extra="forbid"` is the house pattern for model output (`parser.py:61-72`).
- `json.loads` and pydantic's JSON mode both keep the last of two equal keys; only an `object_pairs_hook` refuses them (run).
- `post_json`'s timeout is per socket operation, so `asyncio.timeout` goes around it (E2-T6 follow-up).
- OpenAI docs, read 2026-12-30 (URLs in `research/design-and-body.md`): strict schemas need every field in `required` and `additionalProperties: false`; `refusal` is a string or null; `finish_reason` can be `length` or `content_filter`; `gpt-6-luna` supports structured outputs and effort `none`; explicit cache mode without a breakpoint writes no cache.

### Request body

`model` = `rerank_model`; `reasoning_effort` = `llm_reasoning_effort`; `max_completion_tokens` 1000 (D15, ASSUMPTION); `store: false`; `prompt_cache_options: {"mode": "explicit"}`; no `stream` key; `messages` = system constant, then a user message holding one JSON string `{"question": ..., "candidates": [{"id": i, "text": ...}]}`, dumped with `ensure_ascii=False`; `response_format` = strict `json_schema` `rerank_scores` with `{"scores": [{"id": integer, "score": integer}]}`. `scripts/spikes/s_e1.py:29-45,61-80` has the same body (it leaves `ensure_ascii` at its default) and a usable system text. Copy it; `src` must not import from `scripts`.

15 passages need no cutting: chunks are designed as at most 512 tokens (05-data-model-and-storage.md `:36`; not enforced in the database) against a 1 MiB cap. A larger body becomes the local 413 and so the RRF order.

## Files to change

| File | Change |
|---|---|
| `src/retrieval/rerank.py` | `RerankUnavailable`, `LunaRerankClient(transport: KongPost, settings)`, system text, schema, reply check; `rerank_passages` sends `passages[:rerank_candidates]` and sorts over those only |
| `src/retrieval/embeddings.py` | delete the old code, `Callable`, reword line 1 |
| `src/config.py`, `.env.example`, `docker-compose.yml` | Same-file risk below |
| `backend/scripts/gate_demo_set.json`, then `src/retrieval/gate_thresholds.json` | set the model, run `python scripts/fit_gate.py`. Set scores are already whole hundredths. The threshold values stay 0.68 and 0.37999999999999995 (run); only `rerank_model`, `fitted_on` and `date` change. `fit_gate.py` needs no env; `check_gate_committed.py` needs the required DB and Kong keys, as in `ci-backend.yml:29-37` |
| `backend/pyproject.toml:23`, `README.md:91` | delete the line |
| `docs/testing.md:59-60` | add `openai_rerank` (URL `/llm/aux`, hand-made, replayed by `test_rerank.py`) |
| `tests/fixtures/cassettes/` | delete `voyage_rerank.json`; add `openai_rerank.json` |
| `tests/llm_gateway/test_cassettes.py:82-84` | add `"openai_rerank"` to the expected set, else `test_all_replay_offline` fails. **Not in the ticket** |
| `tests/llm_gateway/test_payload.py:137` | set `RERANK_MODEL` as above. **Not in the ticket** |
| `tests/unit/test_rerank.py` | rewrite |
| `tests/unit/test_gate.py`, `tests/test_model_lifecycle.py`, `tests/test_probes.py`, `tests/test_settings.py` | tables above |
| `tests/integration/test_rerank_stub_kong.py` | new, one test |
| `tests/test_service_gate.py`, after `:56` | `"integration/test_rerank_stub_kong.py": 1,` with a comment naming E2-T9; the total is computed (`:60`) |

No change: `gate.py`, `main.py`, `kong/`, `.github/`, `tests/ci`, `check_compose.sh`, `docs/ci.md`, `docs/repo-layout.md`.

## Tests

- Build the client as `tests/unit/test_embed.py:77-81` does: a real `KongTransport` on `httpx.MockTransport`, with `FakeLedger` and `build_settings` from `tests/llm_gateway/support.py`. Follow the handlers `hang`, `body_reply`, `raising`, `broken_gzip` of `test_embed.py:84-109` and its failure table (`:195-243`), including "key not in the error text" and "no `__cause__`".
- 1: capture requests for a good reply and for a 500; the ids are 0..14, the texts are the first 15, one request each.
- 2: the cassette must hold a score for each id 0..14 (30 passages give 15 candidates), `finish_reason: stop`, a `usage` block, URL `http://localhost:8000/llm/aux`, and no word `authorization` or `api-key` (`tests/helpers/http_replay.py:41,172`). Replay as `test_embed.py:128-139`; assert `len(handle.served) == 1` and one ledger row with `estimated` false. `test_request_body` compares the whole body.
- 3: ids 0..14 plus 99, and also -1.
- 4: one parameter per row of the two failure tables. Each case asserts `RerankUnavailable` from the client, then RRF order, `degraded=True`, every score None. For the deadline use `hang` with `RERANK_TIMEOUT_MS=20`; for deep nesting use at least 100,000 levels, as `test_embed.py:213`. `test_rerank_defaults` pins 1500 and 15 in `Settings` and in `.env.example`, and that `RERANK_CANDIDATES=0` fails.
- Keep these behaviours of the old file: fewer than six passages, empty list makes no call, ties keep RRF order, top-n knob, degraded input stays degraded, cancel and programming errors are not caught, no query, passage or key in logs, `test_gate_accepts_both_result_kinds` (`:165-309`).
- 5: message names `RERANK_MODEL` and `AUX_MODEL`.
- 9: `stub_server` and `read_head` (`support.py:267-290`), as `tests/integration/test_llm_gateway_stub_kong.py:26-46`. Write a plain JSON reply with `Content-Length`; `send_stream` is SSE only. The base URL must be `localhost`: `127.0.0.1` is refused (`src/config.py:20,279-286`). One collected test holds both cases; the slow handler needs a short, bounded sleep so the server can close.

## Same-file risk

E2-T15 runs at the same time. Its places are from its own research (`E2-T15/research/backend.md:113-137`); it has no plan yet. No edit below is within 3 lines of one of its edits.

| File | Our edits (current lines) | E2-T15 |
|---|---|---|
| `src/config.py` | `:135` default `gpt-6-luna`; `:137` default 1500; after `:139` `rerank_candidates: int = _env("RERANK_CANDIDATES", default=15, gt=0)`; comment `:133-134` (also equals `AUX_MODEL`); delete `:163-166`; `:255` only `"persist_bucket"`; `:263` only `"kong_llm_api_key"`; `:272` only `"cognito_jwks_url"`; before `return self` (`:325`) the equal-model check | import on `:10`; a new validator between `:277` and `:279`. Nearest is our `:272`, 5 lines away: do not touch `:273-279` |
| `.env.example` | `:79-85` (model, 1500, `RERANK_CANDIDATES=15`, comments); delete `:109-113`; `:125-126` comment | maybe the comment on `:131` |
| `docker-compose.yml` | add `RERANK_CANDIDATES:` after `:30`; delete `:34-35` | `kong` env, `:140-151` |
| `tests/test_settings.py` | delete `:148-187`; `:312-329` becomes `test_env_example_keys_are_read` (keep `:313-321`, key set without the old key, no monkeypatch); `:332-337` keeps `PERSIST_BUCKET` only; delete `:340-353` and put the two new tests there | `:123`; a new test between `:134` and `:137` |

`_header_safe` and `_secret_not_blank` keep their `None` handling as it is; the smallest edit is the decorator only. E2-T15 adds optional keywords to `post_json`; our positional call stays valid.

## Decisions

1. **Type the transport as `KongPost`**, not `KongTransport` as the ticket says: the import test and the E2-T3 decision win.
2. **Catch more than the ticket lists.** `httpx.HTTPError` and `TimeoutError` miss `InvalidURL`, `ValueError` and `RecursionError`, so a non-JSON body would escape `rerank_passages`. Use the clauses of `embeddings.py:274-283` plus `TimeoutError`. Do not catch `Exception`. Wrap only the call in the `try`; check the reply after it.
3. **Send `max_completion_tokens` 1000** (D15). `research/reply-failures.md:129` says the body has none; that is the ticket text, and D15 is newer. The estimated ledger row then uses 1000 (`transport.py:206`).
4. **JSON user message, `ensure_ascii=False`.** The merged answer prompt has no closing mark (`openai_adapter.py:27-29`), so a passage could forge a header. In a JSON string it cannot close its field. Unescaped text keeps French passages short in tokens; the cost is that a lone surrogate fails the call, which ends as RRF order. A passage can still argue for a high score; the schema and checks do not stop that.
5. **Reply check:** strict pydantic models with `extra="forbid"`, after `json.loads` with a hook that refuses repeated keys (pattern `parser.py:61-82`, copied small because `retrieval` may not import it). Only `finish_reason == "stop"` with no refusal passes. ASSUMPTION: the ticket is silent on repeated keys and on other finish reasons; failing closed cannot give a wrong score.
6. ASSUMPTION: an id outside the set takes no part in the range or repeat check, but its item must still match the schema.
7. Error text is `HTTP <status>` or a class name, raised with no cause: a pydantic or httpx error text holds the reply or the URL.
8. **No size cap on the reply.** The output is capped at 1000 tokens, and `post_json` has parsed the body before the client sees it. A cap would belong in the transport, outside this ticket. A wrong shape is still refused.
9. A good reply can be lost when it lands in the last 0.1 s, during the ledger wait. Accept it with the same `shortcut:` comment as `embeddings.py:223-224`; the result is RRF order, not a wrong score.
10. No cross-check of `RERANK_CANDIDATES` against `RERANK_TOP_N`: the ticket asks only for > 0. With fewer candidates than top-n, a good reply returns only the candidates.
11. Deleting `TestVoyageBaseUrl` loses the only direct accept cases of `_url_safe`. `_http_url` stays covered by `test_kong_url_http_hosts` (`test_settings.py:213-237`) and `test_cognito_jwt.py:368-369`. No replacement, as the ticket says delete.

## Unverified

- Live OpenAI behaviour through Kong (reply shape, latency against 1,500 ms, score stability): stub only, live run E9-T1. Demo values used: the hand-made cassette, the stub server, key `unit-kong-llm-key`, the synthetic gate set.
- The integration suite was not run with the boot check; by grep no integration test sets either model key.
- E2-T15's final lines: it has research but no plan.
- `poetry check --lock` after the comment is deleted.
