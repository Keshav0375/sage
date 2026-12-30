verdict: PASS

Plan: `E2-T9/plan.md`. Worktree `context/.runtime/sde/worktrees/E2-T9` at 0024905, clean. `B/` = `backend/`.

| check | result | evidence (file:line or command) |
|---|---|---|
| Every criterion has a test or a holding reason | ok | 9 criteria (plan.md:9-17) against the 9 ticket boxes; no `after merge`; criterion 7 is a command (grep and `make test-unit`, commands 6 and 10) |
| `after merge` not used to dodge | ok | not used |
| Reply check, traced by running the plan's `_scores` and call code through the real `KongTransport.post_json` on a `MockTransport` (pydantic 2.13.4, httpx 0.28.1, Python 3.12) | ok | score bool, float, str, null, NaN, Infinity, -1, 101, 10**400; id bool, float, str, null; repeated id (also equal score); id 14 replaced by -1; missing id; refusal; finish_reason length, content_filter, null: each `rerank failed: unexpected response`, 1 call, no cause or context. Extra id -1, 15, 99, 10**400: scores equal the reply without the extra |
| Envelope and content failures | ok | same run: top-level list, string, number, null; choices missing, empty, not a list; message or content null or wrong type; non-JSON, non-UTF-8, 5000-digit int, 200,000-deep body and content; extra or missing keys; repeated key; 2 MB content: none scored, none escaped, 1 call. HTTP 500 and deadline: 1 call. Lone surrogate and bad URL: 0 calls, as plan.md rows 5 and 6 say |
| Fallback is RRF order, degraded, no score | ok | plan.md edit 5 keeps the fallback of B/src/retrieval/rerank.py:32-37 (`rerank_score` None, `retrieval_degraded` True, `passages[:top_n]`); only `RerankUnavailable` reaches it, and every case above raises it |
| One call | ok | B/src/llm_gateway/transport.py:146-169 (`post_json`, no retry), :253-259 (one `send`); plan adds no loop |
| research.md reply-failure table, every row | ok | rows 1-16 map to parameter ids at plan.md:29-46; row 10 (cancel) is a propagate test |
| research.md id-or-score table, every row | ok | rows 1-6 at plan.md:50-55 |
| research.md `voyage\|rerank-3` table, every row | ok | own `git grep -niE 'voyage\|rerank-3'` in the worktree: every hit outside docs/spikes is in plan.md's edit or keep table |
| research.md equal-model table, every row | ok | own grep of `AUX_MODEL\|RERANK_MODEL`; B/tests/test_model_lifecycle.py:32-35, :137-151, B/tests/test_probes.py:136, B/tests/llm_gateway/test_payload.py:134-138, B/tests/unit/test_gate.py:166-169 match the planned edits |
| Paths and symbols exist or are marked new | ok | `KongPost` (llm_gateway/types.py), `_unique_keys` (parser.py:75-79), `hang`/`body_reply`/`raising`/`broken_gzip`/`KEY` (tests/unit/test_embed.py), `stub_server`/`read_head` (tests/llm_gateway/support.py), `s_e1.py` system text and schema, `_env_example` (tests/test_settings.py:188), named existing tests |
| Callers listed (`rerank_passages`/`RerankUnavailable`/client; `Settings.rerank_model`) | ok | `git grep`: only config.py, embeddings.py, rerank.py, test_rerank.py, test_settings.py; rerank_model also check_gate_committed.py:22 and gate tests |
| "Change together" table | ok | new key in config, .env.example, compose (optional key); integration count in test_service_gate.py; no job, folder, dependency or table |
| Arch match | ok | 12-ai-system.md 12.2 (15, keep 6, 1,500 ms, one call), 12.10 (defaults, boot check), 12.11 (no score); 13.12; ADR-056 as amended by ADR-060 and ADR-061 |
| decision.md D5, D12, D14, D15, E2-T3 and E2-T9 entries; execution.md E2-T9 items | ok | one call, `model` sent, cap 1000, `KongPost`, `finish_reason` stop only. D14 binds the executor, not the plan |
| Stale providers | ok | none added |
| sde:finadvisor-map rules (knobs, no text in logs, RLS, transactions) | ok | error text is status or class name, raised outside `except`; no DB change. The map skill was not loaded (not on the skills line); checked against these four rules only |
| Scope | ok | gate.py and main.py untouched, no second call, no size cap |
| Commands exist | ok | Makefile `test-unit`, `test-integration`; tests/compose/check_compose.sh; scripts/check_no_litellm.sh; check_gate_committed.py; worktree.py `--slot` |
| Planned test suite, lint, gate refit values | not checked | no code written yet; the refit values (0.68, 0.38) were not re-run |

## Fix
none
