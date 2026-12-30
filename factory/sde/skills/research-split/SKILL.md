---
name: research-split
description: How to split one FinAdvisor ticket into research parts that together cover its code, design and current library docs.
---

# Split a ticket into research parts

For the researcher and every research-part. Reading code: `sde:research-code`. Reading design and
library docs: `sde:research-docs`. Where things live: `sde:finadvisor-map`.

## Start from the ticket

1. Read the ticket file in `context/finadvisor/epic/<epic folder>/tickets/`: Summary, Description,
   Tests, Acceptance criteria, `arch_refs`, `depends_on`. Read the epic's `epic.md` for the lane.
2. Write one question per acceptance criterion: "what exists today, and what must change for this
   criterion to pass?" A criterion with no question is a gap in the split.
3. A spike ticket (`type: spike`) follows `sde:spike`.

## Cut into parts

One part answers one question that can be answered without the others. Use these seams; each has
its own code and its own owner doc:

| Part | Code (backend or repo) | Design owner |
|---|---|---|
| schema, RLS, grants | `backend/migrations/`, `backend/src/db/` | `context/finadvisor/arch/deep-dive/05-data-model-and-storage.md#53-tables` |
| retrieval | `backend/src/retrieval/` | `context/finadvisor/arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md#512-vector-index-fts-and-the-hybrid-statement-d12` |
| model calls, answer flow | `backend/src/llm_gateway/` (built by E2-T6) | `context/finadvisor/arch/deep-dive/12-ai-system.md#121-components-and-interfaces` |
| HTTP, auth, contracts | `backend/src/api/`, `backend/src/auth/` | `context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront` |
| Kong | `kong/` (built by E2-T5) | `context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054` |
| frontend | `frontend/` (built by E3-T1) | `context/finadvisor/arch/deep-dive/17-frontend.md#172-module-tree-and-import-rules` |
| CI, compose, Terraform | `.github/`, `docker-compose.yml`, `terraform/` (built by E7-T3) | `context/finadvisor/arch/deep-dive/16-everything-as-code.md#162-what-is-code` |
| tests and guards | `backend/tests/`, `tests/ci/` | `docs/testing.md`, `docs/ci.md` |

Always add a part for tests and repo guards: which existing tests fail after the change
(`sde:research-code`, "Guards"). Add a docs part only when the ticket uses a library, service or
version the repo does not use yet.

## Depth and size

- At least 2 research-part agents per ticket, started in one message.
- A part that needs more than one area, or more than about 15 files, is split again into
  research-parts; a single lookup (find a symbol, quote a section) goes to a reader.
- Give each child: the question, the exact paths or anchors to start from, and the answer shape.
- Do not send two children to the same files with the same question.
- A part that depends on another part's answer runs after it, not beside it.

## What comes back

Each part writes `.epic/finadvisor/<epic folder>/<KEY>/research/<part>.md` in the shape its agent
file gives. Ask in the header for evidence as `path:line` (worktree) or `file.md#anchor` (arch),
for what must not change, and for drift where code or `CLAUDE.md` disagrees with the arch.

## Merge

`research.md` (headings in the researcher's agent file) merges the parts, it does not concatenate
them. Where two parts disagree, check the source yourself or send one reader; do not keep both.
Test names come from the ticket's Tests list. A choice the sources do not settle is written with
its reason under Decisions; nobody is asked.
