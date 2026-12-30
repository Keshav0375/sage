verdict: PASS

E2-T8 research check, attempt 1. Base: worktree at `f7d5395` = `origin/master`. Probes used a throwaway `pgvector/pgvector:0.8.5-pg17`
(stopped and removed), a scratch copy of `src/`, `migrations/` and `kong/`, and marker keys only. The worktree was not changed.
No pytest suite was run. N1 to N5 below are for the planner; none changes the file list.

| claim or check | result | evidence |
|---|---|---|
| Criteria 1-8 and D16 have facts, files and a named test | ok | research.md "Criteria", "Files to change", "Tests" rows 1-9 |
| Removed names, grep over the whole worktree, hidden and untracked included | ok | same hits as research.md's table; no unlisted file |
| Head pins, same grep | ok | only `test_migrations.py:36`, `check_compose.sh:141,144`, `check_image.sh:139-140` |
| Next migration is 0008 | ok | `git ls-tree origin/master backend/migrations/versions/` ends at 0007 |
| 0008 upgrade, downgrade 0004, upgrade as `fa_owner` with one tenant at 0007 | ok, run | rows `1 retired`, `2 active`, pointer and default 2, then 1, then 2; both tables stay FORCE; gen 2 index appears, goes, returns |
| From empty: upgrade head, downgrade base, upgrade head (one transaction each) | ok, run | ends at 0008 |
| Without NO FORCE as `fa_owner` | ok, run | INSERT refused by RLS; both UPDATEs `UPDATE 0`; `DELETE 0` |
| Downgrade with a gen 2 chunk fails and rolls back | ok, run | `chunks_embed_gen_fkey`; still 0008, FORCE on, index there |
| Seed query needs `ORDER BY gen` | ok, run | heap order after the upgrade is 2, 1 |
| OR words SQL, `' & '` not `'&'` | ok, run | `-custody "rule` matches; bare `&` gives `'...x=1\|y=2'`; 20,000 random strings: no error, no changed node count, no lexeme with a space |
| `post_json` exception table (httpx 0.28.1, httpcore 1.0.9) | ok, run | 307/400/429/503 `HTTPStatusError`; broken gzip `DecodingError`, not a `TransportError`, no row; bad port `InvalidURL` (boots); non-JSON, deep, huge int: estimated row; over-cap 413, no row |
| Cancel phases | ok, run | real socket, before headers and mid body: `TimeoutError`, 0 rows; in the ledger wait: `TimeoutError`, 1 row |
| Gzip works with no new code | ok, run | httpx sends `Accept-Encoding` with gzip and `response.json()` decodes; `kong.yml.tmpl` sets gzip upstream |
| `KongPost` and import rule | ok | `types.py:146-151`; `test_import_rules.py:41-48,74`; `KongTransport.post_json` only adds optional keywords |
| `debug ` and `__` leaks today, and the proposed checks, with `sh` | ok, run | today ` debug`, `debug `, `DEBUG` pass and a `__OPENAI_API_KEY__` value writes the marker into model name or upstream URL; patched: all refused, no file, no marker in output; empty and seven levels pass |
| Compose probe | ok, run | literal: api gets the probe value, kong does not; `${EMBED_MODEL:-...}`: both do |
| Model guard (Decision 1) | correct for the new code | `fa_app`, `fa_eval` may read `embedding_generations` (0003); see N1, N2 |
| `' & '` replace (Decision 3) | correct | run above |
| Count 18 | correct | 16 collected today (10 functions + 6 cases) plus 2 new unparametrised tests |
| Unlisted red guards: `test_cassettes.py:82`, `test_leak_matrix.py:161`, `test_render.py:237` | ok | opened; lines and text match |
| N1: "Decision 1 closes every mixing row above on the read side" | wrong for one row | the old image after 0008 has no guard. Only the `alembic downgrade 0007` docstring rule covers it (already in the plan). `main.py` builds no `Retriever` today |
| N2: a test the guard empties but does not turn red | not stated in research.md | `test_retrieval_sql.py:159-162`: the extra generation 3 must get `model_id` `text-embedding-3-small`; with `voyage-4` the last assert passes through full text and no longer proves the dense leg follows the pointer. Add `assert not result.degraded` there |
| N3: `research/retriever.md` "a flat OR chain does not grow the stack" | false | run: OR cast works to 14,531 lexemes, `stack depth limit exceeded` at 14,625 (`max_stack_depth` 2MB); `plainto`/`websearch` alone take 39,999 nodes. 16,384 bytes give at most about 12,288 (run, ok), so the 16 KB cap of E2-T11/T16 keeps it unreachable. Note for that ticket or a `shortcut:` comment |
| N4: cache behaviour tests | missing from research.md's test table | the deleted `test_voyage_embed.py` pins per-batch write, failing cache and bad entry; port them as `research/embed-client.md` "Also port" says |
| N5: "httpx sends `gzip, deflate`" | true for `poetry.lock`, not this venv | a stray `zstandard` makes it `gzip, deflate, zstd`; assert `"gzip" in` the header, never equality |

## Missing

none
