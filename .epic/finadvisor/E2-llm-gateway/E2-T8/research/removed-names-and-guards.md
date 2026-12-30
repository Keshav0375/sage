# E2-T8 What does this ticket remove or rename, and which repo guards turn red?

All paths are relative to the worktree
`/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T8` (W). Found by Grep/Read only.
No test or script was run.

## Answer

Four guards turn red (or block the obvious design) that the ticket does **not** name:

1. `backend/tests/llm_gateway/test_cassettes.py:82` requires `openai_*.json` == its 7 cases. The new
   `openai_embeddings.json` fails all 7 parametrized runs.
2. `tests/kong/test_render.py:237` requires the literal line `EMBED_MODEL: text-embedding-3-small`
   in the compose `kong` service.
3. `backend/tests/unit/test_import_rules.py:41-48` forbids `src/retrieval/` importing
   `src.llm_gateway.transport`. Type the transport as `KongPost` from `src.llm_gateway.types`
   (`types.py:146-151`).
4. `backend/tests/integration/test_retrieval_sql.py:171,181` and large parts of
   `test_generations.py` assume generation 1 is active (the ticket only says "extra generation
   becomes 3").

Also named or implied: the `test_service_gate` count (16 to at least 17), three head pins,
`test_no_hardcoded_models` (now matches `text-embedding-`), and F401 on `Literal` in
`interfaces.py`.

`SpendCallback`, `PROVIDER`, the `cache` argument and `boto3` all **stay**. Only `InputType` and the
`max_attempts` parameter become dead. No dependency is removed.

`fit_gate.py --check` and `check_gate_committed.py` read nothing this ticket changes.

## 1. Every hit

Actions: **del** = delete, **chg** = change, **T9** = stays until E2-T9, **keep** = never changes.

### 1.1 `(?i)voyage` (199 matching lines, 20 files; all listed)

| path:line | n | action |
|---|---|---|
| `backend/src/retrieval/embeddings.py:1,34` | 2 | chg: module and `EmbedDimMismatch` docstrings |
| `backend/src/retrieval/embeddings.py:24,41,42,45,53,59,60,61,62,84,154,200,208,210` | 14 | T9: `PROVIDER`, `VoyageError`, `voyage_post` (one try), `VoyageClient` (rerank only) |
| `backend/src/retrieval/embeddings.py:57,66,68` | 3 | del: `VOYAGE_MAX_ATTEMPTS` docstring, retry loop, backoff |
| `backend/src/retrieval/embeddings.py:172,187,188,254,271,273` | 6 | del from `VoyageClient`; `embed`/`_request` move to `EmbedClient` without Voyage text |
| `backend/src/retrieval/rerank.py:12,26` | 2 | T9: file must not change |
| `backend/src/config.py:163` | 1 | chg comment (key is now rerank only) |
| `backend/src/config.py:165,166,253,261,270` | 5 | T9: `voyage_api_key`, `voyage_base_url`, their validators |
| `backend/src/config.py:168,169` | 2 | del (and comment `:167`); add `embed_max_attempts` (3, ge=1, le=10), `embed_backoff_ms` (100, ge=0) |
| `backend/src/config.py:170` | 1 | chg default to `text-embedding-3-small` |
| `.env.example:109` | 1 | chg comment, lines 109-110 ("Without the key every live embed fails" becomes false) |
| `.env.example:111,112` | 2 | T9 |
| `.env.example:113,114` | 2 | del; add `EMBED_MAX_ATTEMPTS=3`, `EMBED_BACKOFF_MS=100` |
| `.env.example:115` | 1 | chg `EMBED_MODEL=text-embedding-3-small` |
| `docker-compose.yml:34,35` | 2 | T9 |
| `docker-compose.yml:36,37` | 2 | del; add `EMBED_MAX_ATTEMPTS:`, `EMBED_BACKOFF_MS:`; also chg `:151` to `EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}` |
| `README.md:91` | 1 | chg: only rerank still calls Voyage (E2-T9) |
| `backend/pyproject.toml:23` | 1 | T9 (the E2-T9 ticket deletes this comment) |
| `backend/migrations/versions/0002_v3_schema.py:39` | 1 | keep (never edit 0002) |
| `backend/scripts/spikes/s_v1_voyage.py:1,3,19,20,21,50,57,62,108` | 9 | del file |
| `backend/tests/spikes/test_s_v1_script.py:14,16,38,49,76` | 5 | del file |
| `backend/tests/unit/test_voyage_embed.py:1,17,22,31,55,71,73,78,91,98,110,112,113,116,131,135,139,179,182,185,226,228,238,243,264,267,269,280,281,282,297,299,310,312,315` | 35 | del file (replaced by `test_embed.py`) |
| `backend/tests/unit/test_rerank.py:1,19,25,29,30,31,62,80,82,106,148,151,152,154,235,279,282,284,295` | 19 | T9: unchanged |
| `backend/tests/fixtures/cassettes/voyage_rerank.json:2,6` | 2 | T9 |
| `backend/tests/integration/test_embedding_cache_s3.py:14,29,40,46,47,62,69` | 7 | chg: rewrite for `EmbedClient` |
| `backend/tests/integration/test_generations.py:24,60,75,101,204,213,228,253,353,361,365,367,372,373` | 14 | chg |
| `backend/tests/integration/test_retrieval_sql.py:41,161` | 2 | chg |
| `backend/tests/integration/test_v3_schema.py:556` | 1 | chg: two rows; `voyage-4` stays as the retired row |
| `backend/tests/unit/test_generations_sql.py:15,16,17,18,21,32,36,41,42` | 9 | chg model literals |
| `backend/tests/test_settings.py:146,150,159,160,166,169,171,172,179,182,310,320,322,323,325,326,327,332,335,339,340,343,347,348,351` | 25 | T9: unchanged |
| `docs/spikes/S-V1.md:1,9,12,16,19,20,27,34,43,45,52,60,61,63,76,77,80,84,86,88,98,99` | 22 | keep (history; a test reads it) |

Zero hits in `CLAUDE.md`, `docs/ci.md`, `docs/testing.md`, `docs/repo-layout.md`,
`docs/architecture.svg`, `docs/spikes/S-E1.md`, `Makefile`, `.env.integration`, `.github/`, `kong/`,
`tests/`, `backend/tests/conftest.py`.

### 1.2 `InputType|input_type` (25 lines, 7 files)

| path:line | action |
|---|---|
| `backend/src/retrieval/interfaces.py:8` | del `InputType` |
| `backend/src/retrieval/interfaces.py:16` | chg `async def embed(self, texts: list[str]) -> list[list[float]]: ...` |
| `backend/src/retrieval/embeddings.py:22` | chg `from src.retrieval.interfaces import EmbedUnavailable` |
| `backend/src/retrieval/embeddings.py:169,177,184,250,258` | del/move: `EmbedClient` has no `input_type`; body is `model`, `input`, `dimensions` |
| `backend/tests/integration/test_retrieval_sql.py:23,46,48,49` | chg `FakeEmbedder.embed(texts)` (also the assert at `:120`, `[(["custody"], "query")]`) |
| `backend/scripts/spikes/s_v1_voyage.py:33,36,70,72,79,81,82` | del file |
| `backend/tests/spikes/test_s_v1_script.py:49,51` | del file |
| `backend/tests/unit/test_voyage_embed.py:134` | del file |
| `docs/spikes/S-V1.md:34,39,47` | keep |

### 1.3 `\.embed\(` (28 lines, 4 files), and `embed` on `VoyageClient`

| path:line | action |
|---|---|
| `backend/src/retrieval/retriever.py:105` | chg `embed([query])` |
| `backend/tests/integration/test_embedding_cache_s3.py:48` | chg `embed_documents([TEXT])` |
| `backend/tests/integration/test_generations.py:367,373` | chg `EmbedClient(...).embed_documents(texts)` |
| `backend/tests/unit/test_voyage_embed.py` (24 lines) | del file |
| `backend/src/retrieval/embeddings.py:169-189` (`def embed`) | del from `VoyageClient`, moves to `EmbedClient` |

Unrelated `embed` words (no change): `s_e1.py`, `s_k1/*`, `kong/*`, `tests/kong/stub_openai.py`,
`docs/architecture.svg`, the SQL variable `embed` in `test_v3_schema.py:755`.

### 1.4 `VoyageClient` (16 lines, 6 files)

| path:line | action |
|---|---|
| `backend/src/retrieval/embeddings.py:154` | T9 (chg docstring `:155`: it is no longer the `Embedder`) |
| `backend/src/retrieval/rerank.py:12,26` | T9 |
| `backend/tests/unit/test_rerank.py:19,80,82,151` | T9 |
| `backend/tests/integration/test_embedding_cache_s3.py:14,47` | chg |
| `backend/tests/integration/test_generations.py:24,367,373` | chg |
| `backend/tests/unit/test_voyage_embed.py:1,17,71,73` | del file |

### 1.5 `voyage_post` (3 lines, 1 file)

`embeddings.py:45` T9 (one try); `:200` chg (drop `max_attempts=1` at `:206`); `:254` del (moves
with `_request`).

### 1.6 `max_attempts` (9 lines, 4 files)

`embeddings.py:51,56,66,206` del. `embeddings.py:130` and `config.py:181` are `s3_max_attempts`,
keep. `config.py:168` del. `s_c2_cognito.py:139`, `test_s_c2_script.py:223` are unrelated.

- `VOYAGE_MAX_ATTEMPTS|voyage_max_attempts` (5 lines): `.env.example:113`, `config.py:168`,
  `embeddings.py:57,66`, `docker-compose.yml:36`. All del.
- `VOYAGE_BACKOFF_MS|voyage_backoff_ms` (5 lines): `.env.example:114`, `config.py:169`,
  `embeddings.py:68`, `docker-compose.yml:37`, `test_voyage_embed.py:98`. All del.

### 1.7 `s_v1_voyage` (4 lines), `test_s_v1_script` (4), `test_voyage_embed` (0 text hits)

- `s_v1_voyage`: `test_s_v1_script.py:14` (del file), `s_v1_voyage.py:3` (del file),
  `docs/spikes/S-V1.md:20,99` (keep).
- `test_s_v1_script`: only its own function names (`:26,63,78,90`).
- No other file imports either; no file names `test_voyage_embed`.

### 1.8 `cache_key\(` (15 lines, 6 files)

| path:line | action |
|---|---|
| `backend/src/retrieval/embeddings.py:87` (body `:88`) | chg `cache_key(text, model, dim)`, key `sha256:model:dim` |
| `backend/src/retrieval/embeddings.py:234` | chg call (moves to `EmbedClient`) |
| `backend/tests/integration/test_embedding_cache_s3.py:62,69` (import `:14`) | chg |
| `backend/tests/unit/test_voyage_embed.py:78,91,116,238,243,280,281,282` | del file |
| `src/cache/answer_cache.py:59`, `test_answer_cache.py:79`, `test_answer_cache_key.py:44` | **other function, do not touch** |

### 1.9 `voyage-4` (47 lines, 12 files)

- chg: `.env.example:115`, `config.py:170`, `test_embedding_cache_s3.py` (2),
  `test_generations.py` (8), `test_retrieval_sql.py:161`, `test_generations_sql.py` (9),
  `test_v3_schema.py:556` (keeps the retired row).
- del: `s_v1_voyage.py` (2), `test_s_v1_script.py` (2), `test_voyage_embed.py` (11).
- keep: `0002_v3_schema.py:39`, `S-V1.md` (8).

## 2. S-V1 and `test_spike_result_files.py`

`backend/tests/spikes/test_spike_result_files.py:18-42` reads only `docs/spikes/S-V1.md`
(`:19 text = (SPIKES_DIR / "S-V1.md").read_text(...)`): four `## Measurement N` sections, each with a
`Result:` line (number with unit, or `UNVERIFIED (...)`), then `Threshold:`, `Verdict:`, `Fallback:`.
It never opens or imports the script or its test. **Deleting both breaks nothing.** The only
importer of `s_v1_voyage` is `test_s_v1_script.py:14`; nothing imports that test.

## 3. After `VoyageClient` shrinks to `rerank`

| name | state | why |
|---|---|---|
| `SpendCallback`, `on_spend` | used, keep | `rerank` calls it (`embeddings.py:216-217`); `test_rerank.py:274,277-284` |
| `PROVIDER = "voyage"` | used, keep | `test_rerank.py:284` asserts `("voyage", "rerank-3-lite", 9)` |
| `cache` argument | unused by `rerank`, **keep in the signature** | `test_rerank.py:82,151` pass `InMemoryEmbeddingCache()` positionally. Ruff selects `E,F,I,N,UP,B,A,SIM` (`backend/ruff.toml:5`), so an unused argument is not flagged |
| `InMemoryEmbeddingCache` | keep | `test_rerank.py:19` |
| `boto3`, `botocore.Config` | used, keep | `S3EmbeddingCache` (`embeddings.py:115-151`) |
| `random` | keep | used by the old backoff; `EmbedClient` needs it for jitter |
| `asyncio`, `hashlib`, `json`, `sys`, `log`, `_finite` | used, keep | |
| `InputType` | dead, del | |
| `max_attempts` param | dead, del | |
| `_batches`, `_documents`, `_request`, `_usable`, `_read`, `_write` | move to `EmbedClient` | |
| dependencies | none removed | `boto3`, `httpx`, `moto`, `respx` all still used |

Unchanged `test_rerank.py` needs this from the one-try `voyage_post`:

- no call without a key (`:234-240`);
- message exactly `Voyage rerank failed: HTTP 429` (`:295`, from `f"Voyage {path} failed: {failure}"`,
  `embeddings.py:84`);
- a non-JSON reply gives `VoyageError` (`:204`; the `except ValueError` at `embeddings.py:82`);
- deadline under 0.8 s (`:125`);
- URL `{voyage_base_url}/rerank` (`:106,154`).

No `src/` code builds `VoyageClient` today (only tests; `rerank.py` uses it as a type), so there is
no runtime wiring to change.

**What E2-T9 removes later** (its "Delete" and "Change"): `VoyageClient`, `voyage_post`,
`VoyageError`, `PROVIDER`, `SpendCallback`, old `RerankUnavailable`, `VOYAGE_API_KEY`,
`VOYAGE_BASE_URL` with validators, `voyage_rerank.json`, the pyproject comment, the README line, the
Voyage tests in `test_settings.py`; it rewrites `test_rerank.py`. E2-T8 leaves exactly these.

## 4. Guards

### Red unless edited

| guard | why | edit |
|---|---|---|
| `backend/tests/llm_gateway/test_cassettes.py:82` | `assert {path.stem for path in CASSETTE_DIR.glob("openai_*.json")} == set(CASES)` | chg `:82` to allow `openai_embeddings` (and docstring `:1`). E2-T9 will hit it again with `openai_rerank` |
| `tests/kong/test_render.py:237` (CI `ci-kong.yml:46`) | `self.assertIn("EMBED_MODEL: text-embedding-3-small", lines)` | add `("EMBED_MODEL", "text-embedding-3-small")` to the loop at `:230-235`, del `:237` |
| `backend/tests/test_service_gate.py:44` | `"integration/test_retrieval_sql.py": 16`; new `test_or_words_without_vector` | 17 (more if parametrized). Other counts hold (`:42` = 3, `:45` = 6, `:49` = 16) if no other integration test is added |
| `backend/tests/test_migrations.py:36` | `HEAD = "0007"` | new revision (`0008`, `down_revision = "0007"`) |
| `tests/compose/check_compose.sh:140-144` | `[ "$version" = "0007" ]` (`:141`, echo `:144`) | `0008` |
| `backend/tests/docker/check_image.sh:139-140` | `[ "$version" = "0007" ]` | `0008` |
| `backend/tests/integration/test_v3_schema.py` | `:329` `"tenants.active_embed_gen": "1"`; `:437` seed `"embed_gen": 1`; `:555-556` one row, no `ORDER BY`; `:750,752` inserts gen 2 (PK clash) | `"2"`; `2`; two rows with `ORDER BY gen`; `3`, `3`. `:631-634` (gen1 index) stays true; add the gen2 index assert. `rls_support.py` seeds through `_row`, so `:437` covers it |
| `backend/tests/integration/test_retrieval_sql.py` | gen 1 assumed active | `:161` `(3, ...)`; `:164` `embed_gen=3`; `:171` `statement(2, ...)`; `:181` `chunks_embedding_gen2_hnsw`; `:182` `= 3` |
| `backend/tests/integration/test_generations.py` | gen 1 becomes `retired`, gen 2 already exists | old 1 to 2, new 2 to 3, third 3 to 4: `:33` `PASSED`, `:57,68` defaults, `:75-76`, `:86-88` `(1, 2)`, `:101-115`, `:120` (`Validation(3, 0.0)` must become 4, or the "validation record" case stops testing), `:127-198`, `:206-264` (incl. `chunks_embedding_gen2_hnsw` at `:221,226`), `:276,287`, `:320-347`, `:364-396` |
| F401 (`ruff check .`) | `interfaces.py:3` `from typing import Literal, Protocol`; `Literal` is used only at `:8` | drop `Literal` |

The `test_generations.py` ranges were read from the source, not run.

### Constraints on the new code (red if ignored)

| guard | rule |
|---|---|
| `backend/tests/unit/test_import_rules.py:41-48` (CI `ci-backend.yml:89`) | `src/retrieval/` may import only `src.llm_gateway.types` or `.interfaces`; it uses `ast.walk`, so `TYPE_CHECKING` imports count. `:74` plants exactly `from src.llm_gateway.transport import KongTransport` as bad. Use `KongPost` |
| `backend/tests/test_no_hardcoded_models.py:7-10,17` | no `gpt-<digit>` or `text-embedding-` anywhere in `backend/src/` (comments too) except `config.py` and `llm_gateway/prices.py` |
| `backend/tests/test_import_boundary.py:14-17` | `kong_llm_base_url` only in `config.py` and `transport.py` |
| `backend/tests/unit/test_retrieval_static.py:12-13,25` | any SQL string reading `chunks` (the OR-words leg too) holds `valid_range @>` and `upper_inf(system_range)` in the same string; at least 3 reads |
| `backend/tests/test_settings.py:316-318,391` | every `.env.example` key is a `Settings` field: add both new keys to `config.py` and `.env.example` together, remove both old ones together |
| `backend/tests/helpers/test_http_replay.py:178-185` | the new cassette (note included) holds no `authorization` or `api-key`, and loads |
| mypy (`ci-backend.yml:66`, `mypy src/`, strict) | only `src/`; no line to edit. `KongTransport.post_json` (`transport.py:146-156`) has extra keyword-only args with defaults, so it fits `KongPost` |
| coverage (`backend/pyproject.toml:46-49` `fail_under = 80`; `scripts/coverage_gate.sh:15` `--fail-under=90` on `src/*.py`) | no line to edit; new lines in `embeddings.py` and `retriever.py` need tests. Deleting the spike test does not matter (`source = ["src"]`) |

### `test_settings.py` lists

No list needs a removal. It has **no** case for `VOYAGE_MAX_ATTEMPTS` or `VOYAGE_BACKOFF_MS`, so the
ticket line "drop the cases for the two removed keys" has nothing to drop. `EMBED_MODEL` is **not**
in `KONG_ONLY_KEYS` (`:28-34`). Only add asserts for the two new defaults. The set at `:320` stays.

### Not affected

`pyproject.toml` has no coverage, mypy or ruff excludes and no marker tied to the removed files.
`tests/ci/test_ci_workflow.py`, `check_no_litellm.sh`, `src/model_lifecycle.py` (no embed or rerank
text), `backend/tests/conftest.py` `TEST_ENV`, `.env.integration`, `kong/entrypoint.sh`,
`tests/kong/check_kong.sh` (it already unsets `EMBED_MODEL`, `:22-23`).

### `docs/testing.md`

No test reads it, so it cannot go red. Add the `openai_embeddings` cassette (URL `/llm/embeddings`,
replayed by `test_embed.py`) at `:47-57`; the text there says `test_cassettes.py` replays the listed
ones. `docs/ci.md`, `docs/repo-layout.md`, `CLAUDE.md` need no change.

## 5. The two gate commands

Both run in CI job `backend-static`, `ci-backend.yml:72-77`, from `backend/`.

| command | reads | this ticket changes it? |
|---|---|---|
| `python scripts/fit_gate.py --check` (`backend/scripts/fit_gate.py`) | raw bytes of `backend/scripts/gate_demo_set.json` (`:26,155-157`: model, sha256) and `backend/src/retrieval/gate_thresholds.json` (`:159`); checks the `fitted_on` hash and refusal precision (`:126-135`). No `Settings` | No. It imports `src.retrieval.gate`, which imports `interfaces.Passage`, so `interfaces.py` must still import cleanly |
| `python scripts/check_gate_committed.py` (`backend/scripts/check_gate_committed.py`) | `Settings().rerank_model` (env and `backend/.env`, `config.py:79-82`, `extra="ignore"`) against `rerank_model` in `gate_thresholds.json` (`:22-31`) | No. `RERANK_MODEL` stays `rerank-3-lite` (`config.py:135`, `gate_thresholds.json:4`). `config.py` must still build; stale `VOYAGE_MAX_ATTEMPTS` in a local `.env` is ignored |

## Evidence

Greps with the Grep tool (ripgrep), path = W; hidden files such as `.env.example` and `.github` were
searched. Counts are matching lines.

| pattern | lines | files |
|---|---|---|
| `(?i)voyage` | 199 | 20 |
| `InputType\|input_type` | 25 | 7 |
| `\.embed\(` | 28 | 4 |
| `VoyageClient` | 16 | 6 |
| `voyage_post` | 3 | 1 |
| `max_attempts` | 9 | 4 |
| `VOYAGE_MAX_ATTEMPTS\|voyage_max_attempts` | 5 | 4 |
| `VOYAGE_BACKOFF_MS\|voyage_backoff_ms` | 5 | 5 |
| `s_v1_voyage` | 4 | 3 |
| `test_s_v1_script` | 4 | 1 |
| `test_voyage_embed` | 0 | 0 |
| `cache_key\(` | 15 | 6 |
| `voyage-4` | 47 | 12 |

In the table above, `\|` is a plain `|` in the pattern. Code evidence is cited inline as path:line.

## For the plan

- Add to the ticket's file list: `backend/tests/llm_gateway/test_cassettes.py`,
  `tests/kong/test_render.py`.
- `EmbedClient.__init__(self, settings: Settings, transport: KongPost, cache: EmbeddingCache)` with
  `from src.llm_gateway.types import KongPost`.
- Criterion 8 grep passes once `config.py:168-169`, `embeddings.py:57`, `.env.example:113-114` and
  `docker-compose.yml:36-37` are gone and the two spike files and `test_voyage_embed.py` are deleted.
- Trap: `cache_key` also exists in `src/cache/answer_cache.py`; do not rename that one.
- Comments that go stale without a `voyage` hit: `.env.example:110,118`, `config.py:173-174` (cites
  spike S-V1, a Voyage spike).

## Decisions

- Widen `test_cassettes.py:82` rather than rename the cassette: the ticket fixes the name
  `openai_embeddings.json` (criterion 1).

## Unverified

- No test, ruff, mypy or script was run; "red" is read from the assertions.
- `test_rls_roles.py` and `test_leak_matrix.py` were grepped, not read in full; neither showed an
  assumption that generation 1 is active. A real integration run must confirm.
