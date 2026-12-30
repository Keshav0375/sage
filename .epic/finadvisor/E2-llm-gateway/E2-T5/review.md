verdict: PASS
sha: 037c40356f6295c173d5a9f2dd13f0cc8d119d22

Attempt 1, diff origin/master..HEAD (a80eea8, 037c403). No blocker or fix stands. Paths are relative to the worktree.

| lens | lens verdict | confirmed as | report |
|---|---|---|---|
| review-code | PASS, 8 notes | PASS | research/review-code.md |
| review-security | FAIL key-guard-bypass, 2 `fix`, 5 notes | PASS: both `fix` lowered to `note` (reason below) | research/review-security.md |
| review-infra | PASS, 11 notes | PASS | research/review-infra.md |

## Findings

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note (was fix) | kong/entrypoint.sh:41,44-49,56-69 | `EMBED_MODEL` and `OPENAI_UPSTREAM_URL` allow `_` and are substituted before the keys, so a key placeholder in them expands | `EMBED_MODEL=__OPENAI_API_KEY__`: a 400 body shows the marker key. `OPENAI_UPSTREAM_URL=http://__OPENAI_API_KEY__`: a 500 body shows it and it goes out as a DNS name. Reproduced by the lens; the order is confirmed in the script | security |
| note (was fix) | kong/entrypoint.sh:53 | the debug guard compares with exactly `debug` | `KONG_LOG_LEVEL="debug "` passes and request-transformer logs the marker key. Reproduced by the lens | security |
| note | kong/entrypoint.sh:44-49 | the stub URL may be plain `http://` to any host; a bad port or an empty host renders | whoever sets it receives the key; a mistyped port fails only at Kong start | security, code |
| note | kong/Dockerfile:19-21 | upstream TLS verification is image ENV, so a runtime env can turn it off | `-e KONG_NGINX_PROXY_PROXY_SSL_VERIFY=off` gives 200 from a self-signed upstream. Compose passes no `KONG_NGINX_*` | security |
| note | tests/compose/check_compose.sh:84 | the check reads the variable name only | `SOMETHING: ${OPENAI_API_KEY}` in api would pass. The ticket asks for the name | security, infra |
| note | tests/ci/test_ci_workflow.py:227-229 | the three kong commands are substring checks | commented out, or with `\|\| true`, 71 tests stay green. The workflow today has neither | code, infra |
| note | tests/kong/check_kong.sh:8,57 | macOS bash 3.2 exits 0 on an unbound variable when an EXIT trap is set | needs a future script bug; shown on a mutated copy; no such variable today | infra |
| note | tests/kong/check_kong.sh:50,153 | `docker rm` runs on the two `$TLS` names before this run made them; `volume create` accepts an existing name | needs a leftover with the same PID in its name | infra |
| note | tests/kong/check_kong.sh:28 | fixed image tag; images stay after the run | two runs at once outside the compose slot can test each other's image | infra |
| note | tests/kong/test_render.py:163 | reads `docs/spikes/S-L1.md`, but a docs-only PR skips the kong jobs | an S-L1 number other than 600 merges green and the next code PR goes red | code, infra |
| note | tests/kong/http_cases.py:142 | nginx does not retry an HTTP 500 by default, so this case cannot see `retries` | `test_render.py:93` does pin `retries: 0`, so the setting is covered | code |
| note | kong/Dockerfile:5-6 | `login` and `passwd` upgrade is unpinned | accepted in decision.md, "E2-T5 plan" | infra |
| note | .github/workflows/ci-security.yml:110-113 | the scan covers the amd64 image only | an arm64-only finding is missed in CI; the security lens scanned arm64 with trivy 0.77.0: 0 HIGH or CRITICAL | infra |
| note | CLAUDE.md:28 | says "Kong returns in E2", now stale | docs only; not in the ticket or plan | reviewer |

### Why the two security `fix` findings are notes
Both are real, and both need write access to the kong container's own environment, which already holds
`OPENAI_API_KEY` in clear. Setting `OPENAI_UPSTREAM_URL` to one's own host already gives the key, so the
placeholder adds no power. In this diff `EMBED_MODEL` is a literal (docker-compose.yml:147) and no file passes
`KONG_LOG_LEVEL`. No `/llm` caller can trigger either (the lens says the same), and sde:review-security does not count
hardening with no path from an attacker. `VALKEY_URL` in E2-T10 was judged the same way. The second one is
still worth its one line: a log reader is not an env writer, and an operator typo is enough. See Follow-ups.

## Can the OpenAI key leave kong? (security)

On the shipped config: no. Marker keys, stub upstream, arm64 image.

| path | result | evidence |
|---|---|---|
| another service | no | `compose config`: the value is in `kong` only; docker-compose.yml:137; check_compose.sh:81-92 has a leak self-test |
| git | no | gitleaks 8.30.1 over the range: 2 commits, no leaks |
| image layer | no | `docker history --no-trunc` and `image inspect` show no key; the build takes no secret |
| log | no | 0 hits after 500, 413, bad JSON, 404, refused, DNS and TLS failures. Exception: the debug note |
| error body | no | 401, 404, 413, 500, 502 clean on all five routes. Exception: the placeholder note |
| bad key | no | exit 1 with the variable name only, no file written |
| parse error | no | `kong config parse` and a failed start print the field error, 0 key hits |
| env injection | no config injection | newline, quote, comma, brace, slash, `&`, backslash, vault payloads: refused in the keys, URL, model and rate; the offline flag is only compared with `true`. Only `__NAME__` placeholders expand (note) |

The rendered `/tmp/kong.yml` (0600, inside the container) holds the key, as D11 accepts. `apikey` is stripped on all five
routes; a query-string key gets 401; the admin API is off and port 8100 is not published.

## Can check_kong.sh pass without testing? (infra)

No, as committed. I read the script against each path:

| path | why it cannot pass |
|---|---|
| stub missing or dead | `cases` is a `compose exec` under `set -e` (:84); the TLS cases end in `fail` (:141-144) |
| stub records empty | http_cases.py:91-96 needs exactly one record; the zero checks have a positive control on the same stub |
| kong log empty | :89 needs `[notice]`, :113 needs the chunked-body line, :171 and :176 need their TLS lines |
| wrong container | :95-96 refuses a project that has containers; each TLS Kong is removed before the next (:146) |
| stale image | :67, :102 and :183 build in every mode |
| wrong case name | http_cases.py:263 exits non-zero |

The one false pass found is the bash 3.2 note. Cleanup removes only the two services it started, a network it found
absent, and objects with its PID in the name (one edge case, the :50,153 note). No `down -v`, no prune.
`docker ps -a`, volumes and networks were identical before and after.

## Results the lenses ran at this sha

- `check_kong.sh` rc 0 (all cases and the three TLS cases); `check_compose.sh` rc 0; `tests/ci` 71 OK; `tests/kong` 9 OK.
- Four changed backend test files: 119 passed; ruff, format and mypy clean; actionlint rc 0.
- Ten mutated copies turned their tests red; one mutation (kong run lines commented out) did not, and is a note above.

Open by design: criterion 11 is an owner step after merge (D3); criterion 15 needs the PR checks, and no lens ran
`make test-integration`, so the test stage must. Criteria 5 and 17 follow D11 and D12: post the plan's "For the PR" text.

Not checked: real OpenAI (E9), GitHub runners, and `check_kong.sh http` on amd64 (`kong-integration` runs it on the PR).

## Dropped findings

- security, entrypoint.sh:56-73, keys in `sed` arguments: visible for milliseconds to someone already in the container, who can read the env anyway. Not measured.
- security, chat routes forward any `model`: accepted by D11; E2-T6 tests it.
- code, `replace_me` in lower case renders: the ticket names `REPLACE_ME` only.
- code, keepalive 125 s and the 6000 limit not set: E7, out of scope in the plan.
- code, criteria 5, 11 and 17 differ from the ticket text: decided in D3, D11 and D12, not defects.
- my own check, a chunked over-cap call with a query string might log it: no. The measured log line ends at `client: <ip>` (research/combined.md:42), and research measured 0 hits on both 413 paths after the fix (:55-56).

## Follow-ups (real, but outside this ticket)

1. E2-T15 (next to change the Kong image): in `entrypoint.sh` accept only listed log levels (`info`, `notice`, `warn`, `error`, `crit`, `alert`, `emerg`) and refuse `__` in `EMBED_MODEL` and `OPENAI_UPSTREAM_URL`, each with a test. Do it before E2-T8 makes `EMBED_MODEL` a shared variable, if the order allows.
2. E2-T15 (adds the `kong-plugin` job): anchor the command checks in `test_ci_workflow.py:227-229`, as `test_trivy_scans_kong_image` does.
3. E7-T8: refuse `KONG_NGINX_*`, `KONG_ADMIN_*` and `OPENAI_UPSTREAM_URL` in the task env (load test excepted); set `KONG_PREFIX` to a writable path, because the image does not start with a read-only root; scan the arm64 image that is deployed.
4. E9 live run: change the three 600 defaults in the same PR as the S-L1 value.
5. Any ticket that edits it: `check_compose.sh:30-31` runs `down -v` on a caller's `COMPOSE_PROJECT_NAME` with no "already exists" check (old code); copy the guard of `check_kong.sh:95-96`.
6. E2-T6: update the gateway and SDK rows in `CLAUDE.md`.
