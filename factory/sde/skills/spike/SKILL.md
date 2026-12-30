---
name: spike
description: How to run a FinAdvisor spike ticket so that it ends in a measured or marked verdict, a recorded fallback and a re-plan.
---

# Run a spike

A spike answers one unconfirmed question before the work that depends on it. No product code
(source: E2-T1 description, `context/finadvisor/arch/deep-dive/10-open-questions.md#101-phase-0-spikes`).

## Before

1. Copy from the ticket: each question, each threshold, the fallback for each, what it gates.
   Where ticket and arch give different thresholds, use the arch and record the conflict in the
   result file (as `docs/spikes/S-V1.md` does).
2. Fix the pass rule before measuring. Never change a threshold after seeing a number.
3. The fallbacks are already decided:
   `context/finadvisor/arch/architecture.md#6-risks-and-unconfirmed-spikes`. Do not invent one.
   Where it says TBD, choose from evidence and write it in `.epic/finadvisor/<epic folder>/decision.md`.

## Files

| What | Where |
|---|---|
| script and stubs | `backend/scripts/spikes/` |
| result | `docs/spikes/<id>.md` |
| script tests, result-file test | `backend/tests/spikes/`, `backend/tests/spikes/test_spike_result_files.py` |

The ticket's result shape wins (file name, sections, verdict rows). When it gives none, use the shape of `docs/spikes/S-V1.md` and `docs/spikes/S-C2.md`: `Date`, `Ticket`, a
`Threshold:` line, `Verdict: PASS` or `FAIL`, a `Fallback:` line (starts "none needed" only on
PASS), the exact command and sample size, then one `## Measurement N` section each with a
`Result:` line holding a number with its unit or `UNVERIFIED (<why>)`. Add a case to the
result-file test that checks these lines.

## Measuring

- A claim from docs is `UNVERIFIED (docs only)`: give URL, access date and the quoted sentence.
- A stub or local container proves behaviour (Kong pass-through, SQL, plugin loading), never
  provider latency or quality.
- No key or account (OpenAI, AWS): build the stub, run what it can prove, mark live numbers
  UNVERIFIED (source: `context/finadvisor/epic/plan.md`, section 1). An unmeasured threshold is
  not met: the verdict is FAIL and the fallback applies, as in S-V1.
- A paid live call: state the expected cost first in the result file, stay within the ticket's
  sample size. Keys are read from the environment and never printed or written.
- The script exits non-zero when it cannot measure; it never prints a made-up value.
- AWS writes and `terraform apply` are blocked for factory agents; a sandbox-account spike
  (E4-T1, E7-T1, E7-T2, E8-T1) ships its code and script, marked UNVERIFIED, with the manual run
  as a follow-up.

## After

- Each failed item: name the tickets it changes (`depends_on`, description text) in
  `follow-ups/`, with the fallback that now applies.
- The arch asks for an ADR addendum (`context/finadvisor/epic/plan.md`, section 2). The factory
  does not edit arch: write the addendum text as a follow-up.
- A merged spike sets `replan: true`, so the epic plan is made again; make the result file say
  plainly what later tickets must now do differently.
