# plan-git-check (2026-12-14)

## Part A - 24 done tickets vs origin/main (fetched)
Result: 24 CONFIRMED, 0 NOT-CONFIRMED. Each ticket's pr has a 'Merge pull request #N' commit on origin/main and its issue is CLOSED. No commit message names the bare key as a prefix except some 'E0-T1/E0-T12/E0-T15/E2-T1/E2-T10/E11-T1/E11-T2/E12-T*: ...' commits; PR branch names always carry the key. Spikes (E0-T1, E2-T1, E2-T2, E2-T10, E11-T1..T3, E12-T1..T3) merged real artifacts (docs/spikes, scripts, ADR, fixtures), several marked demo-mode / UNVERIFIED-pending-K1/K2.

| Key | Issue | PR | Merge commit on origin/main | Verdict |
|---|---|---|---|---|
| E0-T1 | #2 | 344 | 591e52a | CONFIRMED |
| E0-T2 | #3 | 331 | 0b348ad | CONFIRMED |
| E0-T3 | #4 | 330 | 0a3ce10 | CONFIRMED |
| E0-T4 | #5 | 333 | 5a3574c | CONFIRMED |
| E0-T5 | #6 | 337 | cd88a17 | CONFIRMED |
| E0-T6 | #7 | 332 | bde5eb1 | CONFIRMED |
| E0-T7 | #8 | 335 | 6b43b50 | CONFIRMED |
| E0-T9 | #10 | 336 | 3fabd06 | CONFIRMED |
| E0-T10 | #11 | 334 | 8475421 | CONFIRMED |
| E0-T11 | #12 | 338 | 50b3664 | CONFIRMED |
| E0-T12 | #13 | 345 | ae5d9a0 | CONFIRMED |
| E0-T15 | #118 | 353 | f3a4ede | CONFIRMED |
| E2-T1 | #39 | 343 | d79f77c | CONFIRMED (spike, PASS) |
| E2-T2 | #40 | 350 | 6e8c217 | CONFIRMED (spike, provisional, mock) |
| E2-T3 | #41 | 339 | c1884a5 | CONFIRMED |
| E2-T4 | #42 | 342 | 551fb9d | CONFIRMED |
| E2-T10 | #48 | 349 | b90746f | CONFIRMED (spike, PASS, synthetic fixture) |
| E8-T1 | #190 | 341 | 75ef987 | CONFIRMED |
| E11-T1 | #258 | 348 | 697d9ce | CONFIRMED (spike, demo mode) |
| E11-T2 | #269 | 347 | 7615d67 | CONFIRMED (spike) |
| E11-T3 | #279 | 340 | 368fb98 | CONFIRMED (spike) |
| E12-T1 | #286 | 346 | 0cf1401 | CONFIRMED (spike, UNVERIFIED-pending-K1) |
| E12-T2 | #297 | 351 | 3ee3e68 | CONFIRMED (spike) |
| E12-T3 | #307 | 352 | 9714457 | CONFIRMED (spike, UNVERIFIED-pending-K2) |

## Part B - in-flight branches
No remote branches and no open PRs exist for any of the four; each is a local branch with a worktree under /Users/keshav/Projects/sage/context/.runtime/worktrees/finadvisor/<KEY>. No `origin/` copies (fetch --prune).

| Key | Local branch | Last commit | Behind / ahead origin/main |
|---|---|---|---|
| E0-T8 | refactor/E0-T8-replace-langfuse-v2-tracing-with-an-sdk | 14077a9 2026-11-27 01:55 "E0-T8: Replace Langfuse v2 tracing with an SDK 5.x wrapper" | behind 5, ahead 1 |
| E0-T13 | chore/E0-T13-rewrite-ci-lockfile-installs-service-con | 91558da 2026-11-27 01:53 "Merge remote-tracking branch 'origin/main' into ..." | behind 0, ahead 2 |
| E2-T5 | feat/E2-T5-fa-gateway-cloud-run-service-with-kong | 9714457 2026-11-27 01:45 (= old main tip, no own commits) | behind 5, ahead 0 |
| E9-T1 | feat/E9-T1-structured-json-logging-with-redaction | cc639d1 2026-11-21 18:58 "E9-T1: address review 2" | behind 55, ahead 3 |

Builder state: /Users/keshav/Projects/sage/context/.runtime/builder/finadvisor/<KEY>/ (claim.json, branch.md, plan.md, edit.md, reviews, log.jsonl). E2-T5 has only branch/context/plan (no edit). E0-T8 has edit.md but no tests/reviews. E0-T13 has edit, 3 reviews, arch-check, security (checks incomplete). 
E9-T1 block reason: round 3 reviews PASS but arch-check = ARCH-GAP (new knob LOG_MAX_FIELD_CHARS, default 4096, has no row in deep-dive 06 section 6.6 config); round-3 tests run died with exit 127 (venv/poetry missing in a vanished scratchpad). Code itself is fine.

## Part C - critical path (script: /private/tmp/claude-501/s/605755496091/scratchpad/plancp.py; `python3 -I plancp.py --selftest` passes)
Weights S=0.5 M=1 L=2; edges = depends_on; longest weighted chain; skips /_v2/ and /_superseded/ unless --include-v2.

```
tickets: 315
by status: {'done': 24, 'in_progress': 3, 'todo': 287, 'blocked': 1}
missing dependency targets (0):
cycles (0):
critical path total: 27.0 days, 31 tickets
  E0-T3 -> E0-T4 -> E0-T5 -> E0-T11 -> E0-T12 -> E0-T13 -> E0-T14 -> E1-T3 -> E1-T4 -> E1-T6 -> E1-T23 -> E1-T11 -> E1-T21 -> E3-T2 -> E3-T4 -> E3-T5 -> E3-T6 -> E3-T7 -> E3-T9 -> E4-T10 -> E4-T18 -> E4-T19 -> E13-T7 -> E8-T4 -> E8-T5 -> E8-T6 -> E8-T9 -> E8-T10 -> E8-T11 -> E8-T12 -> E8-T16
critical path remaining: 23.0 days, 31 tickets
  E0-T3 -> E0-T4 -> E0-T5 -> E0-T11 -> E0-T12 -> E0-T13 -> E0-T14 -> E1-T3 -> E1-T4 -> E1-T6 -> E1-T23 -> E1-T11 -> E1-T21 -> E3-T2 -> E3-T4 -> E3-T5 -> E3-T6 -> E3-T7 -> E3-T9 -> E4-T10 -> E4-T18 -> E4-T19 -> E13-T7 -> E8-T4 -> E8-T5 -> E8-T6 -> E8-T9 -> E8-T10 -> E8-T11 -> E8-T12 -> E8-T16
```
