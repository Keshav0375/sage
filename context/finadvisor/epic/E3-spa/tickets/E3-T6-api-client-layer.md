---
key: "E3-T6"
title: "API client layer: token, error codes, retry rules, query cache"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T2", "E3-T5"]
arch_refs: ["deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/17-frontend.md#174-api-contract", "deep-dive/17-frontend.md#175-api-client-error-codes-retry-query-cache", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront"]
issue: {"repo":"Keshav0375/FinAdvisor","number":519,"id":7324012931,"node_id":"I_kwDOSfd6OM8AAAABtIuRgw","url":"https://github.com/Keshav0375/FinAdvisor/issues/519"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
One typed API client gives every screen the same token handling, the same error type, the same retry rules and one query cache.

## Description
Why: "`apiFetch` adds `Authorization: Bearer <id_token>`, and gives every failure as one `ApiError {status, code, retryable, requestId?, retryAfterS?}`" (17.5). "Server data is only in the query cache" (17.2). No zustand is used.

Build in `frontend/src/shared/api/`:
1. `client.ts`: `openapi-fetch` with the paths and bodies of the generated `schema.d.ts` (E3-T2), on top of `apiFetch` (E3-T5). All paths are relative to `apiBasePath` of `config.json`.
2. `ApiError`: `apiFetch` throws it for every failure. `code` and `retryable` come from the body `{"error": {"code", "message", "request_id", "retryable"}}` (06 6.1). `requestId` comes from the `X-Request-Id` header, else from the body. `retryAfterS` comes from `Retry-After`. A body that cannot be read (HTML, empty, other JSON) gives `UNREADABLE`, not retryable. A failed connection gives `NETWORK`, retryable. The edge bodies 413 and 404 have no `request_id`; that is normal. An aborted request is not an `ApiError`.
3. Retry: a `GET` that fails with `NETWORK`, `UNAVAILABLE`, 502, 503 or 504 is sent 2 more times, after 1 s and 2 s. `POST` and `DELETE` are never sent again by this rule. All other codes: no retry. The only other repeat is the 401 rule of E3-T5. A caller can turn the retry off (`retry: false`; E3-T7 uses it for resume). The query library does not retry again on its own.
4. `apiFetch` returns a stream response without reading its body.
5. `queryClient.ts`: TanStack Query client. Keys `['me']`, `['conversations']`, `['conversations', id, 'messages']`; lists use the `cursor` of 06 6.1. `staleTime` 30 s (ASSUMPTION of 17.5). Logout clears the whole cache. The cache is never written to disk. `useMe()` lives here.
6. `app` adds the query provider and connects `setTokenSource()` and the logout clear.

Out of scope: error texts and notices (E3-T9), chat stream (E3-T7), conversation hooks and delete (E3-T10), error reports (E3-T11), live run: E9-T2.

## Tests
- Unit: `frontend/src/shared/api/apiError.test.ts`, `frontend/src/shared/api/retry.test.ts`, `frontend/src/shared/api/queryClient.test.ts`
- Integration: `frontend/src/shared/api/apiClient.int.test.tsx` (a component with the real client and the mock api)

## Acceptance criteria
- [ ] Given a JSON error body, then `ApiError` holds `status`, `code`, `retryable`; `requestId` is the `X-Request-Id` header, else the body value; `Retry-After: 12` gives `retryAfterS: 12` (`apiError.test.ts::test_error_fields`).
- [ ] Given a 413 `INPUT_TOO_LONG` and a 404 `NOT_FOUND` without `request_id`, then both codes are kept, not retryable; given an HTML, an empty and an other-JSON body, then `UNREADABLE`; given a failed connection, then `NETWORK` (`apiError.test.ts::test_edge_and_unreadable`).
- [ ] Given a `GET` with 503 each time, then 3 requests are made, at 0 s, 1 s and 3 s (fake timers); given `POST` and `DELETE`, 1 request; given 403 or 429, 1 request; given `retry: false`, 1 request (`retry.test.ts::test_get_only_retry`).
- [ ] Given the query client, then the three key shapes and `staleTime` 30000 are set, its own retry is off, and logout empties the cache (`queryClient.test.ts::test_keys_and_clear`).
- [ ] Given the mock api, then a component with `useMe()` shows the name, the request has the bearer header, and one 401 leads to one refresh and the same data (`apiClient.int.test.tsx::test_me_with_refresh`).
- [ ] Given a `GET` that fails once and then works, then the data shows with no error (`apiClient.int.test.tsx::test_get_recovers`).
- [ ] `npm run typecheck`, `npm run lint` and `npm run test` exit 0; the coverage limit holds.
