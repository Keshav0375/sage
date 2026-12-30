verdict: FAIL plan-missing-criterion

Plan against ticket, research, decisions and worktree `b906a23`. Two planned edits have no test that fails without them; one of them protects the OpenAI key.

| check | result | evidence (file:line or command) |
|---|---|---|
| 17 ticket criteria have a test or `after merge` | ok | plan.md:12-28 against ticket:70-86 |
| `after merge` honest (row 11 only) | ok | plan.md:22; GitHub setting, D3 |
| D11, D13, D15 items have an edit and a failing test | ok | response_buffering: case_sse, render; cap: case_size_cap; identity, gzip: case_headers, case_gzip; rate plugin: case_rate_limit |
| D12 items have an edit and a failing test | fail | plan.md:120 adds the four `*_MODEL` and literal `EMBED_MODEL` to compose `kong`; no test in plan.md:53-61 or :69-81 reads them, and `KONG_ONLY_KEYS` (:42) excludes the four from the settings tests |
| Key-holder settings are pinned (arch 06:110, 08:44 "admin API off") | fail | plan.md:61 omits `KONG_ADMIN_LISTEN=off`; no case calls 8001, 8002, 8444 or 8445. Run below |
| apikey never reaches the stub, all five routes | ok | case_headers plan.md:73; combined/kong.yml.tmpl `hide_credentials` on every route |
| over-cap 413, 0 upstream, with and without Content-Length, all five | ok | case_size_cap plan.md:76; combined/fix.out:58-70, :149-161 |
| 64-chunk batch passes | ok | case_batch plan.md:77 (all five) |
| untrusted and wrong-name TLS refused, trusted passes, all five | ok | plan.md:87-93; log strings match combined/logs/fix-tls-* |
| no query string or demo key in logs | ok | plan.md:80, :85-86; fix.out `secret123: 0` |
| research-check P1-P4 carried | ok | P1 plan.md:64; P2 :83; P3 :85; P4 :54 |
| paths and symbols exist or are new | ok | read config.py, test_settings.py, test_lifespan.py, test_model_lifecycle.py:165-177, test_service_gate.py:396-408, check_compose.sh, test_ci_workflow.py, test_workflow_rules.py, test_branch_rules.py, ci_gate.py, branch_rules.py, ci-compose.yml, ci-security.yml, stub_openai.py |
| callers listed (`llm_client`, `anthropic_api_key`, `.env.example`, compose) | ok | `git grep -niE anthropic`; `git grep -nE '\.env\.(example\|integration)\|docker-compose\|llm_client' -- backend tests scripts .github ci` |
| "change together" table | ok | tests/ci lists, gate `needs`, docs/ci.md, docs/repo-layout.md, README.md in plan.md:45-52, :123-142 |
| arch match (routes, timeouts, defaults, ports) | ok | arch 06:92-110; differences from 06:94-108 are D11, D12 |
| stale providers, finadvisor-map rules, scope | ok | none added; new http_cases.py is recorded (plan.md:199) |
| prove-it commands exist or are added | ok | `ls` of worktree.py, fit_gate.py, check_gate_committed.py, check_no_litellm.sh |
| public repo, so the arm64 runner claim holds | ok | `gh repo view Keshav0375/FinAdvisor --json visibility` = PUBLIC |
| plan's commands and tests run | not checked | no code yet |

Run for the admin row: `docker run --rm --network none` on `kong@sha256:f39e2df1...4683` with the draft `combined/entrypoint.sh` and demo keys.

- `KONG_ADMIN_LISTEN` unset: `GET http://127.0.0.1:8001/plugins` returns `Bearer demo-openai-api-key`; Kong Manager also listens on `0.0.0.0:8002` and `:8445`.
- `KONG_ADMIN_LISTEN=off`: 8001 refused; 8002 and 8445 not listening.

So if that one `ENV` item is dropped, every planned test still passes, and anything sharing Kong's network namespace (the E7 job sidecars, arch 06:111) can read the key.

## Fix
- plan.md:61 and :85: `test_image_settings` must assert `KONG_ADMIN_LISTEN=off`, `KONG_PROXY_LISTEN=0.0.0.0:8000` and `KONG_STATUS_LISTEN=0.0.0.0:8100`; `check_kong.sh http` must prove in the running container that 127.0.0.1:8001 and :8444 refuse and nothing listens on 8002 or 8445; `test_body_size`'s compose rule must also reject `KONG_ADMIN_`.
- plan.md:53-61: a render test must assert that compose service `kong` sets `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL` with the table defaults and the literal `EMBED_MODEL: text-embedding-3-small` (D12, ticket:38).

Notes, not blocking: the TLS block (plan.md:87) names no readiness wait for each fresh Kong; `$W` (plan.md:171) does not word-split in zsh.
