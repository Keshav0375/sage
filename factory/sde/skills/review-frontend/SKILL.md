---
name: review-frontend
description: How to review a FinAdvisor frontend diff for borders, contract use, stream behaviour, safety, style and accessibility.
---

# Review: frontend

Rules: `sde:code-frontend`. Commands and browser checks: `sde:test-ui`.

## Probes

| Check | How | Evidence |
|---|---|---|
| Borders | `npm run lint`; grep for `eslint-disable`, `import(` outside `src/app` (built by E3-T1), feature-to-feature imports | import line |
| Contract | `npm run types:check`; hand-written response types; a field the contract does not have | type and contract line |
| Unknown input | unknown event, field and error code | screen that breaks |
| Stream states | drop before and after `meta`, `error` retryable, refusal, degraded, stop, leave page | double `POST`, lost or edited sentence, stuck spinner |
| Effects | cleanup of streams, timers and listeners; stale closure over state | the leak after route change |
| Tokens | grep `localStorage`, `sessionStorage`, `document.cookie`, `console.` near token code | the write |
| Untrusted text | render `<script>`, `<img onerror>`, `javascript:` link in answer, title, quote | it runs or loads |
| CSP | build, then inline script, style or `data:` in the output; a new external host | file in `dist` |
| Config | `VITE_` values or hard-coded environment URLs | line |
| Tokens of style | raw colours or pixel values outside `tokens.css`; coral or a Claude or Anthropic name | line |
| Accessibility | keyboard walk, focus order and return, names of icon buttons, contrast test, axe | screen, element, rule |
| Four states | loading, empty, error with Retry, data | missing state |
| Width | 320 px and wide | sideways scroll, hidden question box |
| Bundle | size check of the build | size before and after |
| Privacy of reports | fields sent to `/v1/client-events` | field outside the whitelist |

## Severity

blocker: script from model text runs; token persisted or sent elsewhere; unverified text shown;
the chat cannot be used by keyboard. fix: broken state, contract drift, border rule, style
token, missing test of a new branch.

## Evidence

The action in the browser or the test id, what you saw, what the arch says. A screenshot path
for visual findings.

## Not a finding

- A marker missing in a saved answer (saved messages have no sentence borders, arch 17.6).
- Login asked again after a reload (tokens are in memory on purpose).
- No dark theme, translations, offline mode, server rendering or component library.
- Old hashed assets kept after a deploy.
- Taste in layout that follows the tokens and the project rules.
- Missing admin or quarantine screens: no api routes exist.
