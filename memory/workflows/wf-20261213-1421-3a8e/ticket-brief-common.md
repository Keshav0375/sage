# Common brief for v3 ticket writers (plan step, attempt 2)

Project root: /Users/keshav/Projects/sage/context/finadvisor
Binding inputs (read only the sections you need, by heading):
- epic/plan.md: section 1 (lanes), 2 (phases), 3 (your lane's table = the ONLY ticket list; keys, titles, sizes, depends_on, slice-1 flag), 6 (planner decisions P1..), 7 (conditional work)
- arch/deep-dive/*.md and arch/decision-logs.md (ADR-040..053 are v3), library/research/r5/decision-v3.md (D1..D28)
- memory/workflows/wf-20261213-1421-3a8e/plan-pins.md (version pins: Kong 3.9.5, RDS PG 17.12, etc.)
- Skill boss:layout for the ticket and epic frontmatter format.

Format: copy exactly the shape of these finished examples:
- epic: epic/E15-llm-gateway/epic.md (frontmatter key/title/phase/phase_name/repo/status/depends_on/arch_refs/issue/updated; sections Goal, Scope, ADRs, Exit criteria)
- ticket: epic/E15-llm-gateway/tickets/E15-T6-budget-guard-ledger-export.md (frontmatter key/title/epic/repo/size/status/depends_on/arch_refs/issue/branch/pr/updated; sections Summary, Description (with quoted "Why" from arch), Acceptance criteria)
File name: tickets/<KEY>-<short-kebab-slug>.md. updated: "2026-12-15". repo: "FinAdvisor". issue: null for new tickets.

Rules:
- One file per row of your lane's section-3 table, no more, no less. Keys, size and depends_on exactly as the table says.
- Acceptance criteria are failing checks a verifier can run: Given/when/then with a named test file::test or a command + expected output. Spikes: AC = a committed result note + ADR addendum with the measured numbers, and the fallback chosen if it fails.
- arch_refs: anchors must resolve. Anchor = GitHub slug of the actual heading in that file (lowercase, drop punctuation except hyphens, spaces to hyphens; e.g. "## 12.3 Model routing (D2, ADR-043)" -> "#123-model-routing-d2-adr-043"). Grep the heading before you write it. ADRs as "decision-logs.md#adr-0NN".
- v3 is AWS (ECS, RDS, CloudFront, Cognito, S3). Nothing names GCP/Cloud Run.
- Moved v2 tickets already in your folder: KEEP the file name, key, issue, status, branch, pr. Rewrite only epic, title/body/arch_refs/depends_on as plan.md section 3 states for that row. Do not delete them.
- Write each file as soon as it is ready (usage limits may cut you off). Write epic.md first.
- Do not publish to GitHub. Do not touch other epics.
- Final report via SubagentHandback, <= 10 lines: files written, any anchor you could not resolve, any arch gap.
