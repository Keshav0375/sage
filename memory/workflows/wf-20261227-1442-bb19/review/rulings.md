# Boss rulings for the fix round (they win over the text in part-*.md)

General: apply every row of the reports (blocker, fix, nit) as its "exact text change" says, except the rows below and rows marked REJECTED. Line numbers can move: find the text. If the old text of a row does not exist any more, do not guess: list the row as "not applied" with the reason.
Do not edit `epic/plan.md`, `epic/README.md`, `ticket-renumber.md` (the boss regenerates the tables from the frontmatter). Do not rename files. Do not change `key`, `issue`, `status`. A new `depends_on` entry must have a lower number than the ticket itself.

## E3
1. **Blocker E3-T12 (mock login): no backend change. The http check in `backend/src/config.py` stays as it is.** Write in E3-T12, Compose: "`mock-login` uses `network_mode: \"service:api\"` (it shares the network of the `api` container) and listens on port 9100. So the api reaches it at `http://localhost:9100`, which `backend/src/config.py` allows, and no security check changes. The `api` service publishes `127.0.0.1:${MOCK_LOGIN_HOST_PORT:-9100}:9100`; nothing listens there without the profile." `COGNITO_JWKS_URL` in `local-auth.env` = `http://localhost:9100/.well-known/jwks.json` (path as the mock defines it), and `cognito.domain` of `config.json` = `http://localhost:9100`. Add a criterion: "Given profile `local-auth`, then the api starts with the unchanged URL check of `backend/src/config.py` and `COGNITO_JWKS_URL` has the host `localhost` (`tests/ci/test_frontend_container.py::test_local_auth_env`)." Change arch 17-frontend.md 17.13 to say the same in one or two sentences.
2. **Mock user:** apply the final row of part-E3.md (fixed firm ids and `seed-firm-<n>-user-<m>` in E4-T10, `MOCK_LOGIN_TENANT_ID` and `MOCK_LOGIN_SUB` in E3-T12 and E9-T1). Also apply the `llm_egress_ack` row to E4-T10. The rows of part-E3.md, part-E4-E6.md and this file for E4-T10 line 21 are applied together, once.
3. Source maps: the bootstrap bucket and the persist bucket are the same bucket (E7-T3 item 1). In E7-T13 write "`releases/spa/<git sha>-maps.zip` in the same bucket". The bucket is private.
4. E8-T3 saved query: use the text of part-E8.md (it has the criterion), not that of part-E3.md.
5. CORS of the mock login, `.int.test.tsx`, 204 routes, new `Idempotency-Key`, owner of `apiFetch`: apply as written.

## E7
1. E7-T12:31: decision (a): in the fallback mode the api static mount sends the headers of `security-headers.json`. Add one plan or unit test name for it.
2. E7-T4:26: apply as written, and mark "a classic protection has no import into a ruleset" as ASSUMPTION.
3. E7-T14:34 and :48: job `report-env`, with the merged sentence of the "Reviewer ruling" in part-E7b.md; `register`, `report-env`, `write-manifest` declare `environment: demo`.
4. arch 16.3: "E7-T23 proves `skip_destroy`": change the owner to E9-T5 for the live proof. arch 14.3 table, `ci-infra.yml` row: tickets `E7-T3, E7-T5`.
5. Rows for E7-T13 from part-E3.md (maps), part-E7b.md (`sha` input) and part-E8.md (guard text) are all to be applied.

## E8
1. E8-T25: option A (own file `k8s-kind.yml`, not a required check).
2. Rows in part-E8.md that change E9 files (E9-T3, E9-T7): apply them too.
3. E2-T2:45 (in part-E7a.md): the E2/E3 writer applies it.

## E4, E5, E6 (part-E4-E6.md)
1. **Licence classes (blocker E6-T7).** Two new classes, both ASSUMPTION: `synthetic` for the firm documents of E4-T10 ("Synthetic demo document, not a real firm document") and `sec_filing` for the fund filings of E4-T6 ("Public filing from SEC EDGAR, written by the fund, not by the SEC"). So `footer_for` knows six classes and strings. Do not use `us_gov` for S1. Change E6-T7 (text, count of strings, tests), E4-T10, E4-T6, the typed map `licence.ts` of E3-T9 (text and its test), and arch 08 8.8 (class list).
2. E4-T9 quarantine row: as written.
3. E5-T12 / E8-T5: as written; E8-T5 supplies the counter to `unit_budget_ok()` and gets `E5-T12` in `depends_on`.
4. All other rows as written.

## E9 (part-E9.md and part-moves.md)
1. Drills use `deploy-demo.yml` as written in the two blockers. In E9-T5 step 8 add: "Merge a small commit (for example the report of E9-T4) before step 2, so the `env-up` run of step 2 builds a newer `master` sha; its run id is the one of `manifest=new:<run id>`."
2. arch 14.5 row 1f (`deploy-backend.yml`, `deploy-frontend.yml`): make the inputs the same as in E7-T14, E7-T21 and E7-T22 (callers pass `env`, `manifest`, `scope`; `deploy-frontend.yml` also `frontend_sha`).
3. E9-T7 AC5: as written (laptop check plus the test).
4. E9-T7 step 9, Langfuse sync: keep `langfuse-sync.yml` by hand. **E8-T23 adds the trigger `workflow_dispatch`** (sync, `prod` approval) and its test checks the triggers.
5. E9-T11 AC6: a bad frontend is not deployed live. AC6 = the frontend changes to another sha and back by hand (live), and the automatic rollback after a failed smoke check is proved by `tests/infra/test_deploy.py::test_rollback_at_spa`. The bad backend run is made as in E9-T5 step 1.
6. E9-T10: a separate PR 1b (`load_step=L2`), after the L1 test of step 3, then `infra-prod` if the core sizes change and `deploy-prod -f manifest=current -f scope=backend`; PR 2 reverts both.
7. D1: move the sentence to the CI list of the E8 epic (proof: E2-T13 tests). D2, D3, D4, D5 (this text wins over the similar row in part-E8.md), D6, D7, D8, D9, D11: as written. AC23 of E9-T7 is one criterion: use the text of part-E8.md. D10: change `moves.md`. D12: E2 writer.
8. New `depends_on` keys of E9-T1, T4, T7: apply. E9-T1 also needs the ruling "E3, 2" above.

## Who edits what
- **Group A:** all files of E2, E3, E4, E5, E6; arch `17-frontend.md` 17.13; arch 08 8.8. Input: part-E2.md, part-E3.md, part-E4-E6.md, and the rows for E2 to E6 files in the other reports.
- **Group B:** all files of E7, E8, E9; `moves.md`; arch 14, 16. Input: part-E7a.md, part-E7b.md, part-E8.md, part-E9.md, part-moves.md, and the rows for E7 to E9 files in part-E2.md, part-E3.md, part-E4-E6.md.

# Update 19:25 (this section wins over all text above)
part-E4-E6.md, part-E9.md and part-moves.md now each have a section "## Rulings" (checked by a second checker). **That section replaces the table rows on the same subject.** With these boss decisions:
1. Licence classes: use the names, strings and file list of the "Rulings" section (also E4-T2, T4, T5: literal class values). Group A.
2. Mock user: part-E3.md row (fixed ids, `MOCK_LOGIN_*`) wins over "Point the `local-auth` user ..." of part-E9.md. Do apply from that row: `E2E_QUESTION` in E3-T13 (group A) and set it in E9-T1 step 4 (group B). Seed command name `python -m src.seed` (ASSUMPTION): E4-T10 (A), E9-T1 (B).
3. **D1 stays live:** E9-T3 step 7b and AC14 as in the "Rulings" section of part-moves.md; D2 with the read point of step 7b; D4 with the new text. The E8 epic text then names E9-T3 AC14 and AC13. This replaces "D1: move the sentence to the CI list". Group B.
4. E9-T5, T6, T7 AC5, T10, T11: the "Rulings" text of part-E9.md. For E9-T5 the newer build comes from the extra `env-up` run with `<d4>` as written there; this replaces "Merge a small commit ..." in E9.1 above.
5. "Live run" pointers with no E9 criterion: as in the last row of part-E9.md (E2, E3, E4, E6 files: group A; E7-T5: group B).
6. arch 14.5 row 1f: as in part-E9.md. Group B.
7. E8-T23 item 4: the text of part-E9.md. Group B.
