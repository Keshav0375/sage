verdict: FAIL gateway-validation-error-text
sha: 8d4aadf8c40d2a123d2a5f3cf7391b59eb8bd243

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/src/llm_gateway/types.py:49 | `_Frozen` lacks `hide_input_in_errors=True`, so a `ValidationError` on `GatewayRequest`/`GatewayPassage`/`GatewayMessage` quotes question and passage text (arch 08 8.5; no test). | A caller that builds a request with 7 passages, a non-str question or an extra field inside a route gets an exception that `main.py` logs with `str(exc)` and `exc_info=True` (main.py:157 and :181), so client text reaches the logs. No caller exists yet; the types are frozen now for T11. | `ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)` plus one assert that `str(exc)` holds no passage text. |
| note | backend/src/config.py:279 | `_kong_url_safe` accepts a query, fragment, tab, newline, leading space and a non-numeric or out-of-range port. No host-rule bypass. | Operator only: `http://kong:8000/llm#f` drops the role from the path; a value with a trailing newline or `:abc` boots, then `httpx.InvalidURL` (not a `RequestError`) escapes `gateway.stream` on every call; ` http://kong/llm` fails every call. | Refuse `parts.query`, `parts.fragment`, any whitespace, and read `parts.port` inside the existing `try`. |
| note | backend/src/llm_gateway/gateway.py:111 | No total deadline and no abort on a stream: endless small events, or events after `[DONE]`, were still being read at 8 s. Also true after the 65,536-char cap has failed the parser. | A faulty upstream holds a turn and a connection open. The 60 s `TURN_DEADLINE_S` is owned by E2-T11; offline or aux callers have no owner. | Leave to T11; optionally leave the loop when `parser.failed`. |
| note | backend/src/llm_gateway/transport.py:37 | `post_json` `timeout_s` is httpx's per-operation timeout, not a total, and the reply size is unlimited. | A dripping reply took 4.5 s with `timeout_s=0.7`; a 100 MiB reply was accepted. T9 already wraps it in `asyncio.timeout`; T8 says "whole call bounded" and must do the same. | No change here; T8 wraps it. |
| note | backend/src/llm_gateway/transport.py:18 | A gzip reply is decompressed before the 1 MiB line cap applies. | A 200 MiB gzip line took peak RSS to 575 MB before the stream ended in `UPSTREAM_INTERRUPTED`. The only peer is Kong. | None now. |
| note | backend/src/llm_gateway/gateway.py:73 | A lone surrogate in question or passage raises `UnicodeEncodeError` out of `stream` instead of an `error` event. | `str(exc)` is clean; `repr(exc)` holds the whole request body. No production code logs the repr. | None now; T11 must not log `repr` of exceptions. |

## Probes of sde:review-security
| probe | result |
|---|---|
| Secrets | pass: gitleaks 8.30.1 on origin/master..HEAD, 2 commits, no leaks. New env and CI values are throwaway demo values. |
| Secret in output | pass for production paths (marker table below) |
| Identity spoofing | pass: no route or scope input added; `tenant_id` is a typed field that is not sent upstream |
| Authorization | pass: not applicable, no new route |
| Text leak | finding (row 1). The only new log line, gateway.py:79, holds role and status or exception class name. |
| Injection | pass: the only URL part from code is `role`, a `Literal`; the model is checked against settings before HTTP; no SQL, shell or file path from input (the prompt path is a constant) |
| Outbound requests | pass: redirect not followed (307: 1 hit, `UNAVAILABLE`), `trust_env=False` (calls reached the local server with HTTP_PROXY, ALL_PROXY, HTTPS_PROXY set to a dead port), URL rule attacked below |
| Unbounded use | pass with notes: one retry at most (500, broken stream and read timeout: 2 hits); 4xx and redirect: 1 hit; endless SSE line cut at about 3 MiB sent; 2 GB non-200 body not read (0.3 s); 1 MiB request cap. No total time limit (notes). Budget reservation is E2-T11/T13. |
| Exposure | pass: no new public path or port in the compose diff |
| CI trust | pass: the workflow diff only swaps the Anthropic env for `ci-unused-kong-key` |
| Dependencies | pass: pip-audit 2.10.1 on the pinned versions of `backend/poetry.lock` (97) and root `poetry.lock` (74), no known vulnerabilities, 3 ignored by the existing CI ids |
| Images | not run: no Dockerfile changed |

## Marker search
Captured: structlog output and the root stdlib logger at level 1 with httpx and httpcore at level 1.

| case | where a marker appeared | does production log it |
|---|---|---|
| success, 400, 500, redirect, provider error chunk, bad JSON chunk, broken stream, connect error | no log, no event | - |
| `str`/`repr` of Settings, `model_dump`, transport, gateway | none | - |
| `repr(GatewayRequest)` | question, passage, history, system (normal pydantic repr) | no |
| malformed upstream header line | error body in httpcore DEBUG `receive_response_headers.failed` | no: stdlib logging is not configured, root stays at WARNING |
| key with a newline forced in by `model_copy` (bypasses validation) | key in httpcore DEBUG `send_request_headers.failed` | no: not reachable, Settings refuses the value |
| illegal key value at Settings (newline, non-ASCII, control char) | not in `str`/`repr`; present in `ValidationError.errors()` input | no: entrypoint.py uses `include_input=False`, model_lifecycle.py reads only `loc`/`msg` |
| `post_json` 4xx/5xx/307 (`HTTPStatusError`) | `str`/`repr` clean; `exc.request.headers` repr shows the key (httpx masks only `authorization`), `exc.request.content` the input, `exc.response.content` the error body | no production caller |
| `post_json` non-JSON 200 | `JSONDecodeError.doc` holds the body; `str`/`repr` clean | no |
| `post_json` read timeout | `str`/`repr`/cause chain clean; request object as above | no |
| pydantic error on the request (7 passages, non-str question, extra field) | passage or question in `str` and `repr` | would be, through main.py (row 1) |
| lone surrogate | whole body in `repr(exc)` | no |

## URL rule

| value | result | host httpx connects to, or reason |
|---|---|---|
| 'http://localhost:8100/llm' | accepted | localhost:8100 path=/llm/answer |
| 'http://kong:8000/llm' | accepted | kong:8000 path=/llm/answer |
| 'http://internal-demo-123.us-east-1.elb.amazonaws.com/llm' | accepted | internal-demo-123.us-east-1.elb.amazonaws.com:None path=/llm/answer |
| 'http://KONG:8000/llm' | accepted | kong:8000 path=/llm/answer |
| 'http://LocalHost/llm' | accepted | localhost:None path=/llm/answer |
| 'http://kong./llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://localhost./llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://user@kong/llm' | refused | Value error, must not contain credentials (userinfo) |
| 'http://kong@evil.com/llm' | refused | Value error, must not contain credentials (userinfo) |
| 'http://kong:x@evil.com/llm' | refused | Value error, must not contain credentials (userinfo) |
| 'http://evil.com\\@kong/llm' | refused | Value error, must not contain credentials (userinfo) |
| 'http://kong\\@evil.com/llm' | refused | Value error, must not contain credentials (userinfo) |
| 'http://evil.com\\kong/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://kong\\.evil.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://internal-a.us-east-1.elb.amazonaws.com.evil.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://internal-a.evil.com.us-east-1.elb.amazonaws.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://x.internal-a.us-east-1.elb.amazonaws.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://demo.us-east-1.elb.amazonaws.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://internal-a.elb.amazonaws.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://internal-a.us-east-1.elb.amazonaws.com./llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://INTERNAL-A.US-EAST-1.ELB.AMAZONAWS.COM/llm' | accepted | internal-a.us-east-1.elb.amazonaws.com:None path=/llm/answer |
| 'http://ko\tng/llm' | accepted | request fails: InvalidURL: Invalid non-printable ASCII character in URL, '\t' at position 9. |
| 'http://ko\nng/llm' | accepted | request fails: InvalidURL: Invalid non-printable ASCII character in URL, '\n' at position 9. |
| 'http://kong/llm\n' | accepted | request fails: InvalidURL: Invalid non-printable ASCII character in URL, '\n' at position 15. |
| 'http://kong\r.evil.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| ' http://kong/llm' | accepted | :None path=/%20http://kong/llm/answer |
| 'http://kong /llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://Kong:8000/llm' | accepted | kong:8000 path=/llm/answer |
| 'http://ｋｏｎｇ/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://kοng/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://xn--kng-jdd/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://kong。evil.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://kong%2eevil.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://%6bong/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://ko%00ng/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://[::1]:8000/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://[kong]/llm' | refused | Value error, is not a valid URL |
| 'http://[::ffff:127.0.0.1]/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://127.0.0.1/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://2130706433/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://0x7f.1/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://0.0.0.0/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http:///llm' | refused | Value error, must be an absolute http(s) URL |
| 'http://:8000/llm' | refused | Value error, must be an absolute http(s) URL |
| 'http:kong/llm' | refused | Value error, must be an absolute http(s) URL |
| '//kong/llm' | refused | Value error, must be an absolute http(s) URL |
| 'kong:8000/llm' | refused | Value error, must be an absolute http(s) URL |
| 'ftp://kong/llm' | refused | Value error, must be an absolute http(s) URL |
| 'HTTP://kong/llm' | accepted | kong:None path=/llm/answer |
| 'http://kong:8000/llm?x=1' | accepted | kong:8000 path=/llm?x=1/answer |
| 'http://kong:8000/llm#f' | accepted | kong:8000 path=/llm |
| 'http://kong:abc/llm' | accepted | request fails: InvalidURL: Invalid port: 'abc' |
| 'http://kong:99999/llm' | accepted | kong:99999 path=/llm/answer |
| 'http://kong:-1/llm' | accepted | kong:-1 path=/llm/answer |
| 'http://kong:/llm' | accepted | kong:None path=/llm/answer |
| 'http://kong/llm/../../x' | accepted | kong:None path=/x/answer |
| 'http://kong/%2e%2e/x' | accepted | kong:None path=/%2e%2e/x/answer |
| 'http://kong#@evil.com/llm' | accepted | kong:None path=/ |
| 'http://kong?@evil.com/llm' | accepted | kong:None path=/?@evil.com/llm/answer |
| 'http://evil.com#@kong/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'https://example.com/llm' | accepted | example.com:None path=/llm/answer |
| 'http://example.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'http://kong.example.com/llm' | refused | Value error, must use https (http is allowed only for localhost, kong and an internal ALB) |
| 'https://user:pw@example.com/llm' | refused | Value error, must not contain credentials (userinfo) |

`None` port means the scheme default. The raw-NUL case cannot be set as an environment variable and is covered by `ko%00ng` only. No accepted `http` value connects to a host outside `localhost`, `kong` or `internal-*.<label>.elb.amazonaws.com`. `https` to any host is allowed by 06 6.6. AWS reserves the `internal-` name prefix for internal load balancers (from memory, not checked here), so a public ALB cannot take that shape.

## Checked and fine
- `build_http_client` sets `trust_env=False`; `follow_redirects` stays at the httpx default (off).
- The key is read only at transport.py:56, goes only into the `apikey` header, and Settings refuses non-printable values.
- Transport error text is not logged: gateway.py keeps the class name only.

## Not checked
- trivy fs on the changed lock files: not run (CI runs it).
- `backend/tests/llm_gateway` and the stub-Kong integration test: not run here (code reviewers' lens).
- DNS behaviour of `kong` and `localhost` on the deployed hosts, and real Kong or OpenAI replies: no environment.
- `build_http_client` has no production caller yet, so the wiring is not reviewable.
