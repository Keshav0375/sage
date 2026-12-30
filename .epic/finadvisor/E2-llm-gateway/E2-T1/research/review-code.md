verdict: PASS
sha: f532186022d24fe5104ce1415d6ed6242d384391

Paths are relative to the worktree. `S` = `/private/tmp/claude-501/s/498598513722/scratchpad/rev2-code`. Log lines are from `S/run.log` (exit 0) unless another file is named.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note (the note says more than the run shows) | docs/spikes/S-K1.md:57; run.sh:620-622 | "with another `model` it was passed on with Kong's key": for the large `preserve` body run.sh prints only status and model, not the key. The plan and "What closes the findings" point 5 ask that the note hold only what the run shows. | The statement is true: my copy printed `MUT-KEY large preserve other model: status=200 kong key at stub: True` (`S/mut.log`). The committed run does not show it. | Add `kong key at stub: yes/no` to that detail line (`dig(reply.rec, "headers", "authorization") == AUTH`), or delete "with Kong's key". |
| note | run.sh:347-348 | Row 2 also needs `top_k` to be removed, so a route that forwards the body unchanged prints FAIL although `response_format` is as sent. The ticket's check is only "holds the field unchanged". | `S/mut.log` MUT-A (plain route): values equal, order 8 of 8, row FAIL on the control only. No effect on today's verdict (the chat route removes `top_k`, and fails on order). | Only if row 2 is reused for another route: drop `dropped` from `ok`, keep the detail line. |
| note (old, open) | run.sh:371-397 | Row 4 does not assert that the stub split the usage line. | Today it does split: with the line buffer removed from the handler, the fallback routes log 0 lines for the cut case (`S/mut.log`). | none needed |
| note (old, open) | run.sh:398-418, :565-577 | No row asserts `usage` in the embeddings reply at the caller. | A lost embeddings `usage` would still print PASS. No note cell claims it. | follow-up for E2-T8 |

## Earlier findings

| item | state | evidence |
|---|---|---|
| 1 blocker, row 2 false PASS | closed | run.sh:173-178, :341, :348 compare nested key/value lists over 8 requests. Log: `FAIL `response_format` passes through`, `key order at the stub as sent: 0 of 8 requests`, `sufficient first: 2 of 8`. S-K1.md:16 and :54 say FAIL with D4; "all 14 checks PASS" is gone. |
| 2 fix, large `preserve` body with another model | closed | run.sh:620-622. Log: `preserve, model different, 1500000 bytes: status=200 stub model="text-embedding-3-large"`. S-K1.md:28, :57, :58 limit "refused" to bodies Kong can read. (Key claim: first note above.) |
| 3 fix, chat body edge and cap | closed | run.sh:440-460, :474. Log: 10241 and 10800 `one write: status 200 x5; headers first: status 400 x5`; 1310000 200, 1330000 400. S-K1.md:21 and :56 match. The "held in the buffer" reason is marked as read in source; `pdk/request.lua:719-738` in the 3.9.5 copy confirms it (size is tested only for a body file). |
| note: row 8 sends no split | closed | run.sh:503-515 runs both SPLITS. Log: one line each. With the line buffer removed row 8 still PASSes, which S-K1.md:22 states ("does not show that the plugin itself got the line in two pieces"); the fallback lines drop to `0 with it cut in two`, so S-K1.md:44 is a real measurement. |
| note: row 4 split not asserted | open | row 3 of the table |
| note: embeddings `usage` not asserted | open | row 4 of the table |
| note: HUP not trapped | closed | run.sh:31. SIGHUP while Kong ran: `HUP exit=2`, no container or network of that PID left. |

## Row 2 can print PASS and FAIL (copy in `S`, script `S/mutate.py`)

| case | result | detail |
|---|---|---|
| 8 requests and control on a plain route (no re-encoding) | FAIL | order 8 of 8, values equal, `top_k` not removed |
| 8 requests on the plain route, control on the chat route | PASS | order 8 of 8, values equal, `top_k` removed |
| `strict: true` changed to `false` inside Kong (`pre-function`), control on chat | FAIL | `values equal: no`, `keys that differ: response_format` |

## Note against my run

- All 14 result cells agree with the log: 13 PASS, row 2 FAIL for key order. Counts that are random per run differ (`sufficient` first 2 of 8, note 5 of 8).
- Rows 1, 7 and 14 and the fallback table: values agree; SSE times differ by 0.01 s at most. Image digest agrees.
- Addendum lines :52, :54, :55, :56, :58, :59 are shown by the log. Line :57 has the one unprinted claim above; :56 has the labelled source reason.

## Acceptance criteria

| criterion | evidence |
|---|---|
| 1. 14 PASS/FAIL lines, no container left, non-zero only if a check could not run | `S/run.log`: 14 lines, `exit=0` with one FAIL row; no container of my runs left; HUP gives 2 |
| 2. 14 rows with result and fallback, addendum | `tests/spikes/test_spike_result_files.py::test_s_k1_has_every_row` passes |
| 3. FAIL row has its fallback and the addendum names it | same test; S-K1.md:16 and :54 |
| 4. rows 9, 10, 11 print their own PASS/FAIL; a missing item is FAIL | log rows 9-11 PASS; the check code of these rows is unchanged since 0146b09, where the last review saw FAIL for dropped or changed items (not re-run by me) |
| 5. ruff and `pytest tests/spikes` | through `worktree.py run E2-T1`: `All checks passed!`, `17 passed` |

## Checked and fine

- Row 7 `ok` (small-body guard and 1048576 whole) -> log: 4096 and 1048576 both 200, whole.
- Row 14 `ok` (four small cases) -> log: 200, 400, 200, 400 as the cell says; the large case is detail only and the cell says "PASS for the small bodies".
- Row 8 -> one usage line per stream, `plugin [error] lines: 0`.
- Worktree -> `git status --short` empty at the end. Containers and the network `fa-s-k1-78272-*` seen at the end belong to another run; not touched.

## Not checked

- What OpenAI does -> no key; the upstream is a stub.
- `ruff format`, `mypy`, `make test-unit` -> not in done-when; the diff since 0146b09 changes no Python file.
- Missing image and Kong-cannot-start exit paths -> unchanged since the last review.
