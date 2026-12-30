verdict: PASS
sha: eab32b2a6bdab4dda9cdc6309edb748912d62055

Diff `f7d5395..eab32b2`. No blocker and no fix stands. The code lens said FAIL (`voyage-post-unpinned`); I confirmed
the test gap and lowered it to a note (N1, reasons below). Paths are relative to the worktree
`context/.runtime/sde/worktrees/E2-T8`. I have no shell: every run below was made by a review-part, and I checked each
finding by reading the file and line. `execution.md` was not read (reviewer rule: judge the code, not the story).

## Result per lens

| lens | its verdict | my verdict | report |
|---|---|---|---|
| code | FAIL voyage-post-unpinned | PASS, lowered to N1 | `research/review-code.md` |
| security | PASS | PASS | `research/review-security.md` |
| ai | PASS | PASS | `research/review-ai.md` |
| database | PASS | PASS | `research/review-database.md` |
| infra | PASS | PASS | `research/review-infra.md` |

## The three promises

| promise | result | evidence the reviewers produced |
|---|---|---|
| Vectors of two models are never compared | holds on the read side | `retriever.py:122-127` reads the generation's `model_id` and drops the vector on a mismatch; `test_other_model_is_full_text_only` passed on real Postgres. Cache key holds model and dim: probe with preloaded old-model entries made one live call. Real Kong image with a stub: another model gives 400 and the upstream is not called. Open by design: the write side (E4 ingest) and an old api image on a 0008 database (docstring of 0008: downgrade first) |
| A failed or late query embedding ends in full text | holds for every provider failure tried | probe of the real `EmbedClient` over `KongTransport`: 429, 5xx, 4xx, hang, slow body, broken gzip, bad JSON, bad index, NaN, over 65504 and others all give `EmbedUnavailable`, at most 352 ms. Retriever: 18 passed on Postgres. By design a wrong vector length raises `EmbedDimMismatch` (arch 12.2 stage 6). Limits: N5, N6, N7 |
| No Kong value can expose the OpenAI key | holds for the variables this diff handles; **not for every Kong variable** (N2, N3) | about 40 runs of `entrypoint.sh render` with marker keys: bad `KONG_LOG_LEVEL`, `EMBED_MODEL` and `OPENAI_UPSTREAM_URL` values exit 1, no key in the output, no file. Both holes of `E2-T5-entrypoint-hardening.md` are closed. Removing each new check makes `test_render.py` fail |

## Acceptance criteria

All 8 are met, with D16 and the model guard; the table with path:line and test ids is in `research/review-code.md`.
Runs: unit 871 passed, integration 131 passed, ruff, format and mypy clean, `tests/kong` 10 OK, `tests/ci` 71 OK,
`check_compose.sh` and `check_kong.sh all` ok, both gate scripts exit 0, removed-names grep empty, gitleaks clean.
Criterion 7 was proved by mutation: the literal back on kong gives `FAIL: api and kong do not share EMBED_MODEL`.
Migration 0008, run as `fa_owner` with tenants and gen 1 chunks: upgrade, failed upgrade, downgrade, and a refused
downgrade with a gen 2 chunk all keep the rows and FORCE RLS.

## Behaviour pinned by the deleted tests

`test_s_v1_script.py`: the script is deleted, no gap. `test_voyage_embed.py`: 18 functions mapped in
`research/review-code.md`; all behaviour of code that still exists is pinned, except three points of `voyage_post` (N1).

## Findings

| # | severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|---|
| N1 | note | backend/src/retrieval/embeddings.py:64-77 | Three behaviours of `voyage_post` lost their test: the Bearer header, `DecodingError` handled, class name instead of `str(exc)` | Mutating each one leaves 78/78 green. A later edit that drops the header would turn rerank off (RRF order) with CI green | code |
| N2 | note | kong/entrypoint.sh:55 | The level check reads `KONG_LOG_LEVEL` only; the image also takes `KONG_LOG_LEVEL_FILE` | Someone with write access to kong's env points it at a file holding `debug`: the marker key was logged (reproduced). Open before this diff | security |
| N3 | note | kong/entrypoint.sh:55 | `KONG_NGINX_PROXY_ERROR_LOG="/dev/stderr debug"` is not checked | Same access: the marker key was logged (reproduced). Open before; `KONG_NGINX_*` logging is with E7-T8 | security |
| N4 | note | kong/entrypoint.sh:49-51 | `OPENAI_UPSTREAM_URL` accepts any host, plain http too | Same access: Kong sends the key to that host. Open before; test-stub setting | security |
| N5 | note | backend/src/retrieval/retriever.py:146 | OR words can pass `RETRIEVAL_TIMEOUT_MS` on a large corpus, and that error is not caught. RLS also stops `fa_app` from using the GIN index (`@@` is not leakproof, older than the diff) | Embeddings down, common words, many chunks: retrieval raises. UNVERIFIED, no corpus; `shortcut:` comment at :54 | code, database |
| N6 | note | backend/src/retrieval/retriever.py:115 | Only NUL is removed from the query (older than the diff) | A lone surrogate gives `EmbedUnavailable`, then the full-text bind should raise (seen with plain asyncpg only) | ai |
| N7 | note | backend/src/config.py:169 | `EMBED_DIM` accepts values other than 1024, the column is `halfvec(1024)` (older) | `EMBED_DIM=512`: the dense SQL should raise and not degrade | ai |
| N8 | note | backend/src/retrieval/retriever.py:120-121 | The log drops the cause of `EmbedUnavailable` | A wrong key (401), a model mismatch in Kong (400) and an outage look the same | ai |
| N9 | note | backend/src/retrieval/retriever.py:122 | The pointer read takes ACCESS SHARE on `embedding_generations`, outside the statement timeout, until the transaction ends | A query waited 1.70 s behind a waiting `owner_sql` register step (measured). Documented at `generations.py:80-81` | code, database |
| N10 | note | backend/src/retrieval/embeddings.py:281-283 | A 5xx with a body that cannot be decoded is not retried | 503 with corrupt gzip: 1 call, not 3; it still degrades | code |
| N11 | note | backend/tests/unit/test_embed.py:195-217 | No case for a duplicate or missing `index`; the code is right (probe) | A looser check would stay green | code |
| N12 | note | backend/migrations/versions/0008_openai_embed_generation.py:4-6 | Does not say that the downgrade runs from the new image | The old image has no 0008 file and cannot downgrade | infra |
| N13 | note | tests/ci/test_ci_workflow.py:232 | `if: false` on the line under a kong command stays green | The step is skipped and the gate passes; commented and `true #` lines are caught | infra |
| N14 | note | docs/spikes/S-V1.md:20, :99 | Says to run the deleted script; the ticket keeps the file as history | File not found | code |
| N15 | note | docker-compose.yml:151 | A local `.env` with `EMBED_MODEL=voyage-4` now reaches kong too | Search is full text only, with a warning. Put it in the PR body | infra |

**Why N1 is not a fix.** The code is right today (read at `embeddings.py:61-77`, and `rerank.py:32` catches the result).
The ticket itself deletes `test_voyage_embed.py` and freezes `test_rerank.py`. Nothing in `backend/src` constructs
`VoyageClient`, so no request reaches this code. E2-T9 depends on this ticket and deletes `voyage_post`. The lost tests
cover old branches, not new ones. If E2-T9 is dropped or delayed until rerank is wired, add the one test that
`review-code.md` describes.

## Dropped findings

- A bare `OSError` or `RuntimeError` from a transport escapes `embed()` (ai): only by injection; on real sockets httpx mapped every error.
- An empty `KONG_LOG_LEVEL` stops Kong at start (security): it fails closed, compose does not pass the variable, same as before.
- Generation 1 chunks are hidden after the upgrade (database): the ticket asks for it.
- An embedding cancelled at 350 ms leaves no ledger row (security): accepted in research, owned by E2-T13.

## Follow-ups (real, but outside this ticket)

- E7-T8 or E2-T15: refuse `KONG_LOG_LEVEL_FILE` and any `KONG_NGINX_*ERROR_LOG` with `debug` (N2, N3); decide on N4.
- E2-T11: keep the retrieval transaction short, before the model stream (N9); refuse lone surrogates in the question (N6); log the cause (N8).
- E4: compare `EMBED_MODEL` with the generation that ingest writes into; measure the OR-word leg as `fa_app` (N5).
- Next ticket on `config.py`: pin `EMBED_DIM` to 1024 (N7). Next on `tests/ci`: N13.
- Factory: two parts of one ticket share the compose project `sde-e2-t8-it` and tore down each other's integration run (failed attempts before the clean pass).

## Not checked

- Real OpenAI (reply shape, gzip, latency against 350 ms, quality): E9-T1.
- `check_image.sh` (red on master, not a gate), `coverage_gate.sh` (90% of changed lines), actionlint.
- An old api image on a real 0008 database; a deadlock between a running 0008 and live queries.
