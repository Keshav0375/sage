# E3 and E6 ticket check against arch v3.3 (2026-12-27)

| key | changed or "read, no change" | what changed |
|---|---|---|
| E3 epic.md | changed | input-too-long and general-error states; ADR-070; new exit criterion for edge and unreadable error bodies; arch_refs 6.1 and ADR-070; built-env proof is the E3-T6 specs run by hand; old re-plan block and trivy frontend scan removed |
| E3-T1 | changed | names the arch 16.2 "SPA build" row; api only through CloudFront; arch_refs: ADR-041 (Kong at the edge) replaced by ADR-070 and 16.2; dev Dockerfile, its trivy scan and criterion removed |
| E3-T2 | changed | relative `/v1` calls only, with a test; app client in the `edge` stack (E7-T10); 6.1 anchor; ADR-070; logout criterion |
| E3-T3 | changed | handles non-2xx bodies: 413 `INPUT_TOO_LONG`, 404 `NOT_FOUND` (no `request_id`), unreadable body; three criteria; 6.1 anchor |
| E3-T4 | read, no change | |
| E3-T5 | changed | copy for too-long and general error; Retry only when retryable; three criteria; 6.1 anchor; exact 8.7 disclaimer text, with a criterion |
| E3-T6 | changed | second mode run by hand (login and answer specs); `frontend-e2e` job updates the CI workflow test |
| E6 epic.md | changed | old re-plan block removed; release gate is E7-T16 |
| E6-T1 | changed | unsupported-quote class is offline report only, no runtime check (ADR-076); arch_refs 13.5 and ADR-076; no disclaimer exemption from `no_citation` |
| E6-T2 | changed | size cap: WAF rule and api limit (E2-T14) come first, not Kong; result `INPUT_TOO_LONG`; replaces the E2-T9 `guard_in` hook; `/v1/chat` integration criterion |
| E6-T3 | changed | years are checked; new failing test |
| E6-T4 | changed | depends_on |
| E6-T5 | changed | depends_on |
| E6-T6 | changed | sets in `eval/guards/`; runner `backend/src/eval/guards.py`; `guards` schema field rule; arch_refs 16.2; release gate is E7-T16; set counts in a criterion; depends_on |
| E6-T7 | changed | gate refusal cost $0.002 corrected to $0.001 (arch 12.2, 8.1); 06 6.1 routes listed, others TBD; depends_on |

## frontmatter changes
`arch_refs` and `updated`, plus depends_on (no title or size change):
- E6-T2: + E2-T9 (it replaces the hook of E2-T9)
- E6-T4: + E6-T1, E6-T2
- E6-T5: + E6-T2
- E6-T6: + E6-T2, E6-T3, E6-T4, E6-T5
- E6-T7: + E6-T2, E6-T3, E6-T4, E6-T5

## arch gaps
- ASSUMPTION: arch 06 6.1 gives no SPA text for 404 `NOT_FOUND`; E3-T5 shows the general error.
- ASSUMPTION: arch 16.2 names the folder `eval/guards/` but no runner path; E6-T6 puts it in `backend/src/eval/`.
- ASSUMPTION: E3-T6 by-hand mode uses `E2E_USERNAME` and `E2E_PASSWORD`; the arch does not say how a by-hand run signs in.
- Arch 12.5 item 3 says every number is checked. E6-T3 still excludes ordinals and Art./§/Section numbers (ASSUMPTION).
