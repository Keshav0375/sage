# E2-T9 Where do the Voyage removal, the RERANK_* settings and the RERANK_MODEL == AUX_MODEL boot check reach?

W = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T9`. Paths below are relative to W. Code was read only; nothing was run.

## Answer

Five things break or surprise beyond the ticket text:

1. `backend/tests/unit/test_import_rules.py:47,74,91`: `retrieval` may import only `llm_gateway.types` / `interfaces`. `rerank.py` importing `src.llm_gateway.transport` fails the test (that exact line is its "bad" sample). Type the client's transport as `KongPost` (`backend/src/llm_gateway/types.py:146-151`, docstring already says "embeddings, rerank").
2. `backend/tests/llm_gateway/test_cassettes.py:83-84` asserts `{openai_*.json} == set(CASES) | {"openai_embeddings"}`. The new `openai_rerank.json` breaks `test_all_replay_offline` unless it is added there (file not in the ticket's test list).
3. `KongTransport.post_json` raises `ValueError` on a non-JSON body (`transport.py:163`), not only `httpx.HTTPError` / `TimeoutError` as the ticket says. `embeddings.py:281` catches `(httpx.HTTPError, httpx.InvalidURL, ValueError, RecursionError)`; do the same.
4. `.env.example` must change in the same commit: `test_settings.py:386-398` and `check_compose.sh:47` boot from it, so `RERANK_MODEL=rerank-3-lite` would fail boot. Any developer `.env` with that line also stops booting (W has no `.env`).
5. `.env.example:109-110` is also the only comment that says `PERSIST_BUCKET` is optional; move that sentence to lines 125-126.

## Table 1: every hit of `voyage|rerank-3` (-i, hidden files included)

"C7" is criterion 7's pathspec: `backend/src backend/scripts .env.example docker-compose.yml .github backend/pyproject.toml`. `.github`, `CLAUDE.md`, `.env.integration`, `tests/`, `scripts/`, `kong/` have no hit.

| File | Lines | Action | Reason; what breaks | C7 sees it? |
|---|---|---|---|---|
| `.env.example` | 81 | change to `gpt-6-luna` | boot check; `test_settings.py::test_cognito_keys_loaded` | yes |
| `.env.example` | 109, 111, 112 (with 110) | delete | keys gone; `test_voyage_key_loaded` (`test_settings.py:312-329`) and the unread-key asserts (:319-321, :393) | yes |
| `docker-compose.yml` | 34, 35 | delete | no test pins them | yes |
| `backend/pyproject.toml` | 23 | delete comment line only | `httpx = "0.28.1"` stays | yes |
| `backend/src/config.py` | 135 | change default | `test_gate.py:103` literal, `check_gate_committed` | yes |
| `backend/src/config.py` | 163, 165, 166, 255, 263, 272 (and 164) | delete / narrow | Voyage tests in `test_settings.py`, `test_rerank.py` | yes |
| `backend/src/retrieval/embeddings.py` | 1, 27, 46, 47, 50, 57, 59, 61-64, 77, 152, 153, 176, 183, 185 | delete (line 1: reword the docstring) | `test_rerank.py:19,80-82,151`; `rerank.py:12,26` | yes |
| `backend/src/retrieval/rerank.py` | 12, 26 (`VoyageClient`) | change | new client, no import of `embeddings` | yes |
| `backend/src/retrieval/gate_thresholds.json` | 4 | change by refit | `test_gate.py:103` | yes |
| `backend/scripts/gate_demo_set.json` | 4 | change to `gpt-6-luna` | hash changes: `test_fit_gate.py:199` (`--check`) fails until refit | yes |
| `backend/tests/fixtures/cassettes/voyage_rerank.json` | 2, 6, 10 | delete the file | only user `test_rerank.py:148,154` | no (tests) |
| `backend/tests/unit/test_rerank.py` | 1, 19, 25, 29-31, 62, 80, 82, 106, 110, 148, 151, 152, 154, 235, 279, 282, 284, 295 | rewrite file | imports deleted names | no |
| `backend/tests/unit/test_gate.py` | 22, 103 | change to `gpt-6-luna` | 103 fails after refit | no |
| `backend/tests/test_settings.py` | 148, 152, 161, 162, 168, 171, 173, 174, 181, 184, 312, 322, 324-329, 334, 337, 341, 342, 345, 349, 350, 353 | delete / rewrite (below) | fields gone | no |
| `README.md` | 91 | delete the bullet (92-94 stay) | no test | no |
| `backend/migrations/versions/0002_v3_schema.py` | 39 | keep | generation 1 seed (`voyage-4`), history; ticket line 60 | no (`backend/migrations`) |
| `backend/migrations/versions/0008_openai_embed_generation.py` | 3, 5, 39 | keep | history | no |
| `backend/tests/integration/test_generations.py` | 448, 459 | keep | asserts the migration rows | no |
| `backend/tests/integration/test_v3_schema.py` | 615 | keep | same | no |
| `docs/spikes/S-V1.md` | 1, 9, 12, 16, 19, 20, 27, 34, 43, 45, 52, 60, 61, 63, 76, 77, 80, 84, 86, 88, 98, 99 | keep | spike record; ticket excludes `docs/spikes/` | no (`docs`) |

### Names without those words

| Name | Where | Verdict |
|---|---|---|
| `PROVIDER` | `embeddings.py:27`, used :192 | delete; no other user |
| `SpendCallback` | `embeddings.py:32-33`, :160 | delete; no other user |
| `RerankUnavailable` | `embeddings.py:42-43`; users `rerank.py:12,32`, `test_rerank.py:19,229,281` | move into `rerank.py` |
| `_header_safe` | `config.py:263-270` | keep, decorator becomes `("kong_llm_api_key", mode="after")`; covered by `test_bad_kong_key_rejected` (`test_settings.py:240-246`) |
| `_unfilled_is_unset` | `config.py:255-261` | keep for `persist_bucket` |
| `_url_safe` | `config.py:272-277` | keep for `cognito_jwks_url` (rejects covered in `test_cognito_jwt.py:368-369`). The localhost / userinfo cases now in `TestVoyageBaseUrl` lose their direct test (none found for the JWKS URL) |
| `LOCAL_HTTP_HOSTS` | `config.py:18`, :277 | keep (also the likely tool of E2-T15) |
| `rerank_model` in `_not_blank` | `config.py:220` | keep |

Imports in `embeddings.py` after the delete: only `Callable` (line 15) becomes unused. Still used: `asyncio`, `hashlib`, `json`, `random`, `sys` (`_finite`, used by `_halfvec` :91), `Any` (:288), `Protocol`, `boto3`, `httpx` (:274-281), `structlog`, `Config`, `Settings`, `KongPost`, `EmbedUnavailable`. `InMemoryEmbeddingCache`, `EmbedClient`, `cache_key` stay (`test_embed.py:16-21`).

`rerank_passages` has no caller outside `test_rerank.py`. `Role` "aux" already maps to `aux_model` (`llm_gateway/gateway.py:34`).

## Table 2: every place that sets RERANK_MODEL or AUX_MODEL

`model_lifecycle.py:68-73` checks ANSWER, DEGRADE, AUX, OFFLINE only; `rerank_model` is not checked, so **no expected problem list changes** when RERANK_MODEL is also set. The failures come from `Settings()` raising. The message must name both keys in upper case (`invalid_env_names`, `model_lifecycle.py:25,86-89`).

| Place | Breaks? | Edit |
|---|---|---|
| `test_model_lifecycle.py:64` `test_retired_on_the_retirement_day` | yes | add `RERANK_MODEL=RETIRING_ID` |
| :69 `test_retiring_soon_is_fatal` | yes | same |
| :78 `test_retiring_model_outside_the_window_is_clean` | yes | same |
| :83, :85 `test_warn_window_is_the_settings_knob` | yes | same |
| :90 `test_warn_window_boundary_is_inclusive` | yes | same |
| :99 `test_unknown_model_id_is_fatal` | yes | add `RERANK_MODEL="test-unknown"` |
| :107 `test_deprecated_without_retirement_date_warns` | yes | add `RERANK_MODEL=DEPRECATED_ID` |
| :137 `TestCli::test_retiring_soon_exits_1` | yes (exit 1 but stdout empty, :139) | `monkeypatch.setenv("RERANK_MODEL", RETIRING_ID)` |
| :144 `::test_retiring_model_outside_window_exits_0` | yes | same |
| :151 `::test_deprecated_without_date_exits_0_but_prints_the_key` | yes | `... DEPRECATED_ID` |
| `test_probes.py:136` `test_readyz_ok_when_model_only_deprecated` (raises at `client_for`, :96) | yes; the only AUX case in the file | `monkeypatch.setenv("RERANK_MODEL", DEPRECATED_ID)` |
| `unit/test_gate.py:166` `test_stale_thresholds_detected` (fresh) | no (value equals default after refit) | add `setenv("AUX_MODEL", load_config().rerank_model)` as the ticket asks |
| `unit/test_gate.py:169` (stale) | yes: stderr says "config invalid", `"rerank-unit-other"` missing (:172) | add `setenv("AUX_MODEL", "rerank-unit-other")` |
| `unit/test_gate.py:134` `("RERANK_MODEL", " ")` | no: field validator fails first, names the key | none |
| `unit/test_rerank.py:31` delenv | no | rewrite |
| `.env.example:70` / `:81` | yes at :81 | `RERANK_MODEL=gpt-6-luna` |
| `test_settings.py:396-398` (loads every example value) | only if the example differs | none |
| `test_settings.py:198` AUX default | no | none |
| `docker-compose.yml:23,28` pass-through; `:149` kong `AUX_MODEL` | no by default; a user who overrides only one now fails boot | none |
| `ci-backend.yml:29-37` env (sets neither); `tests/ci/test_ci_workflow.py:126` forbids `*_MODEL` in that job | no | none |
| `.env.integration`, `conftest.py` `TEST_ENV` (:21-) | set neither | none |
| `tests/kong/check_kong.sh:23`, `tests/kong/test_render.py:252` | no (Kong only, no `Settings`) | none |
| `scripts/check_gate_committed.py:22` | reads `Settings()`; a mismatched env now gives "config invalid: RERANK_MODEL, AUX_MODEL" | none |

`test_model_lifecycle.py::test_cross_field_error_names_the_variables` (:189-197) expects only LANGFUSE names; unaffected (the validator raises its first failure; put the new check after the existing ones). `test_default_models_are_clean` and `test_readyz_ok_with_stub_db_and_default_models` pass unchanged.

A smaller option for the 8 `_settings()` calls: one line in the helper (`test_model_lifecycle.py:32`), `if "AUX_MODEL" in env: env.setdefault("RERANK_MODEL", env["AUX_MODEL"])`; the CLI and probe cases still need the explicit `setenv`.

## Exact edits in the four shared files

### `backend/src/config.py`
| Line | Old | Edit |
|---|---|---|
| 133 | `# Retrieval confidence gate (arch 12 §12.11). RERANK_MODEL must be the model the committed` | optionally add "and equal AUX_MODEL" (133-134) |
| 135 | `rerank_model: str = _env("RERANK_MODEL", default="rerank-3-lite")` | default `gpt-6-luna` |
| 137 | `rerank_timeout_ms: int = _env("RERANK_TIMEOUT_MS", default=700, gt=0, le=60000)` | `default=1500` |
| after 139 | `rerank_top_n: int = _env("RERANK_TOP_N", default=6, ge=6, le=100)` | add `rerank_candidates: int = _env("RERANK_CANDIDATES", default=15, gt=0)` |
| 163-166 | `# Voyage is rerank only until E2-T9...` / `voyage_api_key` / `voyage_base_url` | delete |
| 255 | `@field_validator("voyage_api_key", "persist_bucket", mode="before")` | `@field_validator("persist_bucket", mode="before")` |
| 263 | `@field_validator("kong_llm_api_key", "voyage_api_key", mode="after")` | `@field_validator("kong_llm_api_key", mode="after")` |
| 272 | `@field_validator("voyage_base_url", "cognito_jwks_url", mode="after")` | `@field_validator("cognito_jwks_url", mode="after")` |
| between 324 and 325 (`return self`) | | `if self.rerank_model != self.aux_model:` / `raise ValueError("RERANK_MODEL must equal AUX_MODEL (one route serves one model)")` |

### `.env.example`
| Line | Old | Edit |
|---|---|---|
| 79-80 | `# Retrieval confidence gate. RERANK_MODEL must match the model the committed thresholds were` | say it must also equal AUX_MODEL |
| 81 | `RERANK_MODEL=rerank-3-lite` | `RERANK_MODEL=gpt-6-luna` |
| 82-83 | `# Rerank: limit of the one call in ms (1 to 60000) and passages kept (6 to 100). On failure the` | mention RERANK_CANDIDATES |
| 84 | `RERANK_TIMEOUT_MS=700` | `1500` |
| after 85 | `RERANK_TOP_N=6` | add `RERANK_CANDIDATES=15` |
| 109-113 | `# Voyage is rerank only until E2-T9. ...`, `VOYAGE_API_KEY=REPLACE_ME`, `VOYAGE_BASE_URL=https://api.voyageai.com/v1`, blank | delete |
| 125-126 | `# S3 persist bucket for the embedding cache; ...` | add "optional for boot: REPLACE_ME or empty reads as not set" |

### `docker-compose.yml`
Add `  RERANK_CANDIDATES:` after line 30 (`  RERANK_TOP_N:`); delete line 34 `  VOYAGE_API_KEY:` and line 35 `  VOYAGE_BASE_URL:`. Lines 28-29 stay.

### `backend/tests/test_settings.py`
| Lines | Old | Edit |
|---|---|---|
| 148-187 | `class TestVoyageBaseUrl:` | delete |
| 312-329 | `def test_voyage_key_loaded(monkeypatch: pytest.MonkeyPatch) -> None:` | rename `test_env_example_keys_are_read()` (no monkeypatch); :322 set becomes `{"EMBED_MODEL", "EMBED_DIM", "PERSIST_BUCKET"}`; delete :323-329 |
| 332-337 | `def test_unfilled_optional_keys_read_as_unset(...)` | keep, PERSIST_BUCKET only (drop :334, Voyage half of :337) |
| 340-353 | `def test_bad_voyage_key_rejected`, `def test_voyage_base_url_must_be_https` | delete; put `test_rerank_defaults` and `test_rerank_model_must_equal_aux_model` here |

`PLACEHOLDER_SECRETS` import stays (:86).

### What E2-T15 touches (from its ticket; its state is still `research`, no plan, so lines are inferred)
| File | E2-T15 | Distance to our lines |
|---|---|---|
| `config.py` | LANGFUSE_HOST check when enabled (its ticket line 49): most likely inside lines 303-314 | our insert at 324/325 is 10+ lines away. Risk only if it instead edits the decorator at line 272 |
| `test_settings.py` | line 123 http -> https; new `test_langfuse_host_checked_when_enabled` (near 108-134); maybe `KONG_ONLY_KEYS` 28-34 | nearest of ours is 148, more than 3 lines |
| `docker-compose.yml` | `kong` service env, lines 140-151 | ours 28-35: far |
| `.env.example` | keep in step; Langfuse block 131-136, maybe kong block 58-67 | ours 79-85, 109-113, 125-126: none within 3 (126 to 131 is 5) |

No line of ours is within 3 lines of a line E2-T15 is known to touch. E2-T15 also adds optional keywords to `post_json` (its ticket line 44); the positional call `post_json("aux", body, t)` stays valid.

## The refit
- `fit_gate.py` writes `gate_thresholds.json` with `GATE_SCORE_MIN`, `GATE_GAP_MIN`, `rerank_model` (copied from the set, :165), `fitted_on` = sha256 of the set file bytes (:155-157), `demo_set`, `precision`, `date` = today UTC (:169); `indent=2` plus newline (:171).
- Set scores (`gate_demo_set.json:6-21`) all have at most 2 decimals. `k/100` gives the same float as the literal, so fit output values should be unchanged (0.68, 0.37999999999999995, precision 1.0). Only `rerank_model`, `fitted_on`, `date` change. Not run.
- Pins: `test_gate.py:103` (model), :104 (`sha256:` prefix), :102 (`demo_set`); `test_fit_gate.py:197-199` (name, "DEMO" note, `--check` == 0); :104-107 reads the committed file and expects a modified copy to fail. No test pins the threshold numbers (grep `0\.68|0\.37999` in `backend/tests`: no hit).
- `fit_gate.py` and `--check` need **no env**: they never build `Settings()` (imports only, :23-24; `gate.default_config` is lazy).
- `check_gate_committed.py` **does**: `Settings()` at :22 needs DB_HOST, DB_NAME, DB_USER, DB_PASSWORD, DB_POOL_SIZE, DB_STATEMENT_TIMEOUT_MS, KONG_LLM_API_KEY (`test_settings.py:15-23`) from env or `backend/.env`; without them it prints "config invalid" and exits 1. CI supplies them (`ci-backend.yml:29-37`) and runs both steps (:74, :77).
- `gate.py` needs no edit.

## Pins moved by the new files and keys
- `backend/tests/test_service_gate.py:39-57`: add after line 56, before the closing `}`:
```python
    # LunaRerankClient against a stub Kong (E2-T9).
    "integration/test_rerank_stub_kong.py": 1,
```
  `EXPECTED_INTEGRATION_COUNT` is computed (:60). The new file needs `pytestmark = pytest.mark.integration` as in `test_llm_gateway_stub_kong.py:26`, exactly one collected test.
- `test_cassettes.py:82-84`: add `"openai_rerank"` to the right-hand set and name the replaying test in the comment. The file must pass `load_cassette` and must not mention `authorization` / `api-key` (`test_http_replay.py:178-185`).
- `docs/testing.md:47-60`: add an `openai_rerank` (URL `/llm/aux`, hand-made) line. No test pins the doc.
- New env key `RERANK_CANDIDATES`: needs both a `Settings` field and an `.env.example` line (`test_settings.py:319`, :393). No test found that pins the compose pass-through list.
- `docs/ci.md`, `docs/repo-layout.md`: no count or file-list change found. `tests/ci`, `check_compose.sh`: no pin on integration files, cassettes or RERANK keys found.
- `test_rerank.py:120` asserts `rerank_timeout_ms == 700` (rewrite). `test_rerank.py:300-` (`test_gate_accepts_both_result_kinds`) is behaviour worth keeping in the rewrite.
- Coverage: `fail_under = 80` (`pyproject.toml:48`), 90% of changed lines (`backend/scripts/coverage_gate.sh:15`).

## For the plan
- Files: `config.py`, `retrieval/{rerank,embeddings}.py`, `.env.example`, `docker-compose.yml`, `pyproject.toml` (comment), `README.md`, `docs/testing.md`, `gate_demo_set.json`, `gate_thresholds.json`, tests `test_settings`, `test_model_lifecycle`, `test_probes`, `unit/test_gate`, `unit/test_rerank`, `llm_gateway/test_cassettes`, `test_service_gate`, new `integration/test_rerank_stub_kong.py`, cassette swap.
- Traps: import border; cassette set assert; `ValueError` from `post_json`; `.env.example` with the config change.

## Decisions
- None taken; the helper one-liner in Table 2 is an option only.

## Unverified
- Nothing was run: the break list is from reading the code.
- `poetry check --lock` staying green after deleting a comment (Poetry hashes parsed content; not checked against Poetry docs). CI runs it (`ci-backend.yml:54`).
- Refit output values (reasoned, `fit_gate.py` not run).
- E2-T15 line positions: inferred from its ticket.
- `README.md` and `docs/` were searched for `voyage|rerank-3` and related terms, not proofread for other stale rerank text.

## Not found
- Any `voyage|rerank-3` hit in `CLAUDE.md`, `.github/`, `kong/`, `tests/`, `scripts/`, `.env.integration`, `docs/ci.md`, `docs/repo-layout.md`, `docs/testing.md` (grep `-i`, hidden files).
- `backend/scripts/spikes/s_v1_voyage.py` named by `docs/spikes/S-V1.md:20` (Glob `backend/scripts/**/*voyage*`: none).
