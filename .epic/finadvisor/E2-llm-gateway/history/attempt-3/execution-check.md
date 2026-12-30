verdict: PASS

Checked `execution.md` (attempt 2), 2026-12-30. P = execution.md, F = follow-ups/E2-T1-chat-routes.md.
Scripts: `python3 -I /private/tmp/claude-501/s/498598513722/scratchpad/chk2.py` and `/private/tmp/claude-501/s/498598513722/scratchpad/chk3.py`.

| check | result | evidence (file:line or command) |
|---|---|---|
| json block parses, one fence | ok | chk2: `fences 1` |
| open tickets once each in `order` and `tickets` | ok | chk2: 15 open (E2-T1, E2-T3 done); order 15/15 unique; ticket keys 15/15 unique; sets equal |
| no cycle | ok | chk2: `no cycle` |
| no ticket-file or epico edge lost, none added | ok | chk2: `lost {}`, `added {}`, `epico lost []` |
| `not_together_with` symmetric; table matches json | ok | chk2: `asym []`, 19 pairs in both |
| `not_together_with` justified | ok | pairs are identical to attempt-2 and match epico.md "Same-file conflicts" plus T5-T10's test file; D13 adds no file outside E2-T5's own |
| spikes before what they change | ok | E2-T2 is an ancestor of T5, T6, T8, T9, T12; E2-T1 is merged (origin/master 71110ce) |
| conflicts not missed | ok | chk3 lists pairs that can run together. Shared names: T4-T5 test files are edited by T5 only (T4 ticket:39); T9-T15 `transport.py` is only called by T9 (ticket:26), compose blocks differ; the others are small separate edits (epico.md "May run together") |
| E2-T2 beside running E2-T10 | ok | E2-T10 worktree `git diff --stat origin/master...HEAD`: 31 files, none under `scripts/spikes`, `tests/spikes`, `docs/spikes` |
| order | ok | T2 (only open spike) first, then T10 and the chain through T5 |
| diff against attempt-2 is D13 only | ok | `diff history/attempt-2/execution.md execution.md`: line 65 (names D13), two E2-T5 lines after 77, one Decisions line after 102. chk2: json block identical |
| D13: T5 sends and tests gzip on embeddings | ok | P:78; F:31-32 |
| D13: T5 cap lets a full T8 batch through | ok | P:79; E2-T8 ticket:38 `EMBED_BATCH_SIZE=64` |
| D13: ADR-054 addendum has an owner and is named open | ok | P:105; heading exists at origin/master `docs/spikes/S-K1.md:55`; not yet in arch `decision-logs.md` (grep) |
| F: route table, aux and offline, `ai-proxy` tests | ok | P "E2-T5" list; arch 6.5:96-102 is overridden for chat by D11 |
| F: size cap on embeddings and chat without `max_request_body_size` | ok | P "E2-T5": real cap on every `/llm` route |
| F: kong-live.yml on the chosen route (T2) | ok | P "E2-T2" |
| F: T6 sends the model | ok | P "E2-T6" |
| F: T15 keeps the tail buffer | ok | P "E2-T15" |
| F: ADR addendum | ok | P:105 |
| F: `preserve` needs both body settings and a cap | ok | E2-T5 ticket:86 (1 MB, 1m buffer) plus P cap |
| F: compression on chat and on usage | ok | P "E2-T5" (identity test), "E2-T15" (gzip stub) |
| F: gzip on T5 and T8 | ok | P:78 and P "E2-T8" |
| F: exact path, headers only, clear-text key | ok | P "E2-T5" list |

## Fix
None.
