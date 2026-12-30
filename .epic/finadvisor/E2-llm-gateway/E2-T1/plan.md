# E2-T1 plan

`R` = `research.md` (same folder), the design. `P` = `research/preserve-body-vault-plugin.md`, `Q` = `research/repo-and-arch.md`. `WT/` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T1/`. Where this plan and R differ, see Decisions below.

## Criteria

1. `run.sh` prints 14 PASS or FAIL lines, leaves no container, non-zero only if a check could not run -> integration, by hand: `WT/backend/scripts/spikes/s_k1/run.sh` with: exit 0; 14 lines match `^(PASS|FAIL) `; `docker ps -aq --filter label=fa.spike=s-k1` and `docker network ls -q --filter name=fa-s-k1` empty. Could-not-run paths, both in step 7: `S_K1_KONG_IMAGE=kong:does-not-exist` exits 2, and an unbound variable injected into the mutation copy exits 2; nothing left in either.
2. Note has 14 rows with result and fallback, and the addendum -> unit: `backend/tests/spikes/test_spike_result_files.py::test_s_k1_has_every_row`.
3. A FAIL row has its fallback and the addendum names it -> unit: the same test.
4. Six rate limit headers, two cache fields, `cache_write_tokens` print PASS or FAIL; missing prints FAIL -> integration: `run.sh` rows 9, 10, 11, proved by the mutation run (step 7). The unit test above requires the three rows by name.
5. `cd backend && poetry run ruff check . && poetry run pytest tests/spikes` passes -> that command.

## Edits (in order)

1. `WT/backend/tests/spikes/test_spike_result_files.py`: add `_check_s_k1(text: str) -> None` and `test_s_k1_has_every_row()`, under the module `pytestmark`. Assertions and the four bad copies: R "Tests", last paragraph. Question strings and parsing: Q "`test_s_k1_has_every_row`". **Take the fallback texts from R Decision R1, not from Q's table** (Q still has the ticket's "TBD"); exact literals under Decisions below. Guard each bad copy with `assert bad != text`. Red until step 8. (criteria 2, 3, 4)

2. `WT/backend/scripts/spikes/s_k1/plugins/kong/plugins/s-k1-hello/handler.lua`, `schema.lua` (new): full text in P section (c). (row 8)

3. `WT/backend/scripts/spikes/s_k1/stub_openai.py` (new): behaviour in R "stub_openai.py". Shape, which step 7 relies on:
   - `RATE_LIMIT_HEADERS: dict[str, str]`, six entries, one per line, trailing comma, distinct odd values.
   - `PROMPT_TOKENS`, `COMPLETION_TOKENS`, `CACHE_WRITE_STREAM`, `CACHE_WRITE_JSON`: four different numbers found nowhere else.
   - `chat_stream_events(body) -> list[str]`, `chat_reply(body) -> dict[str, Any]`, `embeddings_reply(body) -> dict[str, Any]`. `chat_reply` sets the value on its own line, ending exactly `= CACHE_WRITE_JSON`.
   - `class StubHandler(BaseHTTPRequestHandler)` (`@override` on `do_GET`, `do_POST`, `do_DELETE`, `log_message`), `main() -> None`.
   - One record per POST: `{method, path, headers (lower-case keys), body_b64, sent}`, `sent` = the `data:` payloads written, in order (row 4 compares against it). The gap is slept before each content event after the first.

4. `WT/backend/scripts/spikes/s_k1/kong.yml` (new): the yaml block of R "kong.yml", as it is. No comment in the file may contain `upstream_url:`, `max_request_body_size:` or `response_buffering:`, because `sed` deletes those lines for the defaults start.

5. `WT/backend/scripts/spikes/s_k1/run.sh` (new): the ten steps of R "run.sh"; the 14 rows, their checks and guards: R "The 14 questions". Also:
   - Find every file from `HERE="$(cd "$(dirname "$0")" && pwd)"`, never from the repo root (step 7 runs a copy).
   - Must run on `/bin/bash` 3.2 (no empty-array expansion under `set -u`).
   - Knob `S_K1_KONG_IMAGE` (default `kong:3.9.5`), inspected or pulled before any container is created.
   - Exit status comes from a completion flag, never from `$?`: on bash 3.2 an unbound variable under `set -u` reaches the EXIT trap with `$?` = 0. Set `COMPLETED=0` before `trap cleanup EXIT`; the last line of the script is exactly `COMPLETED=1`, reached only after the `main` checks returned 0 (step 7 edits that line). `cleanup` removes everything (each `|| true`), then `[ "$COMPLETED" = 1 ] && exit 0`, else `exit 2`: every other end is 2. Every name `cleanup` reads is set before the trap. `INT`/`TERM` traps `exit 2`.
   - Bash functions `cleanup`, `start_kong <config file> [docker run args]`. One checks file written with a quoted heredoc (`<<'PY'`) to `$TMP/checks.py`, run with `python3 -I` once per phase (`defaults`, `main`), `|| exit 2`. Rows are `row_01()` .. `row_14()` returning `(ok, detail_lines)`.
   - **A missing item is FAIL, never "could not run":** read stub bodies and replies through `dig(obj, *path)` (returns a `MISSING` sentinel on an absent key or index) and `as_json(bytes)` (returns `MISSING` on bad JSON); a missing header is `None`; a missing log line is a false assertion. No bare `body["..."]` in a check.
   - Expected values are literals in `checks.py`, not read from the stub file.
   - Row 1: N is the literal `ROW1_EVENTS = 4` in `checks.py` (the stub sends that many content events), never the number of lines received, so the threshold is 0.8 x 3 x 0.5 = 1.2 s.
   - Row 10: the sent body sets `prompt_cache_breakpoint` on its own line ending `# row10-breakpoint` (deleting the line leaves valid Python); the assertion is against the literal `{"mode": "explicit"}`, not against the sent object.
   - Row 7, defaults phase: also print the schema default, `docker exec "$KONG" grep -A4 max_request_body_size /usr/local/share/lua/5.1/kong/plugins/ai-proxy/schema.lua`.
   - Row 7, main phase: compare 1048576 by parsed message content (Kong re-encodes and adds `model`).
   - Row 7 `ok` needs both: the small-body guard (defaults phase: the 4096-byte body of the same shape got 200 and reached the stub; saved to the temp dir, read by `row_07()`; a missing saved value is FAIL) and the main-phase 1048576 body got 200 and reached the stub whole.
   - **Row 7 addition:** main phase, clear the stub records, POST a valid JSON body of exactly 1500000 bytes (`model` = `text-embedding-3-small`, padded `input`, Content-Length) to `/llm/embeddings`; print `  detail: preserve 1500000 bytes: status=<n> stub_received=<yes|no> (<bytes> bytes)`. It does not enter the row's `ok`.
   - Row 14: `ok` when all four cases match R's prediction; all four statuses, bodies and seen `model` values are detail lines either way.
   - Output: exactly 14 lines `PASS <question>` / `FAIL <question>` (strings from Q), details indented, and the image digest.

6. Run for real: `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh`, output saved to a scratchpad file. Fix harness bugs only. A FAIL caused by Kong is a result: do not loosen a check, do not tune the config to get PASS. Kong not starting: R Decision R6.

7. Prove FAIL and both could-not-run paths, on a copy outside the repo so nothing can be committed:
   ```bash
   M="<scratchpad>/s_k1-mut"; S="<WT>/backend/scripts/spikes/s_k1"; rm -rf "$M"; cp -R "$S" "$M"
   sed -i '' '/"x-ratelimit-reset-tokens":/d; /= CACHE_WRITE_JSON$/d' "$M/stub_openai.py"
   sed -i '' '/# row10-breakpoint$/d' "$M/run.sh"
   diff -r "$S" "$M"        # must show exactly 3 removed lines
   env -u OPENAI_API_KEY bash "$M/run.sh"; echo "exit $?"   # 0
   sed -i '' 's/^COMPLETED=1$/: "$S_K1_UNBOUND"; COMPLETED=1/' "$M/run.sh"
   env -u OPENAI_API_KEY bash "$M/run.sh"; echo "exit $?"   # 2, stderr says S_K1_UNBOUND: unbound variable
   docker ps -aq --filter label=fa.spike=s-k1; docker network ls -q --filter name=fa-s-k1   # both empty
   env -u OPENAI_API_KEY S_K1_KONG_IMAGE=kong:does-not-exist bash "$S/run.sh"; echo "exit $?"   # 2
   ```
   Expected: rows 9, 10, 11 print FAIL and name what is missing; the other 11 lines equal those of step 6; exit 0. If a row stays PASS, fix the check in `run.sh`. The unbound-variable run must exit 2; if it exits 0, fix `cleanup`. Then `rm -rf "$M"`; `git -C <WT> status --short` lists only the files of this plan. Put the three FAIL lines in the reply, for the PR text.

8. `WT/docs/spikes/S-K1.md` (new), written only after 6 and 7, from the output of step 6. Layout: R "docs/spikes/S-K1.md". Any later change to `run.sh`, the stub, `kong.yml` or the plugin means running 6 and 7 again first.
   - Each result starts with that row's printed PASS or FAIL, then the values from its detail lines. No bare `|` in a cell.
   - Row 7 holds the printed schema default, the observed edge, the status, the chat results over 1 MB, and the `preserve` 1500000 line.
   - Anything else, also in the addendum, only if `run.sh` printed it. No "from source" claims and no probe numbers.
   - Addendum: one line per FAIL (question and fallback), one per changed item that was printed (body limit on chat; what `preserve` did at 1500000 bytes; another `model` refused), or `model egress confirmed`. Never `confirmed` together with a FAIL.

9. Run the commands below; `test_s_k1_has_every_row` is green now.

## Also touched

Nothing: no settings, env file, compose, CI, dependency, top-level folder or pinned count. `run.sh` is not a pytest integration test, so `test_service_gate.py` does not change. `decision.md` already holds the row 8 and row 13 texts. Only existing file changed is the test module; `git grep test_spike_result_files` finds docstrings and notes only. E2-T2 and E2-T5 reuse the stub later.

## Commands to prove it

`W="python3 /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T1 --"` (written out below as `$W`; on `PENDING`, run the same command again)

```bash
$W env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh
$W bash -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run pytest tests/spikes && poetry run mypy src/'
$W make test-unit
$W bash scripts/check_no_litellm.sh
$W gitleaks dir backend/scripts/spikes/s_k1
$W gitleaks dir docs/spikes
```
Then the checks of criterion 1. Left to CI: `make test-integration`, `src.model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` (nothing they read changes).

## Out of scope

`kong/` product files (E2-T5), the Langfuse plugin (E2-T15), trace export, `key-auth` and `rate-limiting`, `up.sh` and `kong-live.yml` (E2-T2), the D4 fallback config (a FAIL is recorded and re-planned), arch edits (the executor pastes the addendum later).

## Decisions

- Design: R, decisions R1 to R8.
- Fallback cells (R1), with `D4` = `plain Kong service + request-transformer that adds the key (D4)`, no inner backticks in D4 based texts:
  - rows 1, 2, 3, 5, 12: D4
  - rows 4, 10, 11: D4 + `; if the field is still missing, price the call at its upper bound (D4)`
  - row 6: ``plain Kong service + `request-transformer` that adds the key``
  - row 7: `set 1 MB (arch ASSUMPTION); if 1 MB still fails, ` + D4
  - row 8: `the api reads usage itself and llm_ledger stays the spend truth; re-plan E2-T15`
  - row 9: ``the shed ladder runs on 429 and `retry-after` only (arch 12.15)``
  - row 13: D4 + `; the key is rendered into the config inside the Kong container at start`
  - row 14: `record only`
- The 1500000-byte embeddings post is added (task goal) because E2-T8 needs a measured answer; detail only.
- Differs from R "Findings": source-only findings stay out of the note (done-when: only what `run.sh` printed). So `upstream_path` ignored when `upstream_url` is set, which no check shows, is not an addendum item. The executor carries these as follow-ups with R's list: that one, the `model` not checked on `preserve` over the limit, `client_max_body_size` for an exact cap, `model.name` needed on embeddings, vault fails open, config as a file.
- Printing the schema default from the container is added so the note's "default" is printed, not quoted from source.
- Completion flag instead of `$?` in `cleanup` (plan-check, attempt 1): bash 3.2.57 reports 0 to the trap for a run that died on an unbound variable.
- One `checks.py` in the temp dir instead of two `python3 -I -` heredocs, so helpers exist once.
- Row 14 PASS or FAIL rule: R gives none, and criterion 1 needs one per row.
- Arch 10.1 also asks which plugins load unlicensed and for trace export; the ticket has no row for them (follow-up for E2-T5 and E2-T15).
