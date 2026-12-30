# E2-T6 research check (attempt 1)

verdict: PASS

Worktree `context/.runtime/sde/worktrees/E2-T6` at 0ffb640 (read only, unchanged). No claim the plan depends on was
found false. Five non-blocking gaps are under "Missing", each with a proposed answer for the planner.

| claim or check | result | evidence |
|---|---|---|
| 14 criteria each have a named test and facts | ok | research.md:12-25 against the ticket's criteria; every test name matches. Criterion 3 gap for the three token counts: Missing 2 |
| Ticket `git grep` re-run | same as research.md:43-49 | config.py:37,41-46,101-106,201,236; pyproject.toml:15,83; backend/poetry.lock:48,50,55,56; poetry.lock:48,50,55,56,617; ci-backend.yml:37-38,96-97,197-198; .env.example:72-75; no hit in compose or .env.integration |
| Own grep: removed settings, env names | nothing left out | adds only `.env.example:76`, compose :19-20,26-28, model_lifecycle.py:24, docs/ci.md:119,138, tests/ci/test_ci_workflow.py:126, all listed |
| Own grep: `Settings(` builders | nothing left out | env.py:28, 0003_roles_rls.py:250, check_gate_committed.py:22, entrypoint.py:99, main.py:48, model_lifecycle.py:96, gate.py:67 (S section 3) |
| List of breaking tests (research: "no suite was run") | confirmed by running | scratch copy with config, lifecycle keys, TEST_ENV, .env.example and KONG_ONLY_KEYS changed: 41 failed, 627 passed; every failure is in S section 2; `mypy src/` clean; `tests/ci` 71 OK. Integration tests not run |
| config.py :16,:22,:100-107,:192,:199-207,:227,:236-255,:272-273 | ok | opened; each holds what is said |
| model_lifecycle.py:68-73 four `LLM_MODEL_*` pairs | ok | opened |
| `KONG_ONLY_KEYS` (test_settings.py:27-38) | ok | ten keys; five leave, five stay; guards at :268-276 and :342-350 |
| `ADDED_INTEGRATION` (test_service_gate.py:39-53), :403, marker rule | ok | opened |
| compose `x-backend-env` :19-20, :26-28; users `migrate` and `api`; `kong` :137-146 | ok | opened |
| check_compose.sh: env from .env.example, OpenAI key only in kong | ok | opened |
| test_render.py:216-237 does not read `x-backend-env` | ok | regex takes the `kong:` block only |
| ci-backend.yml three env blocks; ci-compose teardown has the key | ok | opened |
| check_image.sh:27,28,128 | ok | opened |
| conftest.py:28,55; test_entrypoint.py:84-99; test_no_hardcoded_models.py:8; test_import_rules.py:38-49,74 | ok | opened |
| No `gpt-` or `text-embedding-` id in backend/src | ok | git grep empty |
| README, CLAUDE.md:27,28, docs/ci.md:119, check_no_litellm.sh:3 | ok | opened |
| kong.yml.tmpl :12-44, :46-59, :13, :14, :16; Dockerfile:17; entrypoint.sh:71; http_cases.py:61-62,192-198 | ok | opened |
| Real Kong 3.9.5 over-cap gives a readable 413, 20 of 20 | ok | probe-kong-host.out (host and container) and probe-kong.out (container; its host run failed on a missing module) |
| Stub 413 rows (close/RST, left open, drain) | ok | probe-linux.out and probe-macos.out rows a, b, b2, c, d |
| httpcore swallows `WriteError` | ok | installed httpcore 1.0.9 `_async/http11.py` try/except WriteError |
| httpx `json=` compact, insertion order, `ensure_ascii=False`; retries 0; `trust_env` proxy leak; `aiter_lines` | ok | `_content.py:176-180`; probe facts block |
| Local `httpx.Response(413, request=...)` works: aread, aclose, raise_for_status | ok | run on httpx 0.28.1 |
| Retry table against the ticket | agrees | "real transport error before the first token retries once" kept; no-finish gives one call. Widening to any `RequestError`: Missing 5 |
| Parser: release only after a complete, strictly validated, order-checked object | holds | no prefix of objects with escapes, surrogate escapes, NaN, `}]` in strings decodes or raises anything but `JSONDecodeError` (re-probed). Parser itself not run as code |
| Event order | agrees | refusal only before any delta; usage once, before done or error; error last |
| URL rule and its 7 ticket hosts | ok | regex and `urlsplit` run |
| Arch quotes 12.1, 12.4, 06 6.6, 08 8.7, 17.2; D5, D11, E2-T3 Protocol | ok | opened; D11 supersession of 12.3 is right |
| Model check (Decision 1) against T9, T12, E5 | no conflict | T12 sends role degrade with DEGRADE_MODEL; E5 judge and golden-gen use each route's own model |
| T11 omits `turn_id` | ok | T11 ticket :26 |
| E2-T5 follow-up notes for T6 (early 413, CLAUDE.md rows) | covered | follow-ups/E2-T5-notes-for-later-tickets.md |

## Missing

1. Who applies `ANSWER_MAX_COMPLETION_TOKENS`? research.md adds the setting and names no reader. Proposed: the caller fills `request.max_completion_tokens`, as for `model`; T11 must be told (its ticket :26 builds the request without it, :51 reserves budget with it, so a changed value would not reach OpenAI).
2. Which `usage` keys feed `tokens_in`, `tokens_cached_in`, `tokens_out`? Not written in any part. Proposed (T7 ticket :38): `prompt_tokens`, `prompt_tokens_details.cached_tokens`, `completion_tokens`; missing = 0.
3. `backend/tests/llm_gateway/__init__.py` is not in "Files to change"; every other test package has one. Proposed: add it.
4. After `[DONE]`, part H says read to the end, part P says stop; research.md does not choose. Proposed: read to the end and ignore the lines, so the connection is reused.
5. Plan must keep these ASSUMPTION marks, which only the parts carry: `DecodingError` retried and 3xx not (H); wrong header starting with `{` plus `length` gives `done(length)` (P decision 5); `usage` is absent from the frozen event order when no usage chunk came (Decision 9).
