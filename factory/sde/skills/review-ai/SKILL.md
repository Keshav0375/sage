---
name: review-ai
description: How to review FinAdvisor model-call, retrieval, verifier, budget and eval changes, with evidence.
---

# Review: AI behaviour

Rules: `sde:code-ai`. Test tools: `sde:test-ai`. Arch:
`context/finadvisor/arch/deep-dive/12-ai-system.md#1213-done-checks`.

## Probes

| Check | How | Evidence |
|---|---|---|
| One way out | `git grep -nE 'api\.openai\.com\|anthropic\|voyage\|OPENAI_API_KEY' backend/src` | hit added by the diff |
| Verifier bypass | follow each path that yields text to the client, cache or resume stream (answer, degrade, cache hit, replay, error) | path that skips a check |
| Adversarial output | feed a stub: invented source, altered quote, extra number, wrong key order, cut JSON | released text that should not be |
| Refusal paths | no passages, low score, partial score, no score, `sufficient=false` | wrong event or reason |
| Retry and degrade | stub 429, 500, timeout before and after the first token | calls made, events, ledger rows |
| Money | each paid call has a reservation and a settle on success, error and disconnect | path that leaves a reservation or spends without one |
| Cache key | change each key field | two requests that share an entry wrongly |
| Injection | a passage that says to ignore instructions or reveal another tenant | effect on the answer |
| Prompt version | prompt file changed but `prompt_version` or cassettes not | the unchanged id |
| Model ids | in the worktree: `git grep -nE 'gpt-[0-9]\|text-embedding-' -- backend/src ':!backend/src/config.py'` (the test catches only `claude-*`) | an id added by the diff outside `config.py` and `prices.py` |
| Config | model ids, timeouts and limits from Settings, defaults equal to arch 12.10 | key and both values |
| Gate thresholds | rerank model or scale changed without refit | `rerank_model` in the thresholds file vs `RERANK_MODEL` |
| Eval honesty | thresholds lowered, items removed, judge grading its own model unchecked, inconclusive shown as win | diff line |

## Severity

blocker: unverified or cross-tenant text can reach a user or cache; a direct provider call; a
paid call with no budget bound. fix: a failure row of arch 12.12 handled differently; a case in
`sde:test-ai` for a changed path with no test.

## Evidence

The stub response or input, then what came out (events, ledger rows). Quote the arch sentence.
A claim about model quality needs an eval number with its set and size; without one, say
UNVERIFIED and do not fail on it.

## Not a finding

- Latency or quality that only a live run can show (S-L1, S-E1, E5 runs), when marked
  UNVERIFIED.
- A sentence dropped because the model's quote was wrong: that is the design.
- Fields the arch and ticket mark ASSUMPTION or TBD, when the code is consistent with itself.
- No semantic cache, classifier call, tool loop or agent: rejected on purpose.
- The demo gate set being synthetic before E5-T3.
- Old Voyage code that this ticket is not meant to replace (`sde:research-code`, known drift).
