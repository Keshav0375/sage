# Fix list for the E2 to E6 tickets, final round (input for the writer and the checker)
Paths: W = memory/workflows/wf-20261227-0400-6515, E = context/finadvisor/epic, dd = context/finadvisor/arch/deep-dive.
W/rules.md "fourth set" is binding and wins over arch text that is not updated yet. The boss edits arch/ himself.

## A. Fourth set (also any other E2-E6 ticket that a grep shows is touched)
- E2-T4: accepted http hosts for `KONG_LLM_BASE_URL`: `localhost`, `kong`, `kind` service names, `internal-*.elb.amazonaws.com`; every other host needs https; criterion with accept and reject cases.
- E4-T8: a migration adds `decision` (`release` or `reject`), `decided_by`, `decided_at` to `quarantine_items`, all empty until an operator decides; criterion. No UI. The operator action is out of scope here; E6-T5 owns it.
- E4-T9: owns `terraform/core/warehouse.tf` (Glue database, Athena workgroup); E7-T6 keeps the file.
- E4-T10: `seed` makes tenants and users only; the `ingest` job loads the firm documents with `--source firms`; E7-T11 runs it in `50-ingest-index`, after `seed`. Drop ASSUMPTION marks that are now decided.
- E5-T10: remove the C4 (DE/FR) run, its fixture and criterion; out of scope says its trigger is the first DE or FR document. C1 "miss" for a tenant: recall@6 of the index against an exact scan below 0.95, or retrieval p95 above its latency budget (both ASSUMPTION). Do NOT split: group the criteria under "Part 1: ladder" and "Part 2: C1, C3 and C5 checks (becomes the next ticket)". Fix E5 epic.md if it names a C4 run.
- Image build context: repository root with `-f backend/Dockerfile` and a `.dockerignore`; `prompts/`, `warehouse/dbt/` and `eval/judge-status.json` go into `fa-api`. The FIRST open ticket in number order (E2, E3, E4, E5, E6) that needs one of these folders in the image makes the change, with compose, CI build and `trivy` together, and a criterion. Find it with grep. Later tickets (for example E4-T9, E5-T9, E5-T12, E6-T7) only add their folder and refer to that ticket. Check depends_on.

## B. Checker findings (quoted text is the fix)
1. E6-T1: "Replace the E2-T9 default hook with this `verify_sentence` in `chat_pipeline`."; depends_on ["E2-T4","E2-T9"]; criterion "Given `POST /v1/chat` whose model quote is not in the chunk, then that text is in no `delta` (`backend/tests/integration/test_chat_verify.py::test_bad_quote_dropped`)."
2. E6-T2: "`as_of` resolve: date parsed from the question, else the request `as_of`, else DB `current_date`."; criterion "`test_chat_guard_in.py::test_as_of_order` covers the three cases." (dd/06:144)
3. E6-T2: "`llm_gateway` renders passages with `spotlight()`."; criterion "Given a passage holding a fake `[S2]` label, then the captured Kong request has it escaped inside its own block (`test_chat_guard_in.py::test_request_spotlighted`)."
4. E6-T2: criterion "Given a question with an email, then the embed and answer requests and the cache key hold the placeholder, not the email (`test_chat_guard_in.py::test_redacted_downstream`)." Replace the text that says `STANDING_DISCLAIMER` is consumed: `static_policy_v1.md` holds exactly the standing disclaimer of dd/08 section 8.7 (copy it), and a test asserts it.
5. E6-T4: criterion "Given a verified sentence with an email, then `verify_sentence` returns `pii_out` (`test_pii_out.py::test_verify_sentence_drops`)."
6. E6-T5: "E4-T8 provides the table with `decision`, `decided_by`, `decided_at` and the `quarantine/` prefix. This ticket adds `release_quarantined` and `reject_quarantined(version_id, operator)`, which fill them." Drop "operator release/reject (E4-T8)" from Out of scope; criterion `test_ingest_quarantine.py::test_release_and_reject_recorded`; depends_on includes E4-T8.
7. E6-T7: "`chat_pipeline` calls `footer_for` for each cited `licence_class` before release; on a raise the sentence is dropped (ASSUMPTION)."; criterion `test_chat_footers.py::test_unknown_class_not_released` through `POST /v1/chat`; a depends_on path to E2-T9 exists.
8. E6-T7: "`admin` (user and tier administration, no answer tools)"; delete "and `admin` cannot call the answer endpoint" (dd/06:14: `POST /v1/chat` has the role `any`).
9. E3-T6: live-env tests in CI are out of scope, the by-hand mode is in scope; criterion "Given `E2E_BASE_URL`, then `npx playwright test --list` shows only `login.spec.ts` and `answer.spec.ts` and no stub starts."
10. E3-T1: the package name is `eventsource-parser`.

## C. Output file W/tickets-e2-e6.md
- One table `| key | changed or "read, no change" | what changed |` for all 50 tickets and 5 epic.md, merged from W/rows-e2.md, W/rows-e3-e6.md, W/rows-e4-e5.md and this round.
- `## frontmatter changes`: every title, size and depends_on change against git HEAD (`git diff -U0 HEAD` on the five epic folders).
- `## open`: only gaps that the fourth set did not decide.

## Rules
Say what to build now: no "was", no history. Keep keys, file names, issue, status and order. A test or command can check each criterion. Dependencies only on earlier tickets. `updated: "2026-12-27"`. Simple English. No invented numbers. No user or CloudFront path to Kong.
