# Content rules for the v3.3 ticket edits (boss decision, 2026-12-27)
Sources, strongest first: rules.md (third set first), ticket-order.md, arch/ (it is final and checked), arch-fix.md (8 ASSUMPTIONs), decision-v3.3.md 10c. The arch wins over an old ticket sentence.
- 10c names 29 changed tickets from a text search. Read EVERY open ticket of your epics against the arch, not only those.
- Rewrite in place. A ticket says what to build now; no "was", no "v3.2 said", no NEW-x keys.
- Each ticket: summary, description, files, failing acceptance criteria that a test can check, arch_refs with anchors that exist, depends_on, size S or M.
- Where the arch says ASSUMPTION or "E7-Txx proves it", the ticket has a criterion that tests it.
- K6: every row of arch 16.2 names a ticket that builds it. K4: every row of the rollback table has a ticket that builds it and one that tests it.
- Edge error bodies: 413 `INPUT_TOO_LONG` (WAF), 404 `NOT_FOUND` (ALB), no `request_id`: WAF, ALB and SPA tickets.
- Fuse keys `RATE_LIMIT_FUSE_{CHAT,RESUME,OTHER}_PER_MIN`.
- arch/ may change only to replace ticket keys. No product code, no GitHub, no AWS.
