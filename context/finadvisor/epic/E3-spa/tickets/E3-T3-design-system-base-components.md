---
key: "E3-T3"
title: "Design system: tokens, base components, accessibility tests"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T1"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/17-frontend.md#178-design-system-and-accessibility", "deep-dive/17-frontend.md#179-security-headers-csp-sanitizing", "deep-dive/17-frontend.md#1714-tests-and-coverage"]
issue: {"repo":"Keshav0375/FinAdvisor","number":517,"id":7324011544,"node_id":"I_kwDOSfd6OM8AAAABtIuMGA","url":"https://github.com/Keshav0375/FinAdvisor/issues/517"}
branch: null
pr: null
updated: "2026-12-27"
---

## Summary
`frontend/src/shared/ui/` has design tokens and nine accessible base components, proven by unit, integration, axe and contrast tests.

## Description
Paths are in the FinAdvisor repo. This implements arch 17.8: "CSS custom properties for colour, space, type size, radius and focus ring. Components use CSS Modules and only these tokens. No CSS framework and no component library".

- `shared/ui/tokens.css`: the custom properties. The values come from [design-system.md](../../../arch/design-system.md) (ADR-080): the Claude style with the project rules at its end (cream background, Inter, teal accent). The project rules win. A later change of style changes this file only.
- Components, each with a CSS Module:

| Component | Contract |
|---|---|
| `Button` | native `<button>`, `type="button"` by default, `disabled`, variant |
| `TextArea` | native `<textarea>` with a visible label and an error text linked by `aria-describedby` |
| `Banner` | a notice with a tone and text; an error uses `role="alert"`; the meaning is never colour only |
| `Panel` | native `<dialog>`, title, close button, `Escape` closes; closing returns the focus to the element that opened it |
| `ConfirmDialog` | on `Panel`; confirm and cancel; focus starts on cancel (ASSUMPTION) |
| `StatusLine` | `role="status"`, short progress text |
| `List` | native list with an empty text |
| `ExternalLink` | only `https:` addresses become a link, with `rel="noopener noreferrer"`; any other address renders as plain text |
| `Skeleton` | grey blocks in the shape of the content; variants `text`, `list` and `screen`; `aria-hidden`, the parent has `aria-busy="true"` and a `StatusLine` says "Loading"; shows only after 200 ms (ASSUMPTION); sizes come from CSS classes, never an inline style (CSP); no movement with `prefers-reduced-motion` |

- `shared/ui/index.ts` exports them. The components hold no server data and import nothing from `features` or `app`.
- WCAG 2.2 AA: all actions by keyboard, visible focus, contrast 4.5:1 for text, text can grow to 200% (use relative units), motion off with `prefers-reduced-motion`.
- CSP (17.9): no inline `style` attribute or `<style>` tag. `eslint-plugin-jsx-a11y` is not used.
- Tests use `axe-core` (exact pin). jsdom lacks `showModal`, so the test setup file adds a small stand-in.

Out of scope: screens and layout (E3-T4), markdown (E3-T8), `@axe-core/playwright` and the keyboard check by hand (E3-T13).

## Tests
- Unit: `frontend/src/shared/ui/components.test.tsx`, `frontend/src/shared/ui/contrast.test.ts`.
- Integration: `frontend/src/shared/ui/ui.int.test.tsx` (components used together). No mock api: these components make no call, and this ticket does not depend on E3-T2.

## Acceptance criteria
- [ ] `components.test.tsx::test_each_component_renders_with_name` (role and accessible name of the eight visible components; `Skeleton` is hidden from screen readers) and `::test_axe_no_violations` (axe-core on each component, the notice tones too) pass.
- [ ] `components.test.tsx::test_external_link_https_only`: `https://` gives a link with `rel="noopener noreferrer"`; `http:`, `javascript:` and `data:` give plain text and no anchor.
- [ ] `components.test.tsx::test_textarea_error_is_described` and `::test_disabled_button_does_not_fire` pass.
- [ ] `contrast.test.ts::test_token_pairs_meet_4_5` calculates each text and background pair of `tokens.css` and fails below 4.5:1; `::test_components_use_tokens_only` fails on a literal colour in a CSS Module.
- [ ] `ui.int.test.tsx::test_panel_focus_returns_to_opener`: open a `Panel` with the keyboard, close it with the close button and with `Escape`, and the focus is on the opener.
- [ ] `components.test.tsx::test_skeleton_waits_200_ms`: with fake timers nothing shows at 199 ms and the blocks show at 200 ms; the parent is `aria-busy` and "Loading" is in a `role="status"`; there is no inline `style`.
- [ ] `ui.int.test.tsx::test_confirm_dialog_flow`: a button opens `ConfirmDialog`, cancel calls nothing, confirm calls the action once, and a `StatusLine` shows the result.
- [ ] `npm run lint`, `npm run coverage` (at least 80% of lines) and `npm run build` exit 0.
