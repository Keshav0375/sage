PASS

# E2-T9 research check (attempt 2)

verdict: PASS

W = `context/.runtime/sde/worktrees/E2-T9`, not edited (`git status --short` empty). The missed caller of attempt 1 is fixed. research.md is complete enough to plan from.

## Checked in this attempt

| claim or check | result | evidence |
|---|---|---|
| `test_model_matches_route` in the break table and Files to change, edit works | OK | both rows present. `test_payload.py:134-138` read. On a scratch `git archive` copy with the edit: all 4 cases pass |
| The break list is complete and its edits work | OK | scratch copy with the boot check, new defaults, `.env.example`, compose pass-through, the gate set, refit, and every test edit research.md lists: `pytest -m "not integration" tests` gave 868 passed, 3 failed, all 3 in `tests/unit/test_rerank.py` (rewritten by the ticket). Old Voyage code was not deleted on the copy |
| One-key Settings elsewhere (built names, `model_copy`, env dicts, integration tests, shell, compose, CI) | OK, nothing missing | `git grep` for `_MODEL`, `.upper()`, `model_copy`, `Settings(`, `env_file`. Only built model key is `test_payload.py:137`. `model_copy` in `integration/conftest.py:92`, `test_answer_cache.py:187`, `test_llm_ledger.py:36`, `test_cognito_jwt.py:277`, `gate.py:62`, `rerank.py` sets no model key and does not re-validate. No model key in `.env.integration`, `tests/conftest.py`, `Makefile`. `test_settings.py:196-199` uses the default `gpt-6-luna`; `:383-397` boots from `.env.example` (changed in the same commit). `docker-compose.yml:23,28` pass-through, `:149` kong only. `tests/compose/check_compose.sh:95` sets `EMBED_MODEL` only |
| Removed symbols used elsewhere | OK | `git grep -w` for `PROVIDER SpendCallback RerankUnavailable VoyageError voyage_post VoyageClient`: no hit outside `embeddings.py`, `test_rerank.py`, `rerank.py` (listed) |
| "(run)" marks agree with attempt 1 | OK | threshold values, exception classes, 200,000 vs 5,000 nesting, surrogate, `InvalidURL`, 4 passed; refit re-run gave 0.68 and 0.37999999999999995 |
| Contradictions inside research.md, or with decision.md | none | D5 (one call), D11/D12 (body sends `model`, boot check is the guard), D15 (1000), E2-T3 (`KongPost`). `ensure_ascii=False` and the surrogate row agree |
| Notes of attempt 1 | fixed | handlers now cited in `test_embed.py:84-109`; `ensure_ascii=False` stated in Request body and Decision 4 |
| Code anchors the plan hangs on | OK | `rerank.py:25-41`, `transport.py:146-169,249-259`, `embeddings.py:274-283`, `.env.example:79-85,109-113`, `docker-compose.yml:28-35`, `README.md:91`, `test_service_gate.py:39-57`, `test_cassettes.py:82-84`, `test_fit_gate.py:197-199` |

## Criteria

| criterion | code facts | files | test |
|---|---|---|---|
| 1 first 15, one call | Code today `rerank.py`; Request body | `rerank.py`, `config.py` | `test_sends_first_15_once` |
| 2 cassette, exact body | Request body; Tests 2 | cassette, `test_cassettes.py`, `docs/testing.md` | `test_replay_keeps_top_6`, `test_request_body` |
| 3 id 99 | id/score table; Decision 6 | `rerank.py` | `test_unknown_id_ignored` |
| 4 bad replies, defaults | both failure tables; Decisions 2, 5, 7 | `rerank.py`, `config.py`, `.env.example` | `test_failures_keep_rrf_order`, `test_rerank_defaults` |
| 5 equal models | boot check break table | `config.py`, `test_settings.py` | `test_rerank_model_must_equal_aux_model` |
| 6 gate scripts | hit table; refit row | gate set, `gate_thresholds.json` | `test_committed_config_loads_and_is_labelled_demo` |
| 7 grep, unit suite | hit table | all rows | grep, `make test-unit` |
| 8 gate, lifecycle, probes | break table | three test files | named in the ticket; pass on the copy |
| 9 stub Kong | Tests 9; `KongPost` | new integration test, `test_service_gate.py` | `test_rerank_through_stub_kong` |

## First check evidence (attempt 1), with reuse marked

| claim or check | result | evidence |
|---|---|---|
| Places broken by the equal-model check | was WRONG, fixed (attempt 2) | `test_payload.py` row added; the literal-key rows match `git grep -nE 'RERANK_MODEL\|rerank_model\|AUX_MODEL\|aux_model'` |
| Files to change | was WRONG, fixed (attempt 2) | `tests/llm_gateway/test_payload.py:137` is now listed |
| 9 criteria have code facts, files, a test | OK | criteria table and Tests section; only criterion 7's `make test-unit` is affected by the finding |
| Hit table for `voyage\|rerank-3` | OK | `git grep -niE` in W: every file and line is in the table, actions match; no hit in `.github`, `CLAUDE.md`, `kong`, root `tests`, `scripts`, `.env.integration` |
| Non-UTF-8, deep nesting, 5000-digit int | OK | probe (Python 3.12.16, httpx 0.28.1, pydantic 2.13.4): `UnicodeDecodeError`, `RecursionError`, `ValueError`. 5000 nesting levels parse fine; 200,000 raise, so the test must be that deep |
| Lone surrogate | OK | `build_request` raises `UnicodeEncodeError` for a raw or `ensure_ascii=False` inner string; an ASCII-escaped inner string builds |
| `http://kong:abc/llm` | OK | `Settings` boots; `build_request` raises `httpx.InvalidURL`, a plain `Exception`. Also `:99999` boots and gives `ConnectError`, caught |
| Strict int: True, 1.0, "5", NaN, 10**400 | OK | all `ValidationError` except `10**400`, which strict accepts: the range check is required, as research says |
| Repeated JSON key | OK | `json.loads` and `model_validate_json` keep the last value; an `object_pairs_hook` raises `ValueError` |
| Catch list: bad reply cannot escape | OK | `transport.py:159-169,249-259` against the probe: `HTTPError`, `InvalidURL`, `ValueError`, `RecursionError`, `TimeoutError` cover what was raised |
| Refit keeps the threshold values | OK | `fit_gate.py --set/--thresholds` on copies, then `--check`: 0.68 and 0.37999999999999995, precision 1.0; only `rerank_model`, `fitted_on`, `date` differ. All set scores survive `round(s*100)/100` |
| Shared-file line numbers | OK | `config.py:135,137,139,163-166,255,263,272,325`; `.env.example:79-85,109-113,125-126`; `docker-compose.yml:30,34-35`; `test_settings.py:148-187,312-353`; `test_service_gate.py:56` |
| E2-T15 places | OK | `E2-T15/research/backend.md:113-137`: import `:10`, validator between `:277` and `:279`, `test_settings.py:123` and between `:134`/`:137`, `.env.example:131` |
| Arch quotes | OK | 12-ai-system.md 12.2, 12.4, 12.10, 12.11 read; text and rules as quoted |
| Decisions D5, D12, D15, E2-T3 entry | OK | decision.md; `KongPost` at `types.py:146`; `test_import_rules.py` bad case is `rerank.py` importing the transport |
| Cassette set guard, count pin | OK | `test_cassettes.py:82-84`; `test_service_gate.py:39-60` |

## Minor notes (not failing)

- The parts are older than research.md in two places: `design-and-body.md` ("For the plan") and `reply-failures.md:129` say the body has no `max_completion_tokens`. research.md Decision 3 (1000, D15) governs.
- Not checked: integration suite with the boot check (no integration test sets either key, by grep), `poetry check --lock`, live OpenAI. E2-T15 still has no `plan.md`, so its lines can move.

## Missing

Nothing.
