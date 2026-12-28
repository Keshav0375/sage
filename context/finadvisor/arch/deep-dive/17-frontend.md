> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 17. Frontend (v3.4)

Sources: [decision-v3.4](../../library/research/r6/decision-v3.4-build-first-demo-last.md) addendum and addendum 2, [ADR-078](../decision-logs.md#adr-078-frontend-and-backend-are-two-separate-systems), [ADR-079](../decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules). Versions with links: [11.1](11-tech-stack.md#111-runtime-and-application). This is a design. No `frontend/` folder exists on 2026-12-27.

### 17.1 Two systems and their border

| | Frontend | Backend |
|---|---|---|
| Folder | `frontend/` | `backend/` |
| Runs as | static files on S3 behind CloudFront | ECS services behind the public ALB |
| Tests and CI | `ci-frontend.yml`, gate `frontend-gate` | `ci-backend.yml`, gate `backend-gate` |
| Released as | one zip per git sha | images by digest |
| Deployed by | `deploy-frontend.yml` | `deploy-backend.yml` |
| Rolled back by | `deploy-frontend.yml` with an older manifest version | `deploy-backend.yml` with an older manifest version |

- They share no code. The one thing between them is the contract: files in `docs/contracts/` (17.4). The backend makes them, the frontend reads them.
- One origin: CloudFront sends `/v1/*` to the ALB and all other paths to S3. So there is no CORS, and the api has no CORS middleware (checked: it has none today).
- One git repository stays. A split later moves a folder and publishes the contract files; no design change.
- Exception: in the demo fallback of spike S-A1 (CloudFront blocked) the api serves the files. Then the two sides are not separate in the demo.

### 17.2 Module tree and import rules

```
frontend/
  index.html  vite.config.ts  tsconfig.json  eslint.config.js  package.json  package-lock.json  Dockerfile
  deploy/          nginx template, security headers, config.json template
  mock-api/        Node server: mock api and mock login (17.14)
  e2e/             Playwright specs
  src/
    app/           main.tsx, routes, providers, layout, error boundary, composition of features
    features/
      auth/        login, callback, logout, token memory
      chat/        SSE client, stream reducer, question box, answer, notices, footers
      citations/   marker and source panel
      conversations/  list, open, delete
      feedback/    score and comment on an answer
    shared/
      api/         generated types, http client, error type, query client
      config/      load and check config.json
      ui/          design tokens and base components
      lib/         small pure helpers
      monitoring/  error and page speed reports
```

Rules:
1. Imports go one way: `app` -> `features` -> `shared`.
2. A feature never imports another feature. `app` puts them together: `ChatPage` takes the citation marker, the source panel and the feedback buttons as props (render functions), and `auth` gives its token function to `shared/api` through `setTokenSource()`.
3. `app` imports a feature only through its `index.ts`.
4. Imports across folders use the alias `@/`; relative imports stay inside one feature.
5. One component per file. Its CSS Module and its test have the same name and are next to it: `Answer.tsx`, `Answer.module.css`, `Answer.test.tsx`. Hooks are `useName.ts`, types of one feature are in `types.ts`. `index.ts` exports only what `app` needs.
6. TypeScript runs in `strict` mode. No `any` in `src/` (lint rule of `typescript-eslint`).
7. Server data is only in the query cache (17.5). Stream state is only in `chat` (17.6). There is no global store.

ESLint core rule `no-restricted-imports` enforces rules 1 to 4, one config block per layer; no plugin is needed. The rule does not see dynamic `import()`, so `no-restricted-syntax` forbids `import()` outside `src/app`. A test runs ESLint on one bad example per rule, so the rules cannot stop working unseen.

Backend borders: the api has no import check today. A pytest with the Python `ast` module (no new package) checks: nothing imports `src/api` except `main.py`; `llm_gateway` and `retrieval` import neither `chat_pipeline` nor each other's internals (only `interfaces.py` or `types.py`). ASSUMPTION for the exact list; E2-T3 adds it in job `backend-static` and fixes the list from the code.

### 17.3 Routes and screens

React Router in declarative mode (`BrowserRouter`), package `react-router` only. The query cache loads the data, so the data mode is not needed.

| Route | Screen | Login needed |
|---|---|---|
| `/` | new chat: question box, disclaimer | yes |
| `/c/:conversationId` | one conversation: history, then new turns | yes |
| `/login` | signed-out screen with the sign-in button | no |
| `/callback` | ends the login, then goes to the stored path | no |
| any other | not-found screen with a link to `/` | no |

- **Lazy loading.** `app` loads the chat screen (with markdown and the source panel) and the conversation list with `React.lazy`. Login, callback and not-found are in the first load, so the login page stays small. While a part loads, `Suspense` shows its skeleton.
- **Skeletons.** The list, the saved history and a lazy screen show grey blocks in the shape of the content. They show only after 200 ms (ASSUMPTION), so a fast load has no flicker. They keep the size of the content, so the page does not jump (CLS, 17.12). A new answer shows the status text of the stream (17.6), not a skeleton. Each data view has four states: loading, empty, error with Retry, and data.
- **Small screens.** One layout from 320 px wide. Below 48rem (ASSUMPTION) the conversation list opens from a button in a `Panel`; from 48rem it is at the side. No sideways scroll, and the question box stays visible.
- The conversation list is a side panel of `/` and `/c/...`, not a route. After the first answer of a new chat the URL changes to `/c/<id>` without a remount of the answer.
- Reserved for others, never a frontend route: `/v1/*`, `/assets/*`, `/config.json`, `/healthz`, `/readyz`. A unit test compares the route table with this list.
- **Deep links.** A CloudFront Function (viewer request, default behavior only) changes the path to `/index.html` when its last part has no dot. It never runs for `/v1/*`. Do not use CloudFront custom error responses: they belong to the whole distribution, so a rule for 403 or 404 would also change the errors of the api (inference from the [API reference](https://docs.aws.amazon.com/cloudfront/latest/APIReference/API_DistributionConfig.html)).
- `/healthz` and `/readyz` are not in a CloudFront behavior, so through CloudFront they give the HTML page with status 200. No smoke check may use them there. The ALB checks the api directly.
- A missing file under `/assets/` gives an S3 error (403 or 404), not HTML.

### 17.4 API contract

| File | Content | Made by |
|---|---|---|
| `docs/contracts/openapi.json` | all `/v1` routes, bodies, error body, bearer login | `app.openapi()` in an export command, no server needed |
| `docs/contracts/sse-events.json` | JSON Schema (2020-12) of the eight events of [6.2](06-interfaces-and-contracts.md#62-sse-event-contract-d5) | the same Pydantic models (`sse_schema.py`, E2-T11) |
| `docs/contracts/examples/` | example answers and recorded streams (`.json`, `.sse`) | written by hand, checked by a backend test against the models |
| `docs/contracts/oasdiff-ignore.txt` | accepted breaking changes, each with a reason | by hand, in the PR |

- **Usable OpenAPI.** Today the api has only `/healthz` and `/readyz`, so the file is empty of product routes. Each `/v1` route needs: a fixed `operation_id`, a response model, the error body of 6.1 for its status codes, and the bearer scheme. FastAPI emits OpenAPI 3.1.0.
- **Events in OpenAPI.** The FastAPI native SSE schema uses `itemSchema`, which `openapi-typescript` 7.13 does not read. So the export adds one component, `ChatEventMap`: an object with one optional property per event name, whose value is the payload. The 200 answer (`text/event-stream`) of `POST /v1/chat` and of the resume route points to it. Then one tool makes all types and one tool checks all changes. It is a map for tools; the real bytes are those of 6.2. ASSUMPTION: `oasdiff` compares this media type; E3-T2 proves it with one test change. If not, the export writes a second small OpenAPI file for the check only.
- **Types.** `openapi-typescript` writes `frontend/src/shared/api/schema.d.ts`, which is committed. CI runs it with `--check`.
- **CI.** In `ci-backend.yml`, job `backend-contract`: export again and fail on a difference; then `oasdiff breaking --fail-on ERR` between the file on the target branch and the new file. In `ci-frontend.yml`, `frontend-static` runs the `--check`. A change in `docs/contracts/` starts the jobs of both sides.
- **Compatibility rules.**
  1. Add first, remove later. A new request field is optional. A field, route or event is removed only when neither the live nor the previous frontend version uses it.
  2. The frontend ignores unknown fields and unknown events, and shows its general text for an unknown code.
  3. "Previous version" = the frontend that was live before the present one in that environment. The manifest names both ([16.3](16-everything-as-code.md#163-who-owns-the-image-digest)).
  4. A check before each deploy uses `git show <sha>:docs/contracts/openapi.json`. Backend deploy: the new contract breaks neither the live nor the previous frontend's contract. Frontend deploy: the contract of the live api has all that the new frontend's contract has. `<sha>` is `api.git_sha` or `spa.git_sha` of the manifest; the backend deploy writes `api.git_sha`.
- So each side deploys alone. Order matters in one case only: a frontend that is built with a new api addition waits until the api with that addition is live. The check stops it with a clear message. The check is strict: it compares contract files, not what the frontend really calls.

### 17.5 API client, error codes, retry, query cache

- `shared/api` wraps `openapi-fetch` (typed paths and bodies from `schema.d.ts`) around one `apiFetch(path, init)`. All calls are relative to `apiBasePath` of `config.json` on the page origin.
- `apiFetch` adds `Authorization: Bearer <id_token>`, and gives every failure as one `ApiError {status, code, retryable, requestId?, retryAfterS?}`. `requestId` comes from the `X-Request-Id` response header, else from the body. A body that it cannot read gives the client-only code `UNREADABLE`; a failed connection gives `NETWORK`. The edge bodies 413 and 404 have no `request_id` ([6.1](06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront)); that is normal.

| Code or case | What the user sees | Automatic retry |
|---|---|---|
| `UNAUTHENTICATED` 401 | nothing, or the signed-out screen | one token refresh, then the same request once; then sign out |
| `FORBIDDEN`, `NOT_FOUND`, `WRONG_CELL`, `UNREADABLE`, unknown code | general error | none |
| `INPUT_TOO_LONG` 413 | "Your message is too long. Shorten it and send it again." | none |
| `RATE_LIMITED` 429 | wait time from `Retry-After`; the button is off until then | none |
| `BUSY` 429 | "The service is busy. Try again shortly." | none |
| `IDEMPOTENCY_KEY_REUSED` 409 | general error; it is a bug, so it is reported | none |
| `NETWORK`, `UNAVAILABLE` 503, 502, 504 on a `GET` | general error after the retries | 2 times, after 1 s and 2 s |
| the same on `POST` or `DELETE` | general error with a Retry button | none (chat: 17.6) |

- A budget that is used up is not an error: the api answers from the cache or with passages only.
- **Query cache** (TanStack Query): keys `['me']`, `['conversations']`, `['conversations', id, 'messages']`; the lists use the `cursor` of 6.1. `staleTime` 30 s (ASSUMPTION). A finished turn refreshes the list and the messages of its conversation. A delete removes the conversation from the cache after the 204. Logout clears the whole cache. The cache is never written to disk.

### 17.6 SSE client and stream state

A browser `EventSource` cannot `POST` or send `Authorization`, so the client reads the stream with `fetch` and `eventsource-parser`. `features/chat` holds a pure reducer `(state, event) -> state`; a hook owns the connection. States: `submitting`, `streaming`, `resuming`, `done`, `refused`, `failed`, `stopped`.

1. Each submit sends `POST /v1/chat` with a new UUID in `Idempotency-Key`. `conversation_id` from `meta` goes with every later turn.
2. **Sentence gate.** The api sends a `delta` only after the verifiers pass. The client adds it as final text and never edits it. A `citation` belongs to the `delta` with the same `sentence`.
3. `: ping` lines are ignored, but they count as a sign of life. No byte for 45 s (three pings, ASSUMPTION) means that the connection is lost.
4. **Connection lost after `meta`:** `GET /v1/chat/{turn_id}/events` with `Last-Event-ID`; at most 3 tries after 1, 2 and 4 s (ASSUMPTION); never a second `POST`. Ignore an event whose id is not greater than the last one. If all tries fail: client code `CONNECTION_LOST` with a Retry button.
5. **`POST` fails with no answer** (network): one more `POST` with the same `Idempotency-Key`. The api then returns the resume stream of that turn. The same holds when the stream ends before `meta`.
6. **`error` event with `retryable: true`:** no automatic retry. The Retry button sends a new `Idempotency-Key` and replaces the failed text.
7. **HTTP error answer:** no automatic retry; the code and `Retry-After` go to the notice. The one exception is the 401 rule of 17.5, with the same key.
8. **Stop or leave the page:** the client stops reading. The turn goes on in the api and is saved and paid, so the Stop button says "Stop showing", and the saved answer shows when the messages load again.
9. **Steps (ADR-081).** The turn state holds `steps[]`, one entry per `stage`; a later `status` of the same stage updates it. The screen shows them as a list above the answer: name, a check mark or other state sign with text, time, and the facts, for example "Searched the documents: 30 passages, 0.2 s". The list is open while the answer is made. When the first sentence shows, it closes to one line, "6 steps, 3.2 s", that the user can open again (native `<details>`). A saved answer shows its saved steps, closed. The steps are the fixed functions of [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9), not thoughts of the model: the answer call runs without reasoning, and a text that did not pass the verifiers never shows.
10. After `done`, `refusal` or a failure the client refreshes the messages. The live answer stays on the screen until the saved one is there.

Feedback needs the id of the message. `meta` gets one more field, `message_id`: the api makes the id at the start of the turn (contract target, E2-T11). A saved answer comes back as one text with a numbered source list; the marker after each sentence exists only in a live answer, because the saved message has no sentence borders ([5.3](05-data-model-and-storage.md#53-tables)).

### 17.7 Login and tokens

Cognito managed login, Authorization-code with PKCE, public client, no secret ([8.2](08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042)).

1. The sign-in button makes a verifier, an S256 challenge and a random `state`, stores verifier, state and the wanted path in `sessionStorage`, and goes to `<domain>/oauth2/authorize`.
2. `/callback` checks `state`, deletes the three values, and exchanges the code with `fetch` at `<domain>/oauth2/token`. Cognito allows this browser call only for public clients that use the code grant with PKCE ([docs](https://docs.aws.amazon.com/cognito/latest/developerguide/troubleshooting.html)). The wanted path must start with one `/` and stay on this origin, else `/` is used.
3. ID, access and refresh token stay in a variable in `features/auth`. Never in `localStorage`, `sessionStorage`, cookies, the query cache, logs or reports.
4. A refresh runs 60 s before the end, one at a time for all callers. With refresh token rotation on, the client replaces its refresh token with each answer. Refresh token life 1 day (ASSUMPTION; `edge` stack sets it; the default is 30 days).
5. A page reload loses the tokens: the user sees `/login` and signs in again. While the Cognito session cookie lives (one hour by default) this needs no password. There is no hidden iframe: the docs do not confirm it.
6. Logout: clear the tokens and the query cache, call `/oauth2/revoke` once (best effort; CORS there is UNCONFIRMED), then go to `<domain>/logout` with `client_id` and `logout_uri`.
7. Redirect addresses are not in the config: they are `<page origin>/callback` and `<page origin>/login`. Both must be registered in the app client for each environment and for `http://localhost:<port>`.
8. The frontend never uses a token claim to allow something. It shows name and role from `GET /v1/me`.

### 17.8 Design system and accessibility

- `shared/ui/tokens.css`: CSS custom properties for colour, space, type size, radius and focus ring. Components use CSS Modules and only these tokens. No CSS framework and no component library: about nine base components are needed.
- Base components: `Button`, `TextArea`, `Banner`, `Panel` (native `<dialog>`), `ConfirmDialog`, `StatusLine`, `List`, `ExternalLink`, `Skeleton`.
- **Style (ADR-080):** [design-system.md](../design-system.md), the Claude style with the project rules at its end. The project rules win over the rest of that file. `tokens.css` holds its values.
- **Screen references:** the layout follows the Claude chat (list at the left, one centre column, question box at the bottom); sources follow [NotebookLM](https://support.google.com/notebooklm/answer/16179559?hl=en) (a click on a number opens the exact quote).
- Target WCAG 2.2 level AA: all actions by keyboard, visible focus, contrast 4.5:1 for text, no meaning by colour only, text can grow to 200%, motion off with `prefers-reduced-motion`.
- The answer is a region with `role="log"`: a screen reader hears each new sentence once. Focus stays in the question box. A citation marker is a button with a name such as "Source 2". Closing the panel returns the focus to its marker.
- Tests: `axe-core` on each base component and notice in vitest; `@axe-core/playwright` on each screen; one unit test calculates the contrast of the token pairs, because jsdom cannot. Automatic tests find only a part of the problems, so E3-T13 has a short keyboard check by hand.
- `eslint-plugin-jsx-a11y` is not used: it has no support for ESLint 10.

### 17.9 Security headers, CSP, sanitizing

A CloudFront response headers policy, made in the `edge` stack, is on the default behavior and on `/v1/*`:

| Header | Value |
|---|---|
| `Content-Security-Policy` | `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self' https://<cognito domain>; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` |
| `Strict-Transport-Security` | `max-age=31536000` (not in local http) |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `no-referrer` |
| `Permissions-Policy` (custom header) | `camera=(), microphone=(), geolocation=()` |

- The login redirect is a page change, not a `fetch` or a form, so it needs only the Cognito domain in `connect-src` for the token and revoke calls. The limit for the CSP value is 1,783 characters; this one is far below.
- No `'unsafe-inline'`: `index.html` has no inline script or style, and Vite runs with `build.assetsInlineLimit: 0`, so it makes no `data:` files.
- The CSP holds the Cognito domain of the environment, so it is set by Terraform and is not in `index.html`. The local nginx sends the same headers; a test in `tests/infra` compares the two lists.
- UNCONFIRMED: that CloudFront adds these headers to error answers too. The frontend smoke check reads them with `curl` on `/`, a deep link and a missing file.
- **Model text is untrusted.** `react-markdown` without raw HTML, with a fixed list of allowed elements: paragraphs, lists, bold, italic, code, links. No images. Only `https:` links, with `rel="noopener noreferrer"`. Titles, quotes and source text are plain text. `dangerouslySetInnerHTML` is forbidden by lint.
- npm packages: `npm ci` from the lock file, `npm audit` and trivy in `ci-security.yml`.

### 17.10 `config.json`, build once, cache rules

- `npm run build` makes one zip for all environments: `releases/spa/<git sha>.zip`. No `VITE_*` value goes into it. If the zip of a sha exists, it is not built again. The manifest keeps the sha and the SHA-256 of the zip, and a deploy checks both.
- Environment values come at run time from `/config.json`, which the deploy writes from the Terraform outputs of `edge` and `core`:

`{"environment": "demo", "apiBasePath": "/v1", "cognito": {"domain": "https://...", "clientId": "..."}, "release": "<git sha>"}`

- None of these values is secret. The app loads the file before the first render with `cache: "no-store"` and checks each field. If it is missing or wrong, a plain page says that the app cannot start. There is no built-in default.

| Object | `Cache-Control` | Why |
|---|---|---|
| `/assets/*` (name has a hash) | `public, max-age=31536000, immutable` | the name changes with the content |
| `/index.html` | `no-cache` | each visit asks for the present one |
| `/config.json` | `no-store` | it is changed by a deploy and never cached |
| `/v1/*` | `no-store` from the api; CloudFront caching off | personal data |

The cache policy of the default behavior has a minimum TTL of 0, because a larger one overrides these headers ([docs](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Expiration.html)).

### 17.11 Deploy and rollback of each side alone

**Frontend** (`deploy-frontend.yml` -> `_deploy` with scope `spa`):
1. Check the gate report (prod only), the contract (17.4) and the checksum of the zip.
2. Upload `/assets/*`. Old files stay, so an open browser tab can still load its parts.
3. Write `config.json`, then `index.html` last, then invalidate these two paths.
4. Smoke check: `/` and a deep link give the new `index.html`; `config.json` shows the new release; the headers of 17.9 are there; a missing asset is not 200; `GET /v1/me` without a token gives a JSON 401.
5. Write the manifest: only the `spa` and `spa_previous` parts change.

Rollback: the same workflow with an older manifest version. Time about 5 min (ESTIMATE). A failed smoke check does this by itself. After a rollback `spa_previous` is empty: the bad version is not kept.

With no manifest, or no `spa` part in it (first deploy of an env): the contract check compares the api contract and the frontend contract of this run. There is no previous version, so a failed frontend smoke check only fails the job. In prod, the first `_deploy` of each side writes its own manifest part after a green smoke check; in the demo `env-up` writes it ([16.3](16-everything-as-code.md#163-who-owns-the-image-digest)).

**Backend** (`deploy-backend.yml` -> `_deploy` with scope `backend`, `data` or one service): [14.8](14-delivery-workflows.md#148-release-and-rollback) and [15.6](15-images-and-rollback.md#156-deploy-order-and-limits). It does not touch S3 files. Rollback does not touch the frontend; the contract check of 17.4 also runs for a rollback, because an older api can miss a route that the live frontend needs.

- **Gate report.** In prod both deploys need a green one. `env-up` and `deploy-demo` have no gate ([14.8](14-delivery-workflows.md#148-release-and-rollback)). For the frontend, the report of an older commit counts when `git diff` between that commit and the frontend commit changes only files under `frontend/`; this rule applies to the input `frontend_sha` (ASSUMPTION; else each colour change would need a paid evaluation run). `frontend-gate` must be green on the frontend commit.
- **`frontend_sha`.** Input of `deploy-prod`, `deploy-demo`, `deploy-frontend.yml` and `_deploy` (scopes `spa` and `all`; default = the sha of the report). The first job of `deploy-frontend.yml` calls `_build.yml` for the zip only, in the demo account (ASSUMPTION: role `env-admin` of the demo account). It does nothing if the zip of that sha exists. Prod then copies the zip and compares the SHA-256.
- **Old browser tab.** If a lazy part cannot load (`vite:preloadError`), the app shows "A new version is available" with a reload button. It does not reload alone, because a reload loses the login.
- Old assets are never deleted in v3.4. Limit: the bucket grows by a few MB per release (ESTIMATE). Clean up when it is over 1 GB.

### 17.12 Frontend errors, page speed, link to backend traces

- **Link.** The api drops an inbound `traceparent` ([4.5](04-components-and-responsibilities.md#45-api-modules-container-api)), and this stays: a browser must not choose trace ids. The link is the `X-Request-Id` response header. An error notice shows it as "Reference: ...". A log search for `request_id` gives the line with the `trace_id`, then X-Ray and Langfuse. There is no browser OpenTelemetry.
- **Report route:** `POST /v1/client-events` (login needed), 204 with no body.

| Rule | Value |
|---|---|
| Body | `{"release": sha, "events": [1 to 10 items]}`; unknown fields are refused with 422 |
| `kind: "error"` | `code` (`RENDER`, `UNHANDLED`, `CHUNK_LOAD`, `STREAM_PARSE`, `API`), `error_name` (at most 64 letters), `api_code?`, `frames` (at most 10, form `assets/<file>.js:<line>:<column>`), `route` (the pattern, such as `/c/:conversationId`), `request_id?`, `turn_id?` |
| `kind: "vital"` | `name` (`LCP`, `INP`, `CLS`), `value`, `route` |
| Never sent | error message text, question, answer, URL with ids, user name, token. An error message can hold user text, so only name and position go out |
| Limits | body 16 KB (as all `/v1/*`); fuse group "other" ([8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)); 10 per minute per user after the token check, `RATE_LIMIT_CLIENT_EVENTS_PER_MIN` (ASSUMPTION), Valkey key `fa:rl:ce:{tenant_id}:{user_id}:{minute}` |
| Over the limit | 429; the client drops the events and does not retry |
| Client side | at most 20 events per page load, the same error once; sent when the page is hidden, with `fetch` and `keepalive` |
| Server side | one structured log line `client_event` per event with `tenant_id` and `user_hash`; no database write, no new CloudWatch metric or alarm. The dashboard gets one saved log query |

- Errors before login are not reported: an open route would invite abuse. Accepted.
- E3-T11 builds both parts, the api route too. This is the only E3 ticket that changes `backend/src`, apart from the contract export in E3-T2.
- **Source maps** are built as `hidden`. They are not in the zip; they go to `releases/spa/<sha>-maps.zip` in the private persist bucket. A small script turns a frame into a source line.
- **Page speed targets** at the 75th percentile: LCP 2.5 s, INP 200 ms, CLS 0.1 ([web.dev](https://web.dev/articles/vitals)). In CI: the first JavaScript load is at most 200 KB gzip (ASSUMPTION).

### 17.13 Local container and compose

- `frontend/Dockerfile`: stage 1 builds with Node, stage 2 is `nginx/nginx-unprivileged` (stable, pinned by digest), user 101, port 8080, read-only root with a small `/tmp` volume. It is for local use and CI only, is scanned by trivy, and never goes to ECR.
- nginx does the CloudFront jobs: files with the cache rules of 17.10, `/index.html` for a path without a dot, the headers of 17.9, `/config.json` from environment variables, and `/v1/` to `http://api:8000` with `proxy_buffering off` and a 65 s read timeout. It sets `CloudFront-Viewer-Address` itself and refuses bodies over 16 KB with the JSON body of 6.1.
- `add_header` lines in a `location` replace those of the level above, so one include file holds the headers and each `location` includes it.
- Compose service `frontend`: host port `127.0.0.1:${FRONTEND_HOST_PORT:-8080}`, starts when `api` is healthy. Profile `local-auth` adds `mock-login`, the login part of `frontend/mock-api`: it signs tokens with a key made at start and serves its JWKS; the api then reads `COGNITO_JWKS_URL` from it. `mock-login` shares the network of the `api` container (`network_mode: "service:api"`) and listens on port 9100, which the override file `docker-compose.local-auth.yml` publishes on `127.0.0.1` for the `api` container. So `COGNITO_JWKS_URL` and `cognito.domain` use `http://localhost:9100`, and the URL check of the api does not change. This profile exists only in compose and CI.
- Daily work: `npm run dev` (Vite) with a proxy for `/v1` to the api or to the mock api.

### 17.14 Tests and coverage

| Kind | Tool | What | CI job |
|---|---|---|---|
| Static | ESLint, `tsc --noEmit`, types `--check` | rules of 17.2, contract types | `frontend-static` |
| Unit | vitest | reducer, SSE parser, PKCE, error mapping, config check, contrast | `frontend-unit` |
| Integration | vitest, Testing Library, jsdom, mock api | a screen with real client code against the mock api: chat, resume, refusal, 401, delete | `frontend-integration` |
| Build | Vite | zip, no source map inside, size limit | `frontend-build` |
| Browser | Playwright (Chromium) | login, streamed answer, refusal, 401, history, accessibility, against the container and the mock api | `frontend-e2e` (from E3-T13) |
| All passed | | runs with `always()` | `frontend-gate` |

- **One mock api** (`frontend/mock-api`, plain Node, no package) serves vitest, Playwright and `npm run dev`. It plays the files of `docs/contracts/examples/`, with delays, drops and errors that the test chooses by the question text. Because the backend tests check these files, the mock cannot drift from the api. MSW is not used: a stream with delays must also work in Playwright, so the Node server is needed anyway.
- Coverage (v8): 80% of lines from E3-T1, unit and integration together; 90% of changed lines in a PR (ASSUMPTION). The limits never go down. Generated types do not count.
- Runs against the real api: E9-T1 (local), E9-T2 (AWS), E9-T5 (previous frontend with the present api, and each side deployed and rolled back alone).

### 17.15 Left out, and why

| Left out | Why | Look again when |
|---|---|---|
| Next.js, server rendering | the app is behind a login; static files need no server | public pages are needed |
| Global store (zustand, Redux) | the query cache and one reducer are enough | two features must share client state |
| Component library, Tailwind | about nine components | more than 25 components |
| MSW, `oidc-client-ts`, axios | the mock server, about 150 lines of login code and `fetch` do it | a second login method |
| Browser OpenTelemetry, Sentry | cost, CSP and privacy; `request_id` is enough | errors cannot be explained with it |
| Tokens that survive a reload | tokens in memory only is a rule | users complain about the extra click |
| Frontend service on ECS | static files need no server | - |
| Offline mode, translations, dark theme | nobody asked | a request |
| Second git repository | one person works on both sides | a second team |
| Admin, escalation and quarantine screens | no api routes in the arch | the routes are decided |
