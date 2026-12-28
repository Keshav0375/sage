---
key: "E1-T1"
title: "Spike S-V1: measure Voyage embed latency, dim and free tier"
type: "spike"
epic: "E1"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: []
arch_refs: ["deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations","deep-dive/11-tech-stack.md#112-data","decision-logs.md#adr-046"]
issue: {"repo":"Keshav0375/FinAdvisor","number":379,"id":7043459330,"node_id":"I_kwDOSfd6OM8AAAABo9KpAg","url":"https://github.com/Keshav0375/FinAdvisor/issues/379"}
branch: "feat/E1-T1-spike-voyage"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/460"
updated: "2026-12-24"
---
## Summary
A measured, committed result says whether `voyage-4` at dim 1024 meets the latency and free-tier needs of the walking skeleton.

## Description
Why: the default dim 1024 and the Voyage latency are UNCONFIRMED until spike S-V1 (05 5.14, 11.2: "`voyage-4` (S-V1 confirms latency and free tier)"). `chunks.embedding` is `halfvec(1024)` and the whole retrieval budget (12.2 stage 5, embed query) depends on it.

Build (a script, not product code; create the new `backend/scripts/spikes/` directory, the v2 `backend/scripts/` was deleted by E0-T16): `backend/scripts/spikes/s_v1_voyage.py`, which reads `VOYAGE_API_KEY` straight from the environment (`Settings` has no Voyage key until E1-T5) and, with a real key (demo-mode stand-in recorded as UNVERIFIED if no key exists), measures:
1. `voyage-4` embeddings with `input_type` `query` and `document`: returned dimension for the default and for `output_dimension=1024`; whether 1024 is accepted.
2. Query-embed latency over 50 single-text calls (p50, p95, ms) and a 64-text document batch latency.
3. The free-token allowance stated by the account/docs and the tokens needed to embed the S2 corpus (~2.5k chunks x 512 tokens max) plus 40 query embeds per eval run.
4. Whether `voyage-4` and the other voyage-4 family members return vectors of the same dim (one space, 05 5.14).

Pass threshold: dim 1024 accepted AND query-embed p95 <= 150 ms (the 12.2 stage-5 budget; read the exact number there and quote it in the result) AND the S2 corpus fits the free tier. Create `docs/spikes/` (deleted by E0-T16) and write the result to `docs/spikes/S-V1.md` (numbers, date, command, raw sample size) and append one addendum line to ADR-046 in `decision-logs.md` via the sage repo PR flow (a line `Addendum S-V1 (date): pass|fail, numbers`).

Fallback on fail (ARCH IS SILENT, ASSUMPTION): dim not 1024 -> change `EMBED_DIM` and the `halfvec(N)` size in E1-T2 before it merges; latency over threshold -> keep voyage-4, set `retrieval_degraded` FTS-only path as the budget guard (12.12); free tier too small -> embedding cache plus a smaller corpus subset. The result file names which one applies.

Create `backend/tests/spikes/test_spike_result_files.py` (new; E1-T12 adds its own test to the same file, whichever merges first creates it).

Out of scope: the embed client (E1-T5), any schema.

## Acceptance criteria
- [ ] `docs/spikes/S-V1.md` exists and contains, for each of the 4 measurements, a number or an explicit UNVERIFIED mark with reason; check: `pytest backend/tests/spikes/test_spike_result_files.py::test_s_v1_has_numbers_and_verdict` (parses the file for `p95`, `dim`, `PASS|FAIL`; fails before the file exists).
- [ ] The result states the pass threshold (p95 <= the 12.2 stage-5 value, dim 1024, free tier) and a verdict computed from the numbers (same test).
- [ ] An addendum line for S-V1 exists under ADR-046 in `decision-logs.md`: `grep -c "Addendum S-V1" decision-logs.md` returns 1.
- [ ] The result names which fallback applies on FAIL or states "none needed" on PASS (same parse test).
