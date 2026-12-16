---
key: "E16"
title: "RAG core: schema, RLS, identity, retrieval, gate, cache"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#516-failure-modes-and-done-checks", "deep-dive/12-ai-system.md#1211-confidence-gate-d7", "deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "decision-logs.md#adr-049"]
issue: {"repo":"Keshav0375/FinAdvisor","number":356,"id":7043431140,"node_id":"I_kwDOSfd6OM8AAAABo9I65A","url":"https://github.com/Keshav0375/FinAdvisor/issues/356"}
updated: "2026-12-15"
---
## Goal
Lane L-RAG: a tenant-isolated, bitemporal Postgres store with hybrid retrieval, rerank, a fitted confidence gate and an exact answer cache, behind Cognito-verified identity.

## Scope
E16-T1 spike S-V1 (Voyage), E16-T12 spike S-C2 (Cognito claim), E16-T2 v3 migrations, E16-T3 four roles + FORCE RLS + leak matrix, E16-T4 JWT verify + principal session, E16-T5 embed client + cache, E16-T6 hybrid SQL + frozen `Retriever` schema, E16-T7 rerank, E16-T8 gate, E16-T9 answer cache, E16-T10 embedding generations, E16-T11 cell-ready keys + 421. Interfaces frozen here: `Retriever` result schema (E16-T6). Out: ingest and connectors (E17), gateway and SSE (E15), eval harness (E18), guards (E19), Terraform (E14), SPA login (E21).

## ADRs
ADR-042 (Cognito identity), ADR-046 (embeddings, data platform), ADR-048 (answer cache), ADR-049 (tenancy, one cell, cell-ready keys).

## Exit criteria
From 5.10 and 5.16: `migrate` creates all tables with FORCE RLS and the readyz role assertions pass for each role; leak matrix passes (cross-tenant read/insert, update/delete in `public`, FK probes, tier and jurisdiction filters, self-escalation, pooled reuse, wrong-cell 421); `valid_range @>` is in every retrieval SQL (static test); an overlapping version insert is rejected; A-B-A text gives two rows; identical bytes twice give one row; startup refuses with a BYPASSRLS or owner role; generation flip and rollback with no query downtime (drill itself is E14-T13); gate thresholds committed and fitted at precision >= 0.9; answer cache key changes with each field. Row-level pieces needing E17 data (identical-bytes ingest, rebuild embeds only misses end to end) are proven by E17-T2.
