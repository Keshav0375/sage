workflow: wf-20261227-1442-bb19  step: frontend-arch  attempt: 1
EVIDENCE - frontend stack facts. All pages read 2026-12-27. "Inference" = not a doc statement.

## Versions (registry.npmjs.org/<pkg>/latest)
| package | version | peer / engines that matter |
|---|---|---|
| react | 19.3.1 | - |
| vite | 8.4.6 | node ^20.19 \|\| >=22.12; no typescript peer |
| typescript | 7.1.2 (6.x latest 6.0.3; 5.x line 5.9.3) | see Q1 |
| @vitejs/plugin-react | 6.4.0 | vite ^8 |
| react-router | 8.5.5 | react/react-dom >=19.2.7; node >=22.22 |
| @tanstack/react-query | 5.108.11 | react ^18\|\|^19 |
| openapi-typescript | 7.13.0 (released 2026-02-11) | typescript ^5.x |
| openapi-fetch | 0.17.0 | - |
| msw | 3.0.13 | ESM-only; node >=22.12; typescript >=5.9 |
| eslint | 10.17.0 (9.x maintenance 9.39.5) | node ^20.19\|\|^22.13\|\|>=24 |
| typescript-eslint | 8.77.0 | eslint ^8.57\|\|^9\|\|^10; typescript >=4.8.4 <6.1.0 |
| eslint-plugin-boundaries | 7.4.5 | eslint >=6 |
| eslint-plugin-import-x | 4.20.4 | eslint ^8.57\|\|^9\|\|^10 |
| eslint-plugin-jsx-a11y | 6.10.2 (2024-10-26) | eslint up to ^9 only |
| vitest / @vitest/coverage-v8 | 5.1.2 / 5.1.2 (pin equal) | vite ^6.4\|\|^7\|\|^8; node ^22.12\|\|^24\|\|>=26 |
| @testing-library/react | 16.3.3 | needs @testing-library/dom ^10 peer |
| @playwright/test | 1.66.1 | node >=20 |
| @axe-core/playwright | 4.14.1 | node >=22.12 |
| react-markdown / rehype-sanitize | 10.1.0 / 6.0.0 | react >=18 |
| web-vitals | 6.2.3 | - |
| json-schema-to-typescript | 17.0.2 | node >=22.19 |
| oidc-client-ts | 3.5.0 | node >=18 |
| eventsource-parser | 4.1.4 | node >=22.12 |
| react-router-dom | 7.18.8 (stops at v7) | dropped in v8 |

- Node LTS: major 26 (v26.15.1, 2026-12-17) - https://nodejs.org/dist/index.json
- oasdiff: v1.46.0 (2026-12-16) - https://github.com/oasdiff/oasdiff/releases ; oasdiff-action v0.2.8
- FastAPI 0.169.0, pydantic 2.14.4 - pypi.org/pypi/<pkg>/json

## Q1 TypeScript 7
- openapi-typescript and typescript-eslint do NOT accept TS 7. typescript-eslint: "The version range of TypeScript currently supported is `>=4.8.4 <6.1.0`." https://typescript-eslint.io/users/dependency-versions ; TS 7.1 support issues #13457/#13462 open.
- openapi-typescript peer is "^5.x", so TS 6 also violates it (TS 6 support PRs open). Vite has no TS peer.
- Safe single version: typescript 5.9.3 (inside all ranges, meets msw >=5.9). 6.0.3 needs a peer override for openapi-typescript.
- "While TypeScript 7.0 is here, it does not ship with an API." Side-by-side alias package: @typescript/typescript6. https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/

## Q2 React Router (main docs, v8) https://github.com/remix-run/react-router/blob/main/docs/start/modes.md
- "Every mode supports any architecture and deployment target ... It's about how much you want to do yourself." No single mode is "the SPA mode".
- Declarative: "want to use React Router as simply as possible". Data: "want data features but also want to have control over bundling, data, and server abstractions". Framework mode needs its own Vite plugin.
- Inference: with TanStack Query owning data, declarative or data mode fits.
- `react-router` is enough: "We have now dropped `react-router-dom` ... swap them to `react-router` and `react-router/dom`". (RouterProvider DOM build is `react-router/dom`.) .../react-router/blob/main/CHANGELOG.md

## Q3 openapi-typescript https://openapi-ts.dev/introduction , /cli
- "Supports OpenAPI 3.0 and 3.1". `--check`: "Check that the generated types are up-to-date."
- No OpenAPI 3.2 `itemSchema` support: 7.13.0 media-type transform reads only `schema` and returns unknown otherwise (dist/transform/media-type-object.mjs); "feat: support OpenAPI 3.2 itemSchema (SSE/streaming)" is open. So FastAPI SSE event types are not generated (see Q11).

## Q4 oasdiff https://github.com/oasdiff/oasdiff
- 3.1: "oasdiff supports OpenAPI 3.1 specs across its commands." GA since v1.15.0; 3.2 is read too (docs/OPENAPI-31.md).
- `oasdiff breaking --fail-on ERR a b`: "`--fail-on ERR` exits with return code 1 when there is an error".
- Docker image `tufin/oasdiff` (runs as root). Action `oasdiff/oasdiff-action/breaking@v0`, input `fail-on`.
- Exceptions: "accept a breaking change you decided to make, with `--err-ignore` and `--warn-ignore`"; one line per exception (method+path or `components` + description). With the action, ignore files go in `.oasdiff.yaml` (docs/IGNORING-CHANGES.md).
- Whether oasdiff diffs SSE `itemSchema`: UNCONFIRMED (test it).

## Q5 MSW SSE
- `sse()` added in 2.12.0 (2025-11-05): "support server-sent events (SSE) (#2299)". https://github.com/mswjs/msw/releases/tag/v2.12.0
- For fetch-read streams use `http` + ReadableStream: "The stream of server events is still a regular HTTP connection, which means you can intercept and mock with the `http` namespace". https://mswjs.io/docs/sse/
- "The `EventSource` API isn't currently supported in Node.js, limiting the SSE interception to the browser." Whether `sse()` intercepts a plain fetch: UNCONFIRMED.
- msw 3.0 (2026-09-28) breaking: ESM-only, Node >=22, `onUnhandledRequest` renamed `onUnhandledFrame`. https://github.com/mswjs/msw/releases/tag/v3.0.0

## Q6 Import boundaries
- core `no-restricted-imports`: `patterns` with `group` or `regex` on the import string; "It applies to static imports only, not dynamic ones." Per-feature rules need per-folder config blocks (inference). https://eslint.org/docs/latest/rules/no-restricted-imports
- import-x `no-restricted-paths`: zones `target`/`from`/`except`; the doc example blocks sibling folder `one` -> `two`. One zone per feature (inference). https://github.com/un-ts/eslint-plugin-import-x/blob/master/docs/rules/no-restricted-paths.md
- boundaries: rule `boundaries/dependencies`, element types with policies, `default: "disallow"`. Expresses app->features->shared and no feature->feature generically (inference; README example uses other type names). https://github.com/javierbrea/eslint-plugin-boundaries
- ESLint 10: import-x declares it; boundaries peer >=6 but its dev version is 9.39.5 (ESLint 10 testing UNCONFIRMED).
- Maintenance: boundaries (release 2026-11-25) and import-x (2026-12-19) active. jsx-a11y not archived but "Support for ESLint v10" (#1075) is open and peer stops at ^9: with ESLint 10 it needs an override, or stay on ESLint 9.

## Q7 CloudFront response headers policy
- https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/understanding-response-headers-policies.html
- Built-in security headers: Content-Security-Policy, Referrer-Policy, Strict-Transport-Security, X-Content-Type-Options, X-Frame-Options, X-XSS-Protection.
- Permissions-Policy is not built in; custom headers are free-form (inference: allowed). "maximum number of custom headers that you can add to a response headers policy | 10"; value 1,783 chars.
- CSP: "The `Content-Security-Policy` header value is limited to 1783 characters." The quotas page offers "Request a higher quota". .../cloudfront-limits.html
- 20 custom policies per account. Price: none listed on the pricing page -> UNCONFIRMED.
- Custom headers: "CloudFront adds these headers to every response that it returns to viewers." The overview only says: "CloudFront modifies the headers in the responses that it serves from the cache and the ones that it forwards from the origin." (.../modifying-response-headers.html)
- Security headers on error responses, custom error pages, function-generated responses: UNCONFIRMED (docs silent; test with curl).

## Q8 CloudFront Functions and error responses
- Rewrite: sample appends /index.html when "the requested URI is missing a file extension" (that sample appends to the path; for a SPA set uri = '/index.html'). https://aws.amazon.com/blogs/networking-and-content-delivery/implementing-default-directory-indexes-in-amazon-s3-backed-amazon-cloudfront-origins-using-cloudfront-functions/ and DeveloperGuide/example_cloudfront_functions_url_rewrite_single_page_apps_section.html
- Association is per cache behavior (same post), so default-behavior-only leaves /api/* untouched.
- Quotas: "Maximum function size ... 10 KB", "Maximum function memory | 2 MB", 100 functions/account, 100 distributions/function. https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/cloudfront-limits.html
- "Invocation pricing is $0.10 per 1 million invocations"; free "2,000,000 CloudFront Function invocations per month". https://aws.amazon.com/cloudfront/pricing/pay-as-you-go/
- "CloudFront doesn't invoke edge functions for viewer response events when the origin returns HTTP status code 400 or higher." .../edge-function-restrictions-all.html
- Custom error responses are distribution-wide: `CustomErrorResponses` is a member of DistributionConfig, not of a cache behavior: "Whether CloudFront replaces HTTP status codes in the 4xx and 5xx range with custom error messages". https://docs.aws.amazon.com/cloudfront/latest/APIReference/API_DistributionConfig.html
  A sentence saying "applies to all behaviors" was not found; inference from the structure: 403/404 -> index.html also rewrites API 403/404. The re:Post SPA article recommends that mapping; do not use it with an /api behavior.

## Q9 Caching
- Table: "Origin adds `Cache-Control: no-cache`, `no-store`, and/or `private`" with Minimum TTL = 0: "CloudFront and browsers respect the headers." .../Expiration.html
- "If your minimum TTL is greater than 0, CloudFront uses the cache policy's minimum TTL, even if the `Cache-Control: no-cache`, `no-store`, and/or `private` directives are present". Same page: add `stale-if-error=0` to stop stale serving when origin is down (stated for min TTL > 0 or max TTL > 0).
- So: set Cache-Control on the S3 objects index.html and config.json + cache policy min TTL 0, or managed CachingDisabled on those paths. https://aws.amazon.com/blogs/networking-and-content-delivery/accelerate-and-protect-your-websites-using-amazon-cloudfront-and-aws-waf/
- A response headers policy Cache-Control goes to the "viewer response only" and does not change CloudFront caching.
- "No additional charge for the first 1,000 paths or tags requested for invalidation each month. Thereafter, $0.005 per path".

## Q10 Cognito managed login
- "The token endpoint returns `Access-Control-Allow-Origin: *` and supports browser calls only for public clients that use the authorization code grant with PKCE. It doesn't support custom CORS origin policies". https://docs.aws.amazon.com/cognito/latest/developerguide/troubleshooting.html
- /oauth2/revoke: public client sends client_id; CORS from a browser UNCONFIRMED. .../revocation-endpoint.html (test; with strict CSP add the domain to connect-src).
- prompt=none: "Amazon Cognito silently continues authentication for users who have a valid authenticated session"; else error login_required. "Available in the managed login branding version only". .../authorization-endpoint.html
- Silent IFRAME: UNCONFIRMED. Docs say the authorize endpoint destination "must interact with directly in their browser" and endpoints "must be opened in users' browsers"; do not design on an iframe.
- Callback: absolute URI, pre-registered, no fragment, HTTPS except localhost/127.0.0.1/[::1] (any port on loopback). .../authorization-endpoint.html
- Logout: `client_id` + `logout_uri`; "If the value of `logout_uri` is one of the Allowed sign-out URLs". .../logout-endpoint.html . Exact trailing-slash/query matching rule: UNCONFIRMED.
- Managed login session cookie "valid for one hour" by default. .../amazon-cognito-user-pools-using-the-refresh-token.html
- Rotation: "Rotation reissues a refresh token within the same fixed validity window. It doesn't extend the window." Grace up to 60 s. /oauth2/token works with rotation on and "returns a new refresh token"; `REFRESH_TOKEN_AUTH` is then unavailable. Refresh default 30 days.

## Q11 FastAPI / pydantic
- `app.openapi()`: "Generate the OpenAPI schema of the application." Callable in a script without a server. fastapi/applications.py
- Default `openapi_version` = "3.1.0" (same file).
- Native SSE: `fastapi.sse` `EventSourceResponse`, `ServerSentEvent`; "Added in FastAPI 0.135.0." Sends a ping every 15 s, `Cache-Control: no-cache`, `X-Accel-Buffering: no`. https://fastapi.tiangolo.com/tutorial/server-sent-events/
- Schema in OpenAPI: yes when the return type is AsyncIterable[Item]: emitted as `text/event-stream` -> `itemSchema.properties.data.contentSchema` (fastapi/openapi/utils.py). `itemSchema` is an OpenAPI 3.2 construct inside a 3.1.0 document (inference), and openapi-typescript ignores it. Generate event types another way (e.g. a JSON Schema export + json-schema-to-typescript, or put the models in components via a normal route).
- pydantic `model_json_schema()`: JSON Schema Draft 2020-12 ("'$schema': 'https://json-schema.org/draft/2020-12/schema'"). https://docs.pydantic.dev/latest/concepts/json_schema/

## Q12 nginx
- nginx.org: mainline 1.31.11, stable 1.30.9. https://nginx.org/en/download.html
- Image moved: current tags are on `nginx/nginx-unprivileged`; `nginxinc/...` is the "old registry link" for releases before 1.31.7 (mainline) / 1.30.6 (stable). Tags also republish weekly: pin by digest. https://github.com/nginx/docker-nginx-unprivileged
- "The default NGINX listen port is now `8080`". Dockerfile: ARG UID=101, USER $UID.
- proxy_buffering default on; "Buffering can also be enabled or disabled by passing 'yes' or 'no' in the 'X-Accel-Buffering' response header field." So SSE needs one of the two. proxy_read_timeout 60s between reads (15 s ping covers it). https://nginx.org/en/docs/http/ngx_http_proxy_module.html
- "These directives are inherited from the previous configuration level if and only if there are no add_header directives defined on the current level." `add_header_inherit merge` exists since 1.29.3 (so in 1.30 stable). Use `always` for error codes. https://nginx.org/en/docs/http/ngx_http_headers_module.html

## Q13 GitHub required checks
- Workflow skipped by path filter: "Associated checks stay in a \"Pending\" state and block merging".
- Job skipped by a conditional: "The job reports \"Success\"".
- https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks

## Q14 Core Web Vitals (https://web.dev/articles/vitals, last updated 2024-10-31)
- LCP <= 2.5 s; INP <= 200 ms; CLS <= 0.1; assess at "the 75th percentile of page loads, segmented across mobile and desktop devices."
