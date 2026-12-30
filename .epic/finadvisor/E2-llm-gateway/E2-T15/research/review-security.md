verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

`git rev-parse HEAD` = the sha above. `git status --porcelain` in the worktree: empty, before and after the probes. No blocker or fix. One new note.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note (new) | docker-compose.yml:151-153; kong/entrypoint.sh:104-108 | `LANGFUSE_ENABLED` does not reach Kong. The export is on whenever the host and both keys are real. This is what the ticket and arch 12.1 order. | An operator sets `LANGFUSE_ENABLED=false` to stop tracing, leaves host and keys, and Langfuse still receives tenant hash, request id, tokens and cost of every call (no text). | No code change in this ticket. Say in `.env.example` that the flag stops only the api; E7/E8-T5 decide the Kong off switch (today: blank the Kong keys). |

The older client `X-Request-Id` note (handler.lua:38, attempt-2 note 1) still holds and is already a follow-up.

## Checked and fine

| Area | Result | Deciding line or evidence |
|---|---|---|
| TLS of the export | verified | handler.lua:100 `ssl_verify = true`; resty `request_uri` sets `ssl_server_name` to the URL host; Kong default `lua_ssl_trusted_certificate = system`, TLS 1.2+. No proxy is set on `http.new()` (:96), and resty.http takes none from the environment |
| Redirects | not followed | resty.http has no redirect code (grep of http.lua, http_connect.lua: no `redirect`/`Location`). A 3xx is `status >= 300` (handler.lua:112): retried against the same URL, the header is not sent elsewhere |
| http export | test stub only | entrypoint.sh:94 needs `OPENAI_UPSTREAM_URL` |
| Header removal: letter case, underscore | fine | handler.lua:35-37: names arrive lower-cased, pattern `^x[-_]fa[-_]`; Kong has `underscores_in_headers on` (nginx_kong.lua:30), so the underscore arm is needed and present. The existing case sends `X_FA_Under` and 150 filler headers (langfuse_cases.py:274-283) |
| Header removal: repeated | fine, by source, not run | the value is a table: cleared (:37 runs before the type check, removing all instances), and not recorded (:38) |
| Recorded header values | bounded | :38 and transport.py `_HEADER_VALUE`: `[A-Za-z0-9._:-]{1,128}`; traceparent strict (:24-29) |
| Basic auth with odd keys | no injection, no leak | :104 base64 of the pair; keys are vault references, not in the rendered file. `entrypoint.sh render` with keys holding quotes, `|`, `&`, backslash, `__RATE__`, space, newline: rc 0, no key in output or file (29 runs). A wrong value gives only `reason=status_N count=` (:109); a `:` in the public key only breaks auth |
| `LANGFUSE_HOST`: api vs Kong | Kong is the stricter one | run of `_http_url` and `entrypoint.sh render` on 29 hosts. No host that the api refuses turns Kong's export on. Kong off, api accepts: `//` suffix, `HTTPS://`, empty or double port, path, query, fragment, spaces, tab, newline, unicode, IPv6, `|`, `&`, `__`, http://localhost. Both refuse userinfo (`u:p@`, `@`, `a\@`). Port 0 and 99999 pass both and only fail to connect |
| Text in the record, log, error | none found in the source | handler.lua:144-187 takes config names, `num()` values, times, status, pattern-checked ids; Lua log lines are fixed (:73, :109, :119, :190, :196); the resty error is never read (:105); `send` returns fixed strings (:117-125). Debug level and every other `error_log` are refused (entrypoint.sh:112-129). transport.py logs class names, ids, model, counts |
| Test stubs | no exposure | docker-compose.langfuse.yml and .stub.yml publish no port; images pinned by digest; demo keys only, caller's keys unset (check_langfuse_tracer.sh:11-16) |
| CI job `kong-plugin` | fine | workflow `permissions: contents: read`, no `secrets.`, `pull_request` (not `pull_request_target`), checkout pinned by sha, timeout 20 |
| Secrets | gitleaks `git --log-opts=origin/master..HEAD --redact`: `3 commits scanned`, `no leaks found` | |

Reused: live marker and key probes at b4b1bbc (`git diff --stat b4b1bbc f6c317d -- kong backend/src/llm_gateway backend/src/observability` is empty); the rerank error-path probe and test runs of the earlier report at this sha.

## Not checked
- Docker runs: excluded by the task. Repeated headers were not sent live (no local Lua).
- The real Langfuse certificate chain against Kong's default `lua_ssl_verify_depth = 1`: a failure would be closed (no export), not insecure; E9-T3.
- `api.openai.com`/Langfuse real services, amd64, pip-audit and trivy (no lock change; Dockerfile unchanged since b4b1bbc).
