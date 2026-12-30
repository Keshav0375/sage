verdict: PASS
sha: f532186022d24fe5104ce1415d6ed6242d384391

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/scripts/spikes/s_k1/kong-fallback.yml:8-11 (also docs/spikes/S-K1.md, D4 column and addendum) | The D4 route, the recorded fallback, forwards any sub-path and the query string upstream with Kong's key. The note does not say so. | A caller sends `POST /llm/d4/extra` and the stub gets `/v1/chat/completions/extra` with the run key. `/llm/d4abc` becomes `/v1/chat/completions/abc`. `/llm/d4/..%2F..%2Ffiles` is forwarded still encoded. A product route built this way could reach other endpoints under `/v1/chat/completions/` with the OpenAI key. Arch 6.5: "Kong returns 404 for any path not listed". Whether OpenAI decodes `%2F` is UNVERIFIED. Route (b) pins the path and forwards only the query. No harm in the spike itself. | For the re-plan (E2-T5): give the D4 route an exact path (`~/llm/answer$`) and record it in the addendum. Not tried. |

No blocker or fix findings. No leak of the per-run key or of the marker was found.

## Checked and fine
Evidence is under `/private/tmp/claude-501/s/498598513722/scratchpad/rev2-security/` (`R`). `run.sh` ran twice from the copy `R/copy` with `OPENAI_API_KEY=sk-REVMARKER-...` (`R/run.out`, `R/run2.out`), both exit 0. The second run was watched from outside (`docker logs -f`, `inspect`, `top`, `port`, `diff`; `R/snap/`).

- gitleaks, `--log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: `3 commits scanned.` / `no leaks found` (`R/gitleaks.txt`).
- Marker: absent from `docker inspect` of all three Kong starts and the stub, from all three Kong logs, the script output and the docker argv. No `OPENAI_API_KEY` in any container env (the only OPENAI name is `OPENAI_TEST_PORT`, first start). The stub env holds only the image's own variables.
- Per-run key in output: not in `run2.out` or `run2.err`; `grep -c 'demo-\|REVMARKER'` over `run.out` and `run.err` gives 0.
- Per-run key in Kong logs: not in the log of start 1, 2 or 3 (136, 122 and 70 lines).
- Per-run key in the docker command line: not in the host argv (logged by a PATH shim, `R/docker-argv.log`; `-e S_K1_AUTH_HEADER` passes the name, and `$S_K1_AUTH_HEADER` stays unexpanded in the `sh -c` text), not in `Config.Cmd`/`Args`, not in `docker top` after start. `sed` holds it in its argv inside the container for the moment it runs (from the script text, not sampled).
- Per-run key on the host after the run: the temp dir (`.../T/tmp.wC6Lk7AAZY`) is gone, and `grep -rlI <key>` over `/private/var/folders/*/*/T` and the worktree found no file. The reviewer's own `R/snap` inspect files hold the demo value.
- In the container: `/tmp/kong.yml` is `-rw-r--r-- kong kong`, in the container layer only (`snap/kong3.perm`, `kong3.diff`). The same value is already in the env of that container, the image declares no volume, and `run.sh` removes the container.
- Kong errors with the rendered key: a broken `/tmp/kong.yml` (unknown field) stops Kong with a schema error, 0 lines hold the key (`R/probe/broken-kong.log`). A refused upstream gives 502 on both routes and an nginx `connect() failed` line, 0 lines hold the key (`refused-kong.log`).
- Ports: all three Kong starts have `8000/tcp` and `8100/tcp` on `127.0.0.1` only, and the stub `8080/tcp` too (`HostConfig.PortBindings` and `docker port`).
- Fallback routes, own Kong with a copy of `kong-fallback.yml` and a stub copy that records every header line (`R/probe/routes.out`), same result for (a) `/llm/d4` and (b) `/llm/preserve-chat`:

| caller sends | status | what the stub received |
|---|---|---|
| one `Authorization` | 200 | one `Authorization` line, the run key |
| none | 200 | one line, the run key |
| two `Authorization` | 400 `Bad request` | nothing, the stub was not called |
| lowercase `authorization` | 200 | one line, the run key |
| `Connection: Authorization` | 200 | one line, the run key |

- Statement 1, "added, the caller's header replaced", both routes: TRUE (table above). Two headers are refused before the upstream.
- Statement 2, (a) "in clear text in the config the container renders at start; not in the file in git": TRUE. `run.sh` detail line yes/no as stated, `docker diff` shows `A /tmp/kong.yml`, git holds only `__S_K1_AUTH_HEADER__`.
- Statement 3, (b) "`header_value` stays the vault reference": TRUE. The third start renders only the D4 placeholder, the `run.sh` line "header_value in the rendered config is the vault reference" is `yes`, and the stub got the resolved key.
- decision.md "request-transformer has no referenceable field, 3.9.5 source": HOLDS. `plugins/request-transformer/schema.lua` has no `referenceable` (`add.headers` elements: `colon_header_value_array`). Trial: `"Authorization:{vault://env/s-k1-auth-header}"` starts, and the stub gets the literal string `{vault://env/s-k1-auth-header}` (`vault-value` in the probe). A whole-element `"{vault://env/s-k1-full}"` is refused at start: `'{vault' is not a valid header`.
- `sed` (run.sh, third start): the value is `Bearer demo-<hex>`, so it cannot break the `|` delimiter; `&&` stops the start if `sed` fails.

## Not checked
- What OpenAI does with a sub-path or an encoded slash: only a stub, no key.
- Authorization of the `/llm/*` routes (`key-auth`), identity, tenant leaks: no product route in the diff; E2-T5 owns them.
- Kong at debug log level: not run; `run.sh` uses the default level.
- Outbound traffic: no packet capture.
- Signals during the third start: not run (cleanup code unchanged in kind).
- pip-audit, npm audit, trivy: not run, no lock file or Dockerfile in the diff.

## Run notes
- The Write tool refused a helper script in the scratchpad for this role, so the second run was watched from outside instead of hooked. Probe copies and logs were made with shell commands in the scratchpad, as the task asks.
- Own containers and network (`rev2sec-*`) are removed. `git status --short` in the worktree is empty.
