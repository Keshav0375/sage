PASS

verdict: PASS (attempt 2, against ticket, decisions, attempt-1 report and worktree `b906a23`, clean)

Both gaps of attempt 1 are closed. The diff of the two plans removes no test, case, edit or command.

| check | result | evidence (file:line or command) |
|---|---|---|
| diff attempt 1 to 2 | ok | `diff history/attempt-1/plan.md plan.md`: rows 5 and 16; test_body_size; new test_compose_model_env; test_image_settings; case_ready; admin port check; TLS block wait; compose edit 18; command lines; one Out of scope note |
| gap 1: admin listener has a test that fails without the edit | ok | plan.md:62 asserts `KONG_ADMIN_LISTEN=off`, `KONG_PROXY_LISTEN`, `KONG_STATUS_LISTEN`; neither comment line of the draft Dockerfile holds these strings |
| gap 1: running-container proof | ok | plan.md:86 command run in `kong@sha256:f39e2df1...4683` with the draft entrypoint and demo keys: `KONG_ADMIN_LISTEN=off` exit 0, all four ports closed; unset exit 1, all four open |
| no `KONG_ADMIN_*` override in compose | ok | plan.md:60, :121; `git grep -nE 'KONG_(ADMIN\|NGINX)_' -- 'docker-compose*.yml' tests` gives no match today |
| gap 2: compose model env has a test that fails without the edit | ok | plan.md:61 names the five exact lines of plan.md:121; no `kong` service in the worktree compose file today; the block rule ends at `  migrate:` |
| no `apikey` at the stub, five routes | ok | plan.md:74; `hide_credentials: true` on all five routes of combined/kong.yml.tmpl; the stub to be copied records all request headers |
| over-cap refused, 0 upstream calls, with and without Content-Length, five routes | ok | plan.md:77; combined/fix.out answer and embeddings: 413 both ways, `stub_requests=0` |
| 64-chunk batch passes, five routes | ok | plan.md:78 |
| untrusted and wrong-name TLS refused, trusted accepted, five routes | ok | plan.md:88-94; combined/fix.out TLS block: log strings and statuses match the table |
| TLS block readiness wait (attempt-1 note) | ok | plan.md:88; `case_ready` counts a connection or DNS error as not ready (plan.md:80) |
| every criterion has a test or a true `after merge` reason | ok | plan.md:12-32 against ticket:70-86; only row 11 is after merge (GitHub setting, D3) |
| arch match of the changed items | ok | arch 06:110 "admin API off", 08:44 "no admin API" |
| callers of the two changed symbols | ok | `git grep -nE 'llm_client\|anthropic_api_key' -- backend`: config.py, main.py, test_lifespan.py, test_service_gate.py, all in the plan |
| prove-it commands (attempt-1 note on `$W`) | ok | plan.md:175-187 are full lines; argument order matches `worktree.py` `main()` |
| paths and symbols, "change together" table, routes and defaults, stale providers, scope | ok, carried | plan text unchanged by the diff and worktree still `b906a23`; not re-run |
| plan's tests and suites | not checked | no code yet |

## Fix
none
