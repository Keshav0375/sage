## Tests written

sha: 91a653d

Run: `tests/unit/test_rerank.py test_gate.py test_settings.py test_model_lifecycle.py test_probes.py test_service_gate.py tests/llm_gateway tests/integration/test_rerank_stub_kong.py` gave 78 failed, 354 passed. `ruff check .` and `ruff format --check .` are clean. Worktree clean.

### Fail now, and why

| Test (parameter ids) | Criterion | Failure seen |
|---|---|---|
| `unit/test_rerank.py::test_sends_first_15_once` | 1 | `AttributeError`: `src.retrieval.rerank` has no `LunaRerankClient` |
| `::test_replay_keeps_top_6`, `::test_request_body` | 2 | same |
| `::test_unknown_id_ignored` [`-1`, `15`, `99`, `huge`, `repeated-99-bad-score`] | 3 | same |
| `::test_failures_keep_rrf_order` reply table: [`500`, `429`, `401`, `307`, `over-cap`, `connect`, `read-error`, `read-timeout`, `broken-gzip`, `bad-url`, `surrogate`, `not-json`, `not-utf8`, `huge-int-body`, `deep-body`, `hang`, `top-list`, `top-string`, `top-number`, `top-null`, `no-choices`, `empty-choices`, `choices-not-list`, `message-null`, `content-null`, `content-not-str`, `refusal`, `finish-length`, `finish-content-filter`, `finish-null`, `content-not-json`, `content-deep`, `content-huge-int`, `content-list`, `content-extra-key`, `content-missing-key`, `scores-not-list`, `item-not-object`, `item-extra-key`, `item-no-score`, `repeated-key`, `oversized`] | 4 | same |
| `::test_failures_keep_rrf_order` id-or-score table: [`score-bool`, `score-float`, `score-str`, `score-null`, `score-nan`, `score-inf`, `score-negative`, `score-101`, `score-huge`, `id-bool`, `id-float`, `id-str`, `id-null`, `id-repeat`, `id-repeat-equal`, `missing-candidate`] | 4 | same |
| `::test_programming_error_and_cancel_are_not_caught` [`cancel`, `programming-error`] | 4 (reply row 10) | same |
| `::test_fewer_than_six`, `::test_empty_list_makes_no_call`, `::test_equal_scores_keep_rrf_order_and_top_n_knob`, `::test_degraded_input_stays_degraded`, `::test_no_query_document_or_key_in_logs`, `::test_gate_accepts_both_result_kinds` (ported) | 1-4 | same |
| `test_settings.py::test_rerank_defaults` | 4 | `AttributeError`: `Settings` has no `rerank_candidates` |
| `test_settings.py::test_rerank_model_must_equal_aux_model` | 5 | `DID NOT RAISE ValidationError` |
| `unit/test_gate.py::test_committed_config_loads_and_is_labelled_demo` | 6 | `'rerank-3-lite' == 'gpt-6-luna'` (needs the refit) |
| `integration/test_rerank_stub_kong.py::test_rerank_through_stub_kong` | 9 | `AttributeError`: no `LunaRerankClient` |

### Pass already (ported or adjusted for the boot check, not new behaviour)

`test_rerank.py::test_top_n_below_six_is_rejected`; `test_settings.py::test_env_example_keys_are_read` and `test_unfilled_optional_keys_read_as_unset`; `test_gate.py::test_stale_thresholds_detected`; `test_model_lifecycle.py`; `test_probes.py`; `tests/llm_gateway` (incl. `test_all_replay_offline` with the new `openai_rerank.json`, `test_model_matches_route`); `test_service_gate.py` count pin.

Criteria 7 and 8 have no new test: they are the grep, `make test-unit` and the three existing files.

### Notes for the editor

- `test_rerank.py` uses `rerank.LunaRerankClient`, `rerank.RerankUnavailable`, `rerank.RERANK_SYSTEM`, `rerank.log`.
- No new test has run green: there is no implementation yet, so a fixture mistake would only show after edits 2-8.
- `openai_rerank.json` is hand-made; live OpenAI behaviour is UNVERIFIED (E9-T1).
- Not run: `make test-unit`, `make test-integration`, mypy.

## Attempt 1

sha: 40e8ed3871afe44d064d46fe0c4ee21f36f37e2b

### Edits (plan 2 to 11)

- `backend/src/retrieval/rerank.py`: `RerankUnavailable`, `LunaRerankClient` (one `/llm/aux` call, strict reply check), `rerank_passages` sends the first `RERANK_CANDIDATES`.
- `backend/src/config.py`, `.env.example`, `docker-compose.yml`: `gpt-6-luna`, 1500, `RERANK_CANDIDATES=15`, boot check `RERANK_MODEL == AUX_MODEL`, old provider keys removed.
- `backend/src/retrieval/embeddings.py`: old provider code removed.
- `backend/scripts/gate_demo_set.json`; `gate_thresholds.json` rewritten by `scripts/fit_gate.py` (values unchanged 0.68 / 0.37999999999999995, `demo_set: true`).
- `backend/pyproject.toml` (comment only), `README.md`, `docs/testing.md`.

### Commands (through `worktree.py run E2-T9`)

| Plan # | Result |
|---|---|
| 1 | `poetry install --with dev`: no dependencies to update |
| 2 | 453 passed |
| 3 | `rerank.py` 87 statements, 0 missed, 100% |
| 4 | ruff and format clean; mypy: no issues in 41 files; `poetry check --lock` passed (deprecation warnings only) |
| 5 | exit 0; "thresholds match RERANK_MODEL=gpt-6-luna" |
| 6 | `make test-unit`: 894 passed, 132 deselected |
| 8 | 71 tests OK; `check_no_litellm.sh` exit 0 |
| 10 | prints nothing (exit 1) |
| 7, 9 | not run: integration and compose belong to the tester |

### Findings fixed

- `test_no_hard_coded_model_ids_outside_config` failed once: the new module docstring named a model id. Reworded; no test changed.

### Decisions

- Plan followed; no test changed, none contradicts the ticket.
- Owner note for a local `.env`: `follow-ups/E2-T9-local-env-rerank-model.md`.
- UNVERIFIED: live OpenAI through Kong (no key); stubs and a hand-made cassette only.
