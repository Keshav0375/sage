# E2 to E6 ticket edits

| key | changed or "read, no change" | what changed |
|---|---|---|
| E2 epic.md | changed | Kong internal only; ADR-070; new arch_refs; exit criteria for E2-T2 (no allow list) and E2-T14 |
| E2-T1 | changed | removed "edge routes (E7)" from out of scope; scope kept |
| E2-T2 | changed | no ip-restriction or allow list; no user traffic to Kong; status on 0.0.0.0:8100; KONG_LLM_API_KEY_NEXT with test; trivy image of kong/ with test; out of scope; arch_refs; fix 1: criterion for the 1 MB body limit and buffer |
| E2-T3 | read, no change | read in full against the main arch sections of its arch_refs (12.2, 12.10, 12.15, 6.5); no contradiction found |
| E2-T4 | changed | criterion for model id defaults in config.py and .env.example (16.2); fix 1: http allowed to an internal ALB name, with test; http accepted only for `localhost`, `kong` and `internal-*.elb.amazonaws.com`; accept and reject cases |
| E2-T5 | changed | criterion for the unpriced model rate |
| E2-T6 | read, no change | read in full against the main arch sections of its arch_refs (12.2, 12.10, 12.15, 6.5); no contradiction found |
| E2-T7 | changed | read in full against the main arch sections of its arch_refs (12.2, 12.10, 12.15, 6.5); no contradiction found; fix 2: timed-out call is settled as `estimated` by E2-T11 |
| E2-T8 | changed | ElastiCache is E8-T11 |
| E2-T9 | changed | shutdown waits for running turns; criteria for seq 0 expires_at and the outbox row; fix 2: cache get and retrieval start together, with criterion |
| E2-T10 | read, no change | read in full against the main arch sections of its arch_refs (12.2, 12.10, 12.15, 6.5); no contradiction found |
| E2-T11 | changed | criteria for unreached or 429 cost 0, default budget 0, database error gives None; fix 2: settle adds `estimated` for a billable call with no usage, with criterion |
| E2-T12 | changed | 06 6.1 in place of 6.5 (text and arch_refs); no Kong fuse, the fuse is E2-T14 |
| E2-T13 | changed | four plugins per route (was five); criteria for kong config parse and tracing.py; fix 1: 1 s limit for a hanging Langfuse |
| E2-T14 | changed | written in full (size M, depends_on unchanged) |
| E3 epic.md | changed | input-too-long and general-error states; ADR-070; new exit criterion for edge and unreadable error bodies; arch_refs 6.1 and ADR-070; built-env proof is the E3-T6 specs run by hand; old re-plan block and trivy frontend scan removed |
| E3-T1 | changed | names the arch 16.2 "SPA build" row; api only through CloudFront; arch_refs: ADR-041 (Kong at the edge) replaced by ADR-070 and 16.2; dev Dockerfile, its trivy scan and criterion removed; package name `eventsource-parser` |
| E3-T2 | changed | relative `/v1` calls only, with a test; app client in the `edge` stack (E7-T10); 6.1 anchor; ADR-070; logout criterion |
| E3-T3 | changed | handles non-2xx bodies: 413 `INPUT_TOO_LONG`, 404 `NOT_FOUND` (no `request_id`), unreadable body; three criteria; 6.1 anchor |
| E3-T4 | read, no change |  |
| E3-T5 | changed | copy for too-long and general error; Retry only when retryable; three criteria; 6.1 anchor; exact 8.7 disclaimer text, with a criterion |
| E3-T6 | changed | second mode run by hand (login and answer specs); `frontend-e2e` job updates the CI workflow test; live-env tests in CI out of scope, by-hand mode in scope; `--list` criterion |
| E4 epic.md | changed | Out of scope: the Glue database and Athena workgroup are in E4-T9, not E7; history section removed; fix 2: erasure removed from Goal and Phase 4 exit; out of scope names E7-T19 |
| E4-T1 | read, no change |  |
| E4-T2 | changed | job task definition is in the `jobs` stack (E7-T8); sidecar `KONG_LLM_BASE_URL=http://localhost:8000/llm`, limit 600; ref 04 4.7; corpus path is `backend/corpus/`, copied by the Dockerfile, with an image criterion |
| E4-T3 | read, no change |  |
| E4-T4 | read, no change |  |
| E4-T5 | read, no change |  |
| E4-T6 | read, no change |  |
| E4-T7 | changed | worker is its own service in prod, shared task in the demo (stale 05 5.6 quote replaced); relay makes no model call |
| E4-T8 | changed | open question replaced by the INSERT grant migration for `fa_worker`, with a criterion; migration adds `decision`, `decided_by`, `decided_at`; operator action is E6-T5; criterion |
| E4-T9 | changed | builds `terraform/core/warehouse.tf` (Glue, workgroup, 1 GB cap; ASSUMPTION) with a criterion; uses the E4-T8 grant; ref 16.2; depends_on; all criteria run without AWS (DuckDB `test` target, botocore Stubber); dbt project in the image; owns `warehouse.tf` (E7-T6 keeps it); makes the repo-root build context change (compose, CI, trivy, check_image.sh, `.dockerignore`), with a criterion; fix 2: override file build context, criterion; `prompts/` is added by E5-T11 |
| E4-T10 | changed | seed command under `backend/src/`, `seed` run-task (not `migrate`); firm documents go in by the `ingest` job ; `fa_owner` policy migration; seed report; two criteria; refs; `ingest run --source firms`  with a criterion; `backend/corpus/synthetic/`; `seed` makes tenants and users only; firm documents by `ingest --source firms`, run by E7-T11 after `seed`; fix 2: depends_on E4-T3 |
| E4-T11 | read, no change |  |
| E5 epic.md | changed | ADR-076 work (C1, C3, C5) in scope, ADRs, exit criteria, arch_refs; one test arm (no C4); recall@6 in exit criteria |
| E5-T1 | changed | 40 replay fixtures (13.1), in title, summary, description and criteria |
| E5-T2 | changed | report-only `unsupported_quote` class; `image_digests` field (13.7); two criteria; refs |
| E5-T3 | changed | criterion for `eval/golden/schema.json`; dead 12.3 anchor fixed; golden validator step in `eval-smoke`, with a criterion; fix 2: depends_on E4-T10 |
| E5-T4 | read, no change |  |
| E5-T5 | changed | builds the mirror command for `eval/golden/`, tested on a stubbed S3 (bucket is E7-T3) |
| E5-T6 | read, no change |  |
| E5-T7 | changed | adds the judge labels to the mirror command, tested on a stubbed S3 |
| E5-T8 | read, no change |  |
| E5-T9 | read, no change |  |
| E5-T10 | changed | C1 per-tenant exact-scan check with a 30% superseded fixture, C3 run, C5 arm; refs; C4 removed; C1 miss rule (recall@6 < 0.95 or p95 over budget) with criterion; criteria grouped Part 1 and Part 2 |
| E5-T11 | changed | "localhost Kong" is now `KONG_LLM_BASE_URL`; `eval.sample.v1.json` schema; `eval/judge-status.json` in the image; two criteria; ref 05 5.6; refers to E4-T9 build context, adds only `eval/`; depends_on E4-T9; fix 2: adds `COPY prompts/`, judge prompt criterion |
| E5-T12 | changed | `prompts/` ships in the `fa-api` image, with a criterion; ref 16.2; CI hash-name check criterion; refers to E4-T9 build context, adds only `prompts/`; depends_on E4-T9; fix 2: moves `static_policy` prompt to `prompts/`, criterion; COPY is in E5-T11 |
| E6 epic.md | changed | old re-plan block removed; release gate is E7-T16 |
| E6-T1 | changed | unsupported-quote class is offline report only, no runtime check (ADR-076); arch_refs 13.5 and ADR-076; no disclaimer exemption from `no_citation`; replaces the E2-T9 verify hook; chat integration criterion; depends_on E2-T9 |
| E6-T2 | changed | size cap: WAF rule and api limit (E2-T14) come first, not Kong; result `INPUT_TOO_LONG`; replaces the E2-T9 `guard_in` hook; `/v1/chat` integration criterion; `as_of` order; `spotlight()` used by `llm_gateway`; redacted text downstream; disclaimer in `static_policy_v1.md`; four criteria; fix 2: static policy path is `prompts/static_policy/<hash>.md` |
| E6-T3 | changed | years are checked; new failing test |
| E6-T4 | changed | depends_on; `verify_sentence` returns `pii_out` criterion |
| E6-T5 | changed | depends_on; `release_quarantined` / `reject_quarantined` fill the E4-T8 columns; criterion |
| E6-T6 | changed | sets in `eval/guards/`; runner `backend/src/eval/guards.py`; `guards` schema field rule; arch_refs 16.2; release gate is E7-T16; set counts in a criterion; depends_on |
| E6-T7 | changed | gate refusal cost $0.002 corrected to $0.001 (arch 12.2, 8.1); 06 6.1 routes listed, others TBD; depends_on; `footer_for` called by `chat_pipeline`, with criterion; `admin` wording, `POST /v1/chat` role `any` |

## frontmatter changes

Title, size and depends_on against git HEAD. No size change.

- E5-T1 `title`: "Build replay smoke harness: local target, 10 items, 0 live calls" -> "Build replay smoke harness: local target, 40 items, 0 live calls"
- E5-T11 `depends_on`: ["E5-T9", "E4-T7", "E2-T11"] -> ["E5-T9", "E4-T7", "E4-T9", "E2-T11"]
- E5-T12 `depends_on`: ["E2-T13"] -> ["E2-T13", "E4-T9"]
- E6-T1 `depends_on`: ["E2-T4"] -> ["E2-T4", "E2-T9"]
- E4-T10 `depends_on`: adds "E4-T3"
- E5-T3 `depends_on`: adds "E4-T10"

## open

- No format or length rule for the client `X-Request-Id`; E2-T14 says UUID only (ASSUMPTION).
- The arch does not say that `run_api` passes `API_WORKERS` to uvicorn, or its local default; E2-T14 passes it, default 1 (ASSUMPTION).
- 06 6.5 and 08 8.5 want a field-whitelist Kong access log for /llm; E2-T2 sets `KONG_PROXY_ACCESS_LOG=off` and no E2 ticket builds it (check E7-T7).
- Kong timeouts 65,000 ms, keep-alive 125 s and 6000 per minute belong to E7-T7, though E2-T2 makes `kong.yml.tmpl`.
- The `kind` service name of Kong is taken to be `kong`, as in compose (E2-T4, ASSUMPTION).
- Whether a quarantine `release` indexes the version is not decided; E6-T5 only records it (ASSUMPTION).
- 06 6.1 gives no SPA text for 404 `NOT_FOUND`; E3-T5 shows the general error (ASSUMPTION).
- The by-hand E3-T6 sign-in uses `E2E_USERNAME` and `E2E_PASSWORD` (ASSUMPTION).
- 12.5 says every number is checked; E6-T3 excludes ordinals and Art./section numbers (ASSUMPTION).
- 13.7 report holds image digests; E5-T2 takes them from the caller (ASSUMPTION).
- E7-T11 names `migrate-seed` and `ingest-index` as E1 and E4 commands; no E4 ticket defines them.
- `epic/plan.md` section 3 still lists the old E4-T9 and E5-T11/T12 depends_on and the 10-item E5-T1 title.
