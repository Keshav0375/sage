# Tickets fix: all findings, merged (2026-12-27)

Line numbers are current. First lines that match; a long list is cut at 3 per pattern. `En-Tm` = that ticket file; `Ann` = context/finadvisor/arch/deep-dive/nn-*.md (A051 = 05-1); `plan` = epic/plan.md; `map` = epic/v2-ticket-map.md.
Sources: tickets-fix-a.md, -b.md, -c.md, tickets-recheck-e7.md, -e8.md. The id list matches tickets-check.md: none missing, none extra (I13=C2, I15=C3, S1=I9, O6=S10, C5=S12, C7=S11 are merged duplicates there).

## Findings of tickets-check.md (45)

| id | files:lines | status |
|---|---|---|
| I1 | E7-T6:26; E7-T9:29,47,54; A05:65; A06:125 | FIXED |
| O1 | E8-T23:22,23,27; A14:210 | FIXED |
| O2 | E8-T19:24,40 | FIXED |
| I2 | E7-T3:28; E7-T7:44,57; A08:91 | FIXED |
| I3 | E7-T6:27; E7-T7:40; E4-T9:26,41; A05:11; A04:72 | FIXED |
| I4 | E7-T6:33,35,45; E7-T9:23,39; E7-T11:24; E7-T13:25; E7-T21:32; A06:135 | FIXED |
| I5 | E7-T23:22,45; E7-T24:26,34; E8-T13:21,22,23; A051:89; A06:125 | FIXED |
| I6 | E7-T3:29,42; A08:96 | FIXED |
| I7 | E7-T15:22; E7-T24:40; A051:83 | FIXED |
| I8 | E7-T12:23,39; E4-T9:26,41 | FIXED |
| I9 | E7-T7:59; E7-T11:54; E7-T9:54,69 | FIXED |
| I10 | E7-T7:57 | FIXED |
| C2 | E7-T14:23 | FIXED |
| C3 | E7-T21:26,48 | FIXED |
| C1 | E7-T3:34,35,41; E4-T9:29,41,44; E8-T25:30,47 | FIXED |
| O3 | E8-T13:23 | FIXED |
| O4 | E8-T5:22,42; A05:49,66,67 | FIXED |
| O5 | E8-T25:23,25,46; E2-T2:24; A07:90; A08:58 | FIXED |
| S2 | E7-T18:8 | FIXED |
| S3 | E7-T12:8 | FIXED |
| S4 | E7-T19:8 | FIXED |
| S5 | E8-T10:8 | FIXED |
| S6 | E8-T10:6 | FIXED |
| S7 | E8-T12:29 | FIXED |
| S8 | E7-T13:31 | FIXED |
| S9 | E7-T8:38; map:57 | FIXED |
| S10 | plan:38,40,228 | FIXED |
| S11 | A16:16,26,49,59 | FIXED |
| S12 | A13:54 | FIXED |
| I11 | E7-T11:24; E7-T24:26 | FIXED |
| I12 | E7-T9:35,67 | FIXED |
| I14 | E7-T3:32 | FIXED |
| I16 | E7-T9:19 | FIXED |
| I17 | E7-T13:36 | FIXED |
| O7 | E8-T13:22,33 | FIXED |
| O8 | E8-T20:28,40 | FIXED |
| O9 | E8-T22:26,38 | FIXED |
| O10 | E8-T23:23,28,40; E8-T9:27,28 | FIXED |
| O11 | E8-T3:22,33; E8-T15:33,46; E8-T16:44,54 | FIXED |
| O12 | E8-T25:28,43 | FIXED |
| C4 | A16:56 | FIXED |
| C6 | A16:16 | FIXED |
| C8 | E5-T13:24,36; E7-T21:49 | FIXED |
| C9 | E8-T12:46 | FIXED |
| C10 | A14:38; A16:23 | FIXED |

## Recheck round 1 (24)

| id | files:lines | status |
|---|---|---|
| E7-N1 | E7-T21:32; A06:135 | FIXED |
| E7-N2 | E7-T21:32 | FIXED |
| E7-N3 | E2-T2:24 | FIXED |
| E7-N4 | E7-T9:54 | FIXED |
| E7-N5 | E7-T6:26,35 | FIXED |
| E7-N6 | E7-T7:46; A08:91; E8-T13:22,32 | FIXED (grant removed; PERSIST_BUCKET stays in its env) |
| E7-N7 | E7-T24:8,26; E7-T23:8 | FIXED |
| E7-N8 | E7-T13:36; E7-T16:31 | FIXED |
| E7-N9 | E7-T3:34; E7-T18:37,45,46 | FIXED |
| E7-N10 | E7-T22:31 | FIXED |
| E7-N11 | E4-T3:23; E7-T21:26 | FIXED |
| E8-N1 | E8-T13:22 | FIXED |
| E8-N2 | E8-T20:28,40; E8-T21:23 | FIXED |
| E8-N3 | E8-T23:29,45 | FIXED |
| E8-N4 | E8-T25:25 | FIXED |
| E8-M1 | E8-T13:23 | FIXED |
| E8-M2 | A16:26 | FIXED |
| E8-M3 | A04:72 | FIXED |
| E8-M4 | A08:103 | FIXED |
| E8-M5 | E8-T23:24 | FIXED |
| E8-M6 | E8-T25:23 | FIXED |
| E8-M7 | E8-T12:32,33 | FIXED (prod; E8-T14 state criterion agrees) |
| E8-M8 | E8-T13:8 | FIXED |
| E8-M9 | E8-T13:31 | FIXED (no ephemeral; criterion checks planned_values, resource_changes and state) |

## Recheck round 2

| id | files:lines | status |
|---|---|---|
| E8-N3 (second fix) | E8-T23:29,45; E8-T12:32 | FIXED |
| E7-R1 | E7-T21:32 | FIXED |
| E7-R2 | E7-T21:32 | FIXED |
