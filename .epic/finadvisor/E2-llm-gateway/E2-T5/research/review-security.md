verdict: FAIL key-guard-bypass
sha: 037c40356f6295c173d5a9f2dd13f0cc8d119d22

Both `fix` findings need control of the kong container's environment. No caller of `/llm/*` can trigger either one on the default config.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | kong/entrypoint.sh:41, :44-49, :65-69 | `EMBED_MODEL` and `OPENAI_UPSTREAM_URL` allow `_`, and are substituted before the keys, so a key placeholder inside them expands to the key. The comment at :65 guards only the other direction. | Whoever sets `EMBED_MODEL=__OPENAI_API_KEY__`: any consumer-key holder posts `{"model":"zzz"}` to `/llm/embeddings` and gets `400 cannot use own model - must be: <OpenAI marker>`. `OPENAI_UPSTREAM_URL=http://__OPENAI_API_KEY__`: the answer is `500 failed the initial dns/balancer resolve for '<OpenAI marker>'`, and the key is sent out as a DNS name. Both reproduced. Breaks 8.3 / ADR-054 "the OpenAI key lives only in Kong" and 8.5 (no secret in output). | Reject `*__*` in both values (`case "$embed$upstream" in *__*) fail ...`), and add both cases to `tests/kong/test_render.py`. |
| fix | kong/entrypoint.sh:53 | The debug guard is an exact string match. `KONG_LOG_LEVEL="debug "` (trailing space) passes it and Kong starts at debug. | One authorised request then logs ``[request-transformer] template `Bearer <key>` rendered to `Bearer <OpenAI marker>` `` in `docker logs` (reproduced). Compose passes no `KONG_LOG_LEVEL`; a `-e`, an override file or an ECS task env does. `DEBUG` is rejected by Kong itself. Breaks 8.5 (no secret in logs). | Allow only listed values: `case "${KONG_LOG_LEVEL:-notice}" in info\|notice\|warn\|error\|crit\|alert\|emerg) ;; *) fail ...`, plus a test with `"debug "`. |
| note | kong/entrypoint.sh:44-49, docker-compose.yml:141 | `OPENAI_UPSTREAM_URL` accepts plain `http://` to any host (`http://evil.example:80` renders). | Whoever sets it receives the OpenAI key in clear text. They already control the kong env, and the ticket wants this for the stub. | Optional: allow `http://` only for a single-label host or localhost. |
| note | kong/Dockerfile:19-21 | Upstream TLS verification is an image ENV, so a runtime env overrides it. | `-e KONG_NGINX_PROXY_PROXY_SSL_VERIFY=off` with a self-signed upstream returns 200 (reproduced). Compose passes no `KONG_NGINX_*`, and `.env` cannot inject one. | E7: assert that the ECS task env holds no `KONG_NGINX_*` or `KONG_ADMIN_*`. |
| note | tests/compose/check_compose.sh:84 | `openai_only_kong` matches the variable name only. | An override with `api.environment.SOMETHING: ${OPENAI_API_KEY}` puts the value in `api`, and the check's logic still reports `['kong']` (reproduced on `compose config`). The shipped compose is correct. | Also fail when the env file's key value appears in any other service's JSON. |
| note | kong/entrypoint.sh:56-73 | Keys are `sed` arguments. | They are visible in `/proc/<pid>/cmdline` for the milliseconds that `sed` runs, to someone already on the host or in the container. Not measured. | None needed now. |
| note | kong/kong.yml.tmpl:15-52 | Chat routes forward the caller's `model` unchanged. | A consumer-key holder can pick any model on any chat route. Accepted by D11; T6 tests the gateway side. | None here. |

## Key paths, one line each

- Other compose services: `compose config` with `.env.integration` gives the demo OpenAI value and the demo consumer value in `kong` only. No `KONG_NGINX_*`, `KONG_ADMIN_*`, `KONG_LOG*` or `KONG_PROXY*` env on kong.
- Git: `gitleaks 8.30.1 git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` gave "2 commits scanned ... no leaks found". New env values are `REPLACE_ME`, demo values or CI placeholders.
- Image layers: I built `kong/` (arm64). `docker history --no-trunc` shows the apt-get RUN, two COPY, ENV (no key variable) and ENTRYPOINT. `image inspect` `.Config.Env` has no key. The build takes no secret or build arg. `/tmp` is empty and `/opt/kong` holds only the script and the template.
- Container logs: after auth, 500, 413 (with and without chunking, the latter with `?apikey=<marker>`), bad JSON, 404, connection refused, DNS failure and self-signed upstream, `OPENAI=0 CONSUMER=0` in every log. The query marker was not logged. The exception is the debug bypass above.
- HTTP error bodies: 401, 404, 413, 500, 502 and the DNS 500 are clean on all five routes. The exception is the placeholder finding above.
- `kong config parse` and start errors: with `http://h:99999999` and `http://-bad..h`, parse prints only `in 'port': value should be between 0 and 65535` and `in 'host': invalid value: -bad..h`. Kong start exits 1 with `error parsing declarative config file /tmp/kong.yml`. Log counts were `OPENAI=0 CONSUMER=0`, also for bad `KONG_PROXY_LISTEN` and bad body size. A rate of `99999999999999999999999` parses and starts.
- Entrypoint errors: every bad-character, newline, quote and `REPLACE_ME` key exits 1 with only the variable name (for example `entrypoint.sh: OPENAI_API_KEY has a character outside [A-Za-z0-9._-]`). The value was never echoed and no file was written.
- Rendered file: `/tmp/kong.yml` is `-rw------- kong kong`. It was the only file under `/tmp`, `/usr/local/kong` and `/opt` that held either marker (accepted by D11).

## Injection, per env value

Payloads: newline, trailing newline, CR, `"`, `'`, `,`, `a"}]},{"x`, `/`, `&`, `\`, `|`, space, `{vault://env/fa-openai-auth}`, non-ASCII, `__OPENAI_API_KEY__`.

| env | result | rendered text |
|---|---|---|
| `OPENAI_API_KEY` | all rejected except the placeholder, which is harmless (operator sets the key itself to the literal) | `Authorization:Bearer __OPENAI_API_KEY__` |
| `KONG_LLM_API_KEY` | all rejected except the placeholder: harmless, a useless consumer key | `{"key": "__OPENAI_API_KEY__"}` (literal, not expanded) |
| `KONG_LLM_API_KEY_NEXT` | same as above | `{"key": "__OPENAI_API_KEY__"},` |
| `OPENAI_UPSTREAM_URL` (payload after `http://h`) | all rejected except the placeholder: **injected** | `"url": "http://hMARKOPENAI7731/v1/chat/completions"` |
| `EMBED_MODEL` | all rejected except the placeholder: **injected** | `"name": "MARKOPENAI7731"` (the consumer key expands the same way) |
| `KONG_LLM_RATE_LIMIT_PER_MINUTE` | all rejected | none |
| `KONG_OFFLINE_ROUTE_ENABLED` | all harmless: compared only with `true`, never substituted | identical to the reference render |

`ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL` and `OFFLINE_MODEL` are not put in the template.

## Checked and fine

- `apikey` stripped on all five routes: the stub saw no `apikey` header and no consumer marker in headers or path, including `ApiKey` casing. With header plus `?apikey=`, the upstream path was `...?x=1`. Caller `Authorization` was replaced with the Kong one on all five.
- Auth on all five routes: no key, wrong key, query-string key only, body key only, key as Bearer and duplicate header each gave 401, with 0 upstream requests.
- Admin and status from the host: compose publishes only `127.0.0.1:<port>->8000`. 8100 is not published and `KONG_ADMIN_LISTEN=off`. Inside the container the listeners were 8000, 8100 and one high port (36047, not identified; probably Docker DNS). A runtime `KONG_ADMIN_LISTEN` override would open admin inside the network only.
- Upstream TLS: verification is on in the image. A self-signed upstream gave 502 with `upstream SSL certificate verify error` on the chat routes and embeddings. Switching it off is the note above.
- Unbounded use: `retries` 0, 65 s timeouts, 1 MB cap (413 on all five, also chunked), 600/min per consumer.
- CI: `ci-kong.yml` has `contents: read`, no secrets, no `pull_request_target`, and actions pinned by SHA.
- Images: `trivy 0.77.0 fs` on `kong/` gave 0 misconfigurations. `trivy image` (HIGH, CRITICAL, ignore-unfixed) on my build gave 0 vulnerabilities, exit 0.
- Backend: the Anthropic client is removed and `anthropic_api_key` is optional. No lock file changed.

## Not checked

- Real OpenAI: not run by design, stub only. So OpenAI's own error text on a bad key is UNVERIFIED.
- amd64 image: I built and ran arm64 only.
- `pip-audit`, `npm audit`: not run, no dependency file changed.
- `tests/kong`, `check_kong.sh`, `check_compose.sh` and backend tests: not run. This lens does not use them, and no compose stack was started.
- Host-side connection to 8100 or 8001: not tried, because it needs the stack. The claim rests on `compose config`.

Docker objects used (`fa-e2t5-sec-` containers, network, volume and image) were removed by exact name, and 0 were left. No forced removal. The worktree is unchanged.
