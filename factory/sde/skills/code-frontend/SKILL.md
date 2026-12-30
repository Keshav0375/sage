---
name: code-frontend
description: Rules for the FinAdvisor React frontend, its module borders, API and stream client, login and visual style.
---

# Frontend code

`frontend/` (built by E3-T1) is a system apart: React 19, TypeScript strict, Vite, plain CSS
Modules. It shares no code with `backend/`; the only link is `docs/contracts/` (built by E3-T2).
Tests: `sde:test-ui`. Versions:
`context/finadvisor/arch/deep-dive/11-tech-stack.md#111-runtime-and-application`.

## Modules (`context/finadvisor/arch/deep-dive/17-frontend.md#172-module-tree-and-import-rules`)

- `src/app` -> `src/features/*` -> `src/shared` (built by E3-T1); a feature never imports another feature; `app`
  imports a feature only through its `index.ts`; `@/` across folders; `import()` only in `app`.
- One component per file with its CSS Module and test beside it. No `any`. No global store:
  server data lives in the query cache, stream state in `chat`.
- Add no package the arch does not list; no component library, Tailwind, axios or MSW
  (`context/finadvisor/arch/deep-dive/17-frontend.md#1715-left-out-and-why`).

## API and stream

- Types come from `openapi-typescript`; never hand-write a response type. All calls go through
  the one `apiFetch`, which gives `ApiError`; unknown codes show the general text; no automatic
  retry on `POST` or `DELETE`
  (`context/finadvisor/arch/deep-dive/17-frontend.md#175-api-client-error-codes-retry-query-cache`).
- Stream: `fetch` plus `eventsource-parser`, a pure reducer. A new `Idempotency-Key` per submit;
  resume with `Last-Event-ID`, never a second `POST` after `meta`; a released sentence is never
  edited; Stop says "Stop showing"
  (`context/finadvisor/arch/deep-dive/17-frontend.md#176-sse-client-and-stream-state`).
- Ignore unknown events and fields.

## Login and safety

- PKCE; tokens only in memory, never in storage, cookies, cache or logs; no permission decided
  from a token claim
  (`context/finadvisor/arch/deep-dive/17-frontend.md#177-login-and-tokens`).
- Model text is untrusted: `react-markdown` without raw HTML, allowed elements only, `https:`
  links with `rel="noopener noreferrer"`, no images, no `dangerouslySetInnerHTML`. No inline
  script or style; the CSP has no `'unsafe-inline'`
  (`context/finadvisor/arch/deep-dive/17-frontend.md#179-security-headers-csp-sanitizing`).
- Environment values come from `/config.json`, never `VITE_*`
  (`context/finadvisor/arch/deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules`).
- Error reports send names and positions, never message text or content
  (`context/finadvisor/arch/deep-dive/17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces`).

## Screens and style

- Routes: `/`, `/c/:conversationId`, `/login`, `/callback`, not-found. Each data view has
  loading, empty, error with Retry, and data. One layout from 320 px; no sideways scroll
  (`context/finadvisor/arch/deep-dive/17-frontend.md#173-routes-and-screens`).
- Colour, space, type, radius and focus come from tokens in `frontend/src/shared/ui/tokens.css`
  (built by E3-T3).
  Teal accent `#1f6f63`, Inter from own files, light theme only, name FinAdvisor only
  (`context/finadvisor/arch/design-system.md#project-rules`, which wins over the rest of that
  file).
- WCAG 2.2 AA: keyboard, visible focus, contrast 4.5:1, no meaning by colour alone, reduced
  motion; the answer region has `role="log"`
  (`context/finadvisor/arch/deep-dive/17-frontend.md#178-design-system-and-accessibility`).
- Steps and sources as in ADR-081 and ADR-080: real steps with time and counts; a click on a
  number opens the exact quote.
- First JavaScript load at most 200 KB gzip (ASSUMPTION).
