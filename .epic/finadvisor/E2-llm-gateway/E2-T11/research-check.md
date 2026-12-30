verdict: PASS

E2-T11 research check 3 (third check). Base: worktree `context/.runtime/sde/worktrees/E2-T11` at `c6484e5` (clean). Criterion N = ticket line 109+N. Paths without a root are relative to `backend/`. F3, the only failure of check 2, is answered.

## F3, points (a) to (d)

| Point | Result | Ticket line that proves it |
|---|---|---|
| (a) `check_input(text, request_as_of)` | ok | E6-T2 line 17 and line 25 heading `check_input(text, request_as_of)`; research "Hooks and seams" signature and "Turn" step 4 `check_input(redacted, request.as_of)` |
| (b) `text` optional, `error`, `refusal` | ok | E6-T2 line 25 (a), (b) build `GuardResult(error=...)` and line 40 `test_fail_closed` "no text is returned"; line 25 (c) `refusal POLICY`. `text: str \| None = None` allows all three; `text` None with neither counts as `GUARD_ERROR` |
| (c) resolved `as_of` passed on | ok | E6-T2 line 25 (d) (question date, else request, else DB date; "passed on"). `GuardResult.as_of`, else DB `current_date`; the default hook gives body value else DB date, which is T11 line 61 |
| (d) `VerifyResult` keeps `citations`; conflict recorded | ok | E6-T1 line 23 "(ok, reason ..., citations kept)"; line 41 `unknown_source`. The pipeline sends one `citation` per kept item; `ok` with none kept fails, so T11 line 110 `citation+` holds. Decision 26 names arch 12.1 `check_input(text)` (`12-ai-system.md:13`) and takes the E6-T2 shape |

## What the edits touch

| Claim or check | Result | Evidence |
|---|---|---|
| New "Event order" row (floor set, no score) | ok | T11 lines 64, 79 (`reranking` `failed`), 86 (`retrieval_degraded`), 126 (below: `refusal NO_FIRM_DOCUMENTATION`; at or above: answers, degraded, no cache). Floor unset or no query vector stays on the "passages only" row |
| Default verify hook can be built | ok | `CitationEvent.source` and `GatewayPassage.label` exist (`llm_gateway/types.py`); parser keeps only sent labels (`parser.py`, `usable`), matching Decision 12 |
| `as_of` elsewhere in research.md | agrees | criterion 9 row, step 4, `make_verifier(principal, as_of)`, hook defaults |
| Grep `check_input`, `verify_sentence`, `GuardResult`, `VerifyResult`, `as_of` | no contradiction | "Arch rules" quotes 12.1 correctly; Decision 26 records the difference |
| "Files to change" first paragraph | ok | `src/errors.py` exists and is now named (closes a check 2 note) |

## F1, F2, F4 and criteria (kept from check 2, not run again)

| Check | Result | Evidence |
|---|---|---|
| F1 order, Decision 1 | holds | 12 rows of check 2 compared with the steps table and ticket lines, E3-T7, E3-T8; the 13th row is judged above |
| F2 cache hit | ok | `passages` = `len(hit.chunk_ids)`; `verifying` runs; line 84 |
| F4 root lock | ok | root `poetry.lock:563-564`, `:610`, `:2063` |
| 29 criteria, carried items, D7, D8 | all have design and test | "Criteria" and "Carried items" tables |
| Slices: no file twice, no import of a later slice | ok | slices 1-7 |
| Cited code, broken tests, callers, guards | ok | check 1 and 2 |
| History SQL, one-writer queue, integration suite on fastapi 0.168.1 (130 passed), `APIRoute` with `EventSourceResponse` | work | run in check 1 |
| Decisions against ticket, arch, E3-T7, E2-T12, E2-T13, E2-T17 | no conflict | check 2; its one exception (hook shapes) is answered |

## Notes (for the planner, not findings)

- The default `verify_sentence` must return the given citations in `VerifyResult.citations` when `ok`; the `()` default would fail every sentence.
- A guard `refusal` still needs `meta.as_of`: use `guard.as_of`, else DB `current_date` (read T2 before `meta`). The text states the fallback only for the non-refusal path.
- "E6-T1 and E6-T2 then change only `make_verifier` and `check_input`" is about the hooks only. The research's own follow-up says E6-T1 must also add the passage version to the cache entry.
- E6-T2 names a `request_max_bytes` setting (08, `08-security-and-privacy.md:195`); config has none today and the route uses the literal 16,384. E6-T2 or E2-T16 can bind them.
- Decision 10 (a stage that never ran sends `skipped` with no `start`) reads ticket line 73 by its "really starts" sentence; the acceptance check should know it.

## Missing

Nothing.
