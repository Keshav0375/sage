# Tickets fix C: arch lines, plan.md prose, small epic lines (2026-12-27)

Paths are under context/finadvisor/. `A/` = arch/deep-dive/. `T7` = epic/E7-infra-and-delivery/tickets/.

| id | files:lines after the edit | status |
|---|---|---|
| I1 (05 5.4) | A/05-data-model-and-storage.md:65 | FIXED |
| O4 | A/05-data-model-and-storage.md:49,67 (line 66, `fa_app`, already had it) | FIXED |
| I3 | A/05-data-model-and-storage.md:11-12 | FIXED |
| I7 (05-1 5.14) | A/05-1:83 | FIXED |
| I5 (05-1 5.15) | A/05-1:89 | FIXED |
| I1, I4, I5 (06 6.6) | A/06:125,135 (one line added, 149 lines) | FIXED |
| I6 (08 8.3) | A/08:96 | FIXED |
| I2 (08 8.3) | A/08:89-91 (also `gold/`, `athena-results/` on the worker row) | FIXED |
| O5 (08) | A/08:58 | FIXED |
| O5 (07) | A/07:90 | FIXED |
| O1 (14.8.2) | A/14:210 | FIXED |
| C10 | A/14:38 (two rows merged); A/16:23 names the same job | FIXED |
| 14.4.1, 14.6 | not changed: no contradiction with the tickets found | FIXED (nothing to do) |
| S12 = C5 | A/13:54 | FIXED |
| S11 = C7, C4, C6 | A/16:16,26,49,56,59 | FIXED |
| S10 = O6 | epic/plan.md:38,40,228 (prose only) | FIXED |
| S9 | epic/v2-ticket-map.md:57 | FIXED |
| E4-T3 bronze cache key | epic/E4-data-platform/tickets/E4-T3:23 (no criterion names the key) | FIXED |
| `bronze-cache/` wording | T7/E7-T3:24; T7/E7-T7:47 | FIXED |
| eval-probe grant | T7/E7-T7, item 2 | FIXED |

## Open points
1. Query embeddings are not written to `embeddings/`. FinAdvisor master 2f68949, read only: `backend/src/retrieval/retriever.py:105` calls `embed([query], "query")`; `backend/src/retrieval/embeddings.py:177-185` sends queries without the cache, only documents use it (`:233-247`). E2-T6 keeps this ("query path, not cached"). So the api needs no S3 write. No grant changed for it.
2. Same fact: the new `eval-probe` get and put on `embeddings/*` may not be needed, if eval-probe only runs queries. Added as ordered.
