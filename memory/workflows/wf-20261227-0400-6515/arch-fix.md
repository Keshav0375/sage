# Arch fix v3.3: result per finding (2026-12-27)

Independent check: [arch-recheck.md](arch-recheck.md) (researcher:skeptic abae71f2c786b3773; its verdict line and "Second check" are the present state).
Writers' notes: arch-fix-a.md (14-16), -b (06, 08-10), -c (other text, ADRs), -d (diagrams), -e (last round). `DL` = decision-logs.md. File:line of each new text is in arch-recheck.md section 1.

| Id | Files changed | Status |
|---|---|---|
| B1 | 06, 08, 09, 10, 12, 14, architecture.md | FIXED (last sentence, in architecture.md, in the last round) |
| B2 | 14, 16 | FIXED by the stacks of B3 |
| B3 | 04, 04-1, 08, 14, 16, DL, architecture.md, decision-v3.3 section 12 | FIXED |
| B4 | 14, 16 | FIXED |
| B5 | 15, 16, DL | FIXED; schema image rule added in the last round (N1) |
| B6 | 14, 15, 16, DL | FIXED |
| B7 | 08 | FIXED |
| B8 | 08, DL | FIXED |
| B9 | 14, 15, 08, DL | FIXED; path to read the ledger row added in the last round (N2) |
| B10 | 05, 08, 14, 16, DL | FIXED |
| B11 | 12 | FIXED |
| B12 | 09 | FIXED |
| M1 | 02, 06, 08, DL, architecture.md | FIXED |
| M2 | 14 | FIXED by B3 |
| M3 | DL | FIXED |
| M4 | 14 | FIXED |
| M5 | DL | FIXED |
| M6 | 04, 11 | FIXED |
| M7 | 06 | FIXED |
| M8 | diagram 03-3 | FIXED, rendered |
| M9 | 03, 04, 08, 14 | FIXED |
| M10 | 06, 08, 12, 14 | FIXED |
| M11 | 02 | FIXED |
| M12 | 13, 14, 15, DL | FIXED |
| M13 | 15 | FIXED (E8-T9 decides) |
| M14 | 08, 15, 16, DL | FIXED |
| M15 | 07 | FIXED |
| M16 | 14, 16 | FIXED |
| M17 | 16 | FIXED |
| M18 | 09, 16 | FIXED |
| M19 | 08, 16 | FIXED |
| M20 | 06 | FIXED |
| M21 | 06, 08, 12 | FIXED |
| M22 | 06 | FIXED |
| M23 | 04, 08 | FIXED |
| M24 | 09, 15 | FIXED |
| M25 | 14, 15 | FIXED (E8-T10 decides) |
| M26 | 14, 15 | FIXED (E7-T24 decides) |
| M27 | 16 | FIXED (ASSUMPTION; E7-T21 proves it) |
| M28 | 14, 15, 16 | FIXED (E7-T16 proves it) |
| M29 | 14, 16 | FIXED |
| M30 | 06, DL | FIXED |
| M31 | 14, 16 | FIXED in the last round |
| M32 | 04, 06, 08, 09, 12 | FIXED |

Rendered again and viewed by the writer, the coordinator and the skeptic: 03-3, 14-142, main-05 (three label defects gone), main-10, main-12, main-13.
Changed anchors: none.

## Details the decisions did not give (smallest choice, in the text as ASSUMPTION); the ticket step must carry them
1. `migrate` and `schema-check` stay on the image of the last migration in a rollback (M29 with B5): a small file `releases/<env>-schema.json` beside the manifest.
2. `deploy-demo` with `new` takes the run id of an image build, because the rollback test needs a bad image that no gate passed. The gate check is prod only.
3. Demo destroy: `core` last; `edge` runs in parallel with `app` and `jobs`, not in strict reverse order, to stay inside the 25 min cap.
4. The first prod `app` apply makes all three services, so the smoke check runs once, after it.
5. The demo `_deploy` smoke check uses the demo user of `80-smoke`; the tenant `smoke` is prod only.
6. New small job `smoke-ledger-check` (read only, `fa_app`) proves the ledger row, because RDS is private.
7. The cutover is a second `infra-prod` run with an input `cutover`.
8. `weekly-digest` runs as `plan-ro` plus `ecr:StartImageScan`.

## Open
- Skeptic MINOR 17: diagrams 14-142 and main-12 show a rollback on breaker or alarm, not also on a failed smoke check. Left out to keep them simple; the text has it.
- The path of `/readyz` in `80-smoke` (10.2; E7 decides). AWS and Terraform behaviour: not tested.
