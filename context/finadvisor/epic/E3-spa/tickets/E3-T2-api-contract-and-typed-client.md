---
key: "E3-T2"
title: "API contract: OpenAPI and SSE schemas, typed client, breaking-change check, mock api"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T1", "E2-T11", "E2-T16", "E2-T17"]
arch_refs: ["deep-dive/17-frontend.md#174-api-contract", "deep-dive/17-frontend.md#1714-tests-and-coverage", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/11-tech-stack.md#111-runtime-and-application", "decision-logs.md#adr-078-frontend-and-backend-are-two-separate-systems"]
issue: {"repo":"Keshav0375/FinAdvisor","number":516,"id":7324010875,"node_id":"I_kwDOSfd6OM8AAAABtIuJew","url":"https://github.com/Keshav0375/FinAdvisor/issues/516"}
branch: null
pr: null
updated: "2026-12-27"
---

## Summary
The api commits its contract in `docs/contracts/`, CI fails on a breaking change or stale types, and the frontend gets generated types, a typed client and a mock api.

## Description
Paths are in the FinAdvisor repo. This implements arch 17.4: "They share no code. The one thing between them is the contract: files in `docs/contracts/`". The `/v1` routes come from E2-T11, E2-T16 and E2-T17.

**1. Contract files**

| File | Content |
|---|---|
| `docs/contracts/openapi.json` | all `/v1` routes, bodies, error body, bearer login |
| `docs/contracts/sse-events.json` | JSON Schema 2020-12 of the eight events of 6.2, from the models of `sse_schema.py` (E2-T11) |
| `docs/contracts/examples/` | hand-written example answers (`.json`) and recorded streams (`.sse`): cited answer, refusal, degraded, retrieval only, `error` retryable, resume, conversation list and messages, 401, 413, 429 |
| `docs/contracts/oasdiff-ignore.txt` | accepted breaking changes, each with a reason |

**2. Export: `backend/src/api/export_contract.py`** (`python -m src.api.export_contract`). Writes both files from `app.openapi()` with no server, no database and no secret. Sorted keys, so two runs give the same bytes. It works although `openapi_url` is off outside local use.
- Each `/v1` route gets a fixed `operation_id`, a response model (none for a 204 route), the error body `{"error": {"code", "message", "request_id", "retryable"}}` for its status codes, and the bearer scheme.
- It adds the component `ChatEventMap`: one optional property per event name, value = the payload. The 200 `text/event-stream` answer of `POST /v1/chat` and of `GET /v1/chat/{turn_id}/events` points to it.
- ASSUMPTION: `oasdiff` compares this media type. Prove it with the self test below. If it does not, the export writes a second small OpenAPI file for the check only.
- `meta` carries `message_id` (6.2, 17.6), from E2-T11.
- `GET /v1/me` (6.1) comes from E2-T17.

**3. CI job `backend-contract` in `ci-backend.yml`** (`backend-gate` needs it; `fetch-depth: 0`):
- export again and fail on `git diff --exit-code docs/contracts`;
- `scripts/check_contract.sh <base-file> <new-file>`: `oasdiff breaking --fail-on ERR` with `--err-ignore docs/contracts/oasdiff-ignore.txt` (oasdiff 1.46.0, pinned with a checksum). The base is the file on the target branch. If the target has no file yet, the job says so and passes.
- A change under `docs/contracts/` starts the jobs of both sides (`ci_gate.py changed`).

**4. Compatibility rules** (17.4, write them in `docs/contracts/README.md`): add first and remove later; a new request field is optional; the client ignores unknown fields and events and shows a general text for an unknown code.

**5. Frontend**
- `npm run types`: `openapi-typescript` 7.13.0 writes `frontend/src/shared/api/schema.d.ts` (committed). `npm run types:check` runs it with `--check`; `frontend-static` runs it.
- `frontend/src/shared/api/client.ts`: `openapi-fetch` 0.17.0 `createClient<paths>`, paths relative to the page origin. Token and the 401 rule are E3-T5; errors and retry are E3-T6.

**6. Mock api `frontend/mock-api/`** (plain Node, no package; MSW is not used). It serves vitest, Playwright and `npm run dev` (`DEV_PROXY_TARGET`).
- `/v1/*`: plays the files of `docs/contracts/examples/`. The question text picks delays, a dropped connection, an error or a refusal; every example stream has the `status` steps of E2-T11, with a slow one, a skipped one and a failed one; document the words in its README. Resume honors `Last-Event-ID`.
- Mock login: `/oauth2/authorize`, `/oauth2/token`, `/oauth2/revoke`, `/logout` and a JWKS. It signs ID tokens with a key made at start. It is for local use and CI only. `/oauth2/token` and `/oauth2/revoke` answer the CORS preflight and send `Access-Control-Allow-Origin` for localhost origins, because the app is on another origin.

Out of scope: `apiFetch` (E3-T5), SSE client (E3-T7), login in the app (E3-T5), compose service (E3-T12), `POST /v1/client-events` (E3-T11), the contract check before a deploy (17.4 rule 4, E7). Live run: E9-T1.

## Tests
- Unit: `backend/tests/unit/test_export_contract.py`, `backend/tests/unit/test_contract_examples.py`, `frontend/src/shared/api/client.test.ts`.
- Integration: `backend/tests/integration/test_contract.py` (Postgres, Valkey), `frontend/src/shared/api/mock-api.int.test.ts`.
- Plan / workflow: `tests/ci/test_contract_check.py`, `tests/ci/test_workflow_rules.py`.

## Acceptance criteria
- [ ] `test_export_contract.py::test_committed_files_match_export` passes and fails after a model field changes without a new export. `::test_every_v1_route_is_complete` fails for a `/v1` route with no `operation_id`, response model (not needed for 204), error body or bearer scheme. `::test_chat_event_map_has_eight_events` passes, and the export runs with no secret or database variable set.
- [ ] `test_contract_examples.py::test_examples_match_models` validates each file of `docs/contracts/examples/` and fails on an example with a missing required field.
- [ ] `test_contract.py::test_live_responses_match_openapi`: `GET /v1/me`, the conversation list, a chat stream and a 401 body from the real app match `openapi.json`.
- [ ] `tests/ci/test_contract_check.py::test_breaking_change_fails` (a removed field in a response, and in an SSE payload of `ChatEventMap`, make `check_contract.sh` exit non-zero) and `::test_additive_change_passes`, `::test_ignore_file_accepts` pass. The job `backend-contract` installs oasdiff and runs this file; a skip there is a failure.
- [ ] `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs` passes with `backend-contract` in `backend-gate`, and `::test_changed_paths` gives `run=true` for `docs/contracts/openapi.json` on the backend side (`::test_changed_paths_frontend` for the frontend side).
- [ ] `npm run types:check` exits 0, and exits non-zero after a change of `openapi.json` without `npm run types`. `client.test.ts::test_request_is_same_origin_and_typed` passes and `npm run typecheck` rejects an unknown path.
- [ ] `mock-api.int.test.ts::test_plays_cited_stream`, `::test_drop_then_resume_from_last_event_id`, `::test_mock_login_token_verifies_with_jwks` and `::test_token_and_revoke_answer_cors` pass against a started mock server.
