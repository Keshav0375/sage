---
name: pick
description: Pick the UI look and feel for a project from VoltAgent/awesome-design-md (130+ DESIGN.md style analyses — Linear, Stripe, Vercel, Notion...) and save it as the binding context/<p>/arch/design-system.md. Builder agents then code UI to its tokens and reviewers check against it. Trigger /design-md:pick <project> [style], or any ask about a product's visual style, design tokens or design system.
---

# Pick a design system

The design-thinking step for UI. The boss routes UI look-and-feel asks here (capability `ui` in
`context/policy.json`); `boss:designer` owns it inside a workflow.

## Steps
1. **Frame.** Read `context/<p>/arch/architecture.md` (users, product type, frontend stack) and any
   UI notes in `state.md`. Write 3 lines: who uses the UI, the feel it needs (dense data tool,
   marketing site, consumer app...), light/dark needs.
2. **Shortlist.** `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/design_md.py list`. Pick 3 styles that fit
   the frame, one line of reason each. When Keshav named a style, use it and skip to step 4.
3. **Choose.** Read the top of each shortlisted DESIGN.md
   (`https://raw.githubusercontent.com/VoltAgent/awesome-design-md/main/design-md/<style>/DESIGN.md`) and pick
   one by fit to the frame: data density, contrast, type scale, component set. Keshav decides only
   when two fit equally — then ask with `mcp__boss__approval` and the two options.
4. **Save.** `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/design_md.py get <style> --out context/<p>/arch/design-system.md`.
   Add the row to `context/<p>/library/index.md` (id, title, the printed URL, `design-md`, today,
   MIT, `arch/design-system.md`).
5. **Adapt.** Append a `## Project rules` section to `design-system.md`: the product's own name
   (never the source brand's), fonts swapped for free ones when the source font is proprietary,
   and how the tokens map to the frontend stack (CSS variables, Tailwind theme, ...).
6. **Record.** Add an ADR with `/researcher:decide` ("UI design system: <style>") with the frame,
   the shortlist and why the others lost.

## What builder agents do with it
- `builder:fetcher` quotes `arch/design-system.md` in the context pack of every UI ticket.
- `builder:editor` uses only its tokens for color, type, spacing, radius and shadow.
- `builder:code-reviewer` (design lens) flags UI values that are not from it.

## Reply
The chosen style, the file path, the ADR title, one line per rejected style.
