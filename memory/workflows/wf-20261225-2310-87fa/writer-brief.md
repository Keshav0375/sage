workflow: wf-20261225-2310-87fa  step: tickets  attempt: 1
model: sonnet  effort: medium
goal: No FinAdvisor epic or open ticket asks for Ollama or a local model route; E2-T7 is removed.
done-when: check_plan.py exits 0 (or every remaining line is explained), and no live line in context/finadvisor/epic/ (excluding _v2/) has a banned word.

This edits existing files. Do NOT write new tickets. Repo: /Users/keshav/Projects/sage. Skill section: boss:layout, the ticket frontmatter format.

1. Read rulings.md in this folder first. It is binding.
2. Find hits: `grep -rniE 'ollama|llm/local|LOCAL_DISABLED|qwen|local llm|local model|role .?local|KONG_ONLY_KEYS|four rendered|six routes|both flags|both false|E2-T7|D3[02]\b|100 tickets|12 tickets' context/finadvisor/epic --exclude-dir=_v2`. Read each hit file in full: related counts, "each flag" and test names may not match. Never touch epic/_v2/. In v2-ticket-map.md, `v2-E2-T7` is an old v2 key: leave it.
3. Smallest complete edits:
   - rm context/finadvisor/epic/E2-llm-gateway/tickets/E2-T7-bedrock-adapter-stub.md
   - E2 epic.md: goal text, ticket list, ADR line, test_local.py exit criterion, frontmatter, counts and order (11: T9, T10, T1, T2, T3, T11, T12, T8, T4, T5, T6).
   - E2-T10: remove the /llm/local row, every OLLAMA_* key, and extra_hosts host.docker.internal if only Ollama used it. Five routes, one flag (KONG_OFFLINE_ROUTE_ENABLED), two rendered variants. Keep OPENAI_UPSTREAM_URL and the upstream_url mechanism for the stub.
   - E2-T2: remove role `local` and the out-of-scope mention.
   - KONG_ONLY_KEYS (E2-T10, T2, T11): the mechanism stays; no ticket may rely on E2-T7 to take keys out of it.
   - E2-T3: no Ollama price row, provider value or test text. E2-T5: out-of-scope mention. E2-T6: no `local` exception.
   - E2-T9: remove the Ollama-style route and result row; if the upstream_url behaviour is needed for the OPENAI_UPSTREAM_URL stub, keep that check under that name.
   - E5-T10: remove the Ollama arm. E7-T5, E7-T6: remove OLLAMA_ENABLED from environment and criteria.
   - plan.md: header, epic row, build order, counts, and the note "E2-T7 (local Ollama route) removed 2026-12-25 (D40)". README.md line 18 and counts. The script generates the tables and the critical path row.
   - Keep arch_refs with #adr-055-models-openai-with-ollama-for-local-use.
   - Every criterion stays testable with its named test. Delete text; add no "no Ollama" lines.
   - Set updated: "2026-12-25" on changed files. key, issue, status, branch, pr stay the same.
4. check_plan.py: expected count 100 -> 99. The deleted E2-T7 must show in publish-diff.md as an explicit row to close (#377), and only E2-T7 may be deleted without a failure. Do not weaken other checks. Run with --write, then without; confirm `git diff --stat c9e7d7c` shows only related files.

Limits: write only in context/finadvisor/epic/ and this folder. Another agent edits context/finadvisor/arch/: read only. No GitHub write, no git commit, nothing in /Users/keshav/Projects/FinAdvisor.
Reply (max 25 lines): changed tickets with issue numbers and one phrase each, check_plan.py output verbatim, the script change, open doubts.
