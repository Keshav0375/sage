---
key: "E5-T12"
title: "Add online sampling and judge scoring on messages"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E5-T9", "E4-T7", "E4-T9", "E2-T13", "E2-T17"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/13-evaluation-and-llmops.md#139-failure-modes", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness", "deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28"]
issue: {"repo":"Keshav0375/FinAdvisor","number":418,"id":7043496470,"node_id":"I_kwDOSfd6OM8AAAABo9M6Fg","url":"https://github.com/Keshav0375/FinAdvisor/issues/418"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Sample completed turns into the outbox as `eval.sample` rows and have the worker score them with the calibrated judge into `eval_scores` and Langfuse.

## Description
Implements the "Online sampling" row of 13.5. 
- At answer completion (status `complete`), with probability `EVAL_SAMPLE_RATE=0.05` (ASSUMPTION default) write an outbox row `eval.sample` carrying ids, hashes and flags only, no text. Sampling is skipped when the judge is not calibrated (`eval/judge-status.json` `judge_passed` false).
- The `worker` (role `fa_worker`: SELECT on `messages`, INSERT on `eval_scores`, 05 5.3) consumes the row through the outbox relay (E4-T7), reads the redacted turn under RLS, scores with `ONLINE_JUDGE_MODEL` (`gpt-6-luna` on `/llm/aux` if it cleared 0.8/0.8, else `gpt-6.1-terra` on `/llm/answer`; `llm_gateway` code through the Kong of its environment at `KONG_LLM_BASE_URL`; the worker has `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY`, never a provider key) and writes `eval_scores` (`message_id`, `judge_model`, `metric`, `score`, `created_at`) and Langfuse scores. `fa_app` has no grant on `eval_scores`. The feedback route of E2-T17 (`backend/src/api/conversations.py`) stores the thumbs value; this ticket makes it also send it to Langfuse as a score, best-effort.
- Budget: the sampler asks an injected `unit_budget_ok()` (default true; E8-T5 supplies the counter of 09.3) and drops online scoring first when it is false; reports still land in git/S3 (13.9). `llm_gateway` writes the judge spend to `llm_ledger` as `fa_worker`, using the `SELECT, INSERT` grant and policies that E2-T13's migration adds (0003 gives INSERT to `fa_app` only), as it adds the `fa_worker` budget grants; this ticket adds no migration.
- Reservation: no paid call without one. Arch 09 9.5: the sampled online judge makes its own reservation on the same tenant, with its own uuid as `turn_id`. Before the judge call the worker calls `reserve(tenant_id, turn_id, 0.015)` of `backend/src/llm_gateway/budget.py` (E2-T13) with the tenant of the sampled turn and a new uuid (the amount is an ASSUMPTION: the minimum `reserve` takes). None = refused: no judge call, no score. After the call it calls `settle(tenant_id, turn_id)`, also when the call raises.
- Files: new `schemas/events/eval.sample.v1.json` (ids, hashes and flags only; 05 5.6: one JSON Schema per event type); `backend/Dockerfile` and the image build. The api and the worker read `eval/judge-status.json` at run time, and `eval/` is outside `backend/`. E4-T9 makes the repository root the build context; add one `COPY` of `eval/judge-status.json` to the runtime stage. The worker also loads the judge prompt (`prompts/judge/<hash>.md`, E5-T6), so add `COPY prompts/` to the runtime stage too.
Out of scope: relay implementation (E4-T7), alarms (E8), UI thumbs control; live run: E9-T4 (judge scoring on the env).

## Tests
- Unit: `backend/tests/eval/test_online_sampling.py` (stub judge, stub Kong, stub budget), `backend/tests/test_event_schemas.py`.
- Integration: `backend/tests/integration/test_eval_scores_rls.py` (Postgres), `tests/compose/check_compose.sh`.

## Acceptance criteria
- [ ] Given `EVAL_SAMPLE_RATE=1.0` and a completed turn, when the turn finishes, then one `eval.sample` outbox row exists with no text field; given a `refused` or `failed` turn, then none (`backend/tests/eval/test_online_sampling.py::test_sample_row_content_free`).
- [ ] Given a seeded RNG and rate 0.05 over 2000 turns, when sampled, then the count is within 5% +/- 3 sigma of 100 (`test_online_sampling.py::test_sample_rate`).
- [ ] Given an `eval.sample` row and a stub judge, when the worker processes it as `fa_worker`, then an `eval_scores` row for the right tenant exists and `fa_app` cannot SELECT it (`backend/tests/integration/test_eval_scores_rls.py::test_worker_writes_app_cannot_read`).
- [ ] Given a stubbed `unit_budget_ok()` that returns false, when a sample is due, then no judge call or score write occurs and a drop counter increments (`test_online_sampling.py::test_budget_drop`).
- [ ] Given `judge_passed: false`, when a turn completes, then no sample row is written (`test_online_sampling.py::test_uncalibrated_judge_disables_sampling`).
- [ ] Given `ONLINE_JUDGE_MODEL` set to `gpt-6-luna` or `gpt-6.1-terra` and a stubbed Kong, when a sample is scored, then the call goes to `/llm/aux` or `/llm/answer` under `KONG_LLM_BASE_URL` respectively, one `llm_ledger` row is written, and no provider key is read (`test_online_sampling.py::test_judge_route_and_ledger`).
- [ ] Given a sample and a stub budget, then `reserve` gets the tenant of the turn and a new uuid as `turn_id` before the judge call, and `settle` with the same ids runs after it, also when the call raises; a refused reserve makes no call to Kong and writes no score (`test_online_sampling.py::test_judge_reservation`).
- [ ] Given a migrated DB and a stubbed Kong, when the worker scores a sample connected as `fa_worker`, then the `llm_ledger` insert succeeds (`backend/tests/integration/test_eval_scores_rls.py::test_worker_judge_spend_in_ledger`).
- [ ] Given a sampled turn, then the `eval.sample` payload validates against `schemas/events/eval.sample.v1.json`, and a payload with a text field fails (`backend/tests/test_event_schemas.py::test_eval_sample_schema`).
- [ ] Given the built `fa-api` image, then it holds `eval/judge-status.json` with the content in git, where the code reads it (`tests/compose/check_compose.sh`, judge-status step).
- [ ] Given the built `fa-api` image, then it holds the judge prompt that the worker loads, with the content in git (`tests/compose/check_compose.sh`, judge-prompt step).
- [ ] Given a stub Langfuse, when the worker scores a sample and a thumbs feedback is stored, then the judge score and the thumbs score are both sent to Langfuse; with a stub that raises, the feedback route still returns 204 (`backend/tests/eval/test_online_sampling.py::test_langfuse_scores`).
