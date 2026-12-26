# Rules for writing arch v3.2 (boss, 2026-12-26)
Source of truth: context/finadvisor/library/research/r5/decision-v3.2.md (D41-D50). Do not decide anything new. A gap or a
conflict goes in your report, not in the arch.

1. Edit in place. Say each fact once, in the section that owns it; other places link to it. Delete text that v3.2 replaces;
   do not leave old and new side by side. Superseded v2 (GCP) blocks and 00-as-built-baseline.md stay as they are.
2. Do NOT rename or renumber an existing heading: 99 tickets link to them. New headings may be added at the end of a section.
3. New ADR headings, exactly (others link to them):
   - ADR-058: Valkey for answer cache, request limits and stream resume
   - ADR-059: Two profiles, demo and prod
   - ADR-060: Control OpenAI tokens, not slots
   - ADR-061: No rerank score means passages only
   - ADR-062: Budget per tenant with reservations
   - ADR-063: Stream resume from Valkey and safe drain
   - ADR-064: Request limits at three levels and HTTPS to the origin
   - ADR-065: Recovery, backups and erasure replay
   - ADR-066: Production delivery, alarms and load tests
   - ADR-067: Separate OpenAI projects for ingest and evals
   Same shape as ADR-054 to ADR-057. On an older ADR change only its status line ("Superseded by ..." / "Amended by ...").
4. Say which profile a fact is for when demo and prod differ. Keep the demo values that did not change.
5. Mark numbers as the decision does: ESTIMATE, ASSUMPTION, UNCONFIRMED. Nothing is measured.
6. Names used everywhere: tables `tenant_budget`, `budget_reservation`, columns `tenants.monthly_budget_usd`,
   `llm_ledger.tenant_id`, `turn_id`, `estimated`; settings `RERANK_CANDIDATES=15`, `RERANK_TIMEOUT_MS=1500`,
   `SIMILARITY_FLOOR` (unset), `TURN_DEADLINE_S=60`, `VALKEY_URL`; keys `fa:ac:`, `fa:rl:`, `fa:turn:`.
   `LLM_MONTHLY_HARD_STOP_USD` is removed. Table `answer_cache` is dropped (E2-T13), it exists until then.
7. Links between the two parts: architecture-diagram.md and all diagrams are already done by the boss. Do not edit them.
8. Simple English, short sentences, active voice.
