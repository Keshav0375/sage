verdict: PASS

No false claim and no missed caller or guard. The plan must also carry notes P1 to P4 below.

| claim or check | result | evidence |
|---|---|---|
| Criteria 1-17 (ticket 70-86) and D11-D15 rows 18-21 have a file and a test; changed 5 and 17 have a reason | ok (P1 on criterion 4) | research.md:14-36, :145-189 |
| Every E2-T5 bullet of execution.md (D3, D11, D12, D13, D15, merged stub) | ok | owner step row 11; routes, cap, TLS, apikey, 600, gzip, batch, render-test changes all in "Files to change" or "Tests" |
| "Code today" and "Files to change" lines | hold | opened config.py:101,201,236; main.py:9,74-78; docker-compose.yml:15-16; .env.example, .env.integration; test_lifespan.py:26,40; test_settings.py:259,329; test_model_lifecycle.py:165,177; test_service_gate.py:403; check_compose.sh:39-46,61,89,131-135; test_ci_workflow.py:25-41,184,204-209; ci-compose.yml:49; ci-security.yml:101-108; branch_rules.py:17 |
| Callers and guards | no unlisted hit | `git grep -niE 'anthropic\|compose\|Dockerfile\|trivyignore'`; test_no_hardcoded_models.py scans backend/src for claude ids only; check_no_litellm.sh unaffected; ci-backend.yml ANTHROPIC env stays harmless |
| gitleaks and trivy misconfig on the draft files (not in research) | clean | `gitleaks dir` 8.30.1 with repo config: no leaks; `trivy config` 0.77.0 offline, embedded checks: 0 |
| Arch quotes 06:92,105-110,138-139; 05:36,89; 14.3.1; 15.2 | right, none superseded | files read |
| ci_gate.py skip and gate rules; `changes` named `kong-changes` | ok | ci_gate.py:18-63; test_workflow_rules.py changes_name_problems, gate_problems |
| Plugin order 1250/910/801/770; hide_credentials; transformer remove then add | ok | read inside the image (3.9.5): handler.lua lines as cited, access.lua:170-208 |
| openai.lua:186, parse-request.lua:30-31, upstream_ssl.lua:44-51, reports.lua:82,176 | ok | read inside the image |
| Draft image, production render (no OPENAI_UPSTREAM_URL) | ok, own run | internal network, TLS stub as api.openai.com, test CA: five routes 200, SNI and Host api.openai.com, demo Bearer, no apikey, chat `identity`, embeddings `gzip, identity`; `?apikey=` only 401; `/llm/answer/`, `/v1/me` 404 |
| Rate limit per route, offline off, no secret in log | ok, own run | limit 2: 200,200,429,429 on answer and embeddings; offline 404; 0 lines with secret123 or a demo key |
| Size cap 1m, 413 with 0 upstream; location-level variant is not a cap | ok | size-cap.md table; combined/caps.out:62-113 |
| Full batch 182,078 bytes; worst natural 358,270 | ok, marked ASSUMPTION for real chunks | size-cap/measure.out:6,10; arch 05:36,89 |
| Certificate check: default accepts, three ENV lines refuse | ok | tls.md c01-c10; combined/fix.out:221-283; own run above |
| Query string only on 413 with Content-Length, fixed by location error_log | ok for the measured paths | combined/caps.out:91, fix.sh, fix.out; own run: 429 logs nothing |
| Draft files match research.md and the ticket (keys, defaults, errors, 0600) | ok | own `entrypoint.sh render` runs: next equal/different, offline, blank, bad char, debug |
| Compose: missing `:?` key fails; empty NEXT arrives empty | ok | combined/compose.out:47-76 |
| CVE-2026-150246 and no rebuilt 3.9.5 image | ok | ci-facts.md 2c (transcribed, not rescanned); Docker Hub 3.9.5 digest still f39e2df1 |
| Claimed as measured without output | one minor | size-cap "writes a chunked body to disk first" is source-read (handler.lua:53-61); no decision rests on it alone |
| Unproven points stated as fact | none found | "Unverified" table carries arm64, CI trivy, real OpenAI, bytes per token |

## Notes the plan must carry (not blocking)

- P1. The stub cannot answer 500. The merged `stub_openai.py` sends only 200, 400 and 404 (lines 138-176), and research.md:112 adds only gzip and TLS, while research.md:171 and criterion 4 need a 500. Add a trigger; `research/probe/kong-config/stub.py:37` has one (`{"fail": true}`).
- P2. `check_kong.sh http` must give compose an env file. Compose interpolates the whole file (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `FA_*_PASSWORD`, `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS`) and `kong-integration` has no `.env`. `--env-file .env.integration` or an own file; research.md:163 names none.
- P3. The Kong image has no `curl` (checked). The in-container `/status/ready` check needs `bash` `/dev/tcp`, as `s_k1/up.sh` does.
- P4. No listed test pins `read_timeout` and `write_timeout` 65000 (arch 06:109). The draft template sets them; assert them in `test_routes_and_plugins`.

## Missing

none
