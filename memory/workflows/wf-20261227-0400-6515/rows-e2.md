# E2 ticket edits for v3.3

| key | changed or "read, no change" | what changed |
|---|---|---|
| epic.md | changed | Kong internal only; ADR-070; new arch_refs; exit criteria for E2-T2 (no allow list) and E2-T14 |
| E2-T1 | changed | removed "edge routes (E7)" from out of scope; scope kept |
| E2-T2 | changed | no ip-restriction or allow list; no user traffic to Kong; status on 0.0.0.0:8100; KONG_LLM_API_KEY_NEXT with test; trivy image of kong/ with test; out of scope; arch_refs; fix 1: criterion for the 1 MB body limit and buffer |
| E2-T3 | read, no change | read in full against the main arch sections of its arch_refs (12.2, 12.10, 12.15, 6.5); no contradiction found |
| E2-T4 | changed | criterion for model id defaults in config.py and .env.example (16.2); fix 1: http allowed to an internal ALB name, with test |
| E2-T5 | changed | criterion for the unpriced model rate |
| E2-T6 | read, no change | read in full against the main arch sections of its arch_refs (12.2, 12.10, 12.15, 6.5); no contradiction found |
| E2-T7 | read, no change | read in full against the main arch sections of its arch_refs (12.2, 12.10, 12.15, 6.5); no contradiction found |
| E2-T8 | changed | ElastiCache is E8-T11 |
| E2-T9 | changed | shutdown waits for running turns; criteria for seq 0 expires_at and the outbox row |
| E2-T10 | read, no change | read in full against the main arch sections of its arch_refs (12.2, 12.10, 12.15, 6.5); no contradiction found |
| E2-T11 | changed | criteria for unreached or 429 cost 0, default budget 0, database error gives None |
| E2-T12 | changed | 06 6.1 in place of 6.5 (text and arch_refs); no Kong fuse, the fuse is E2-T14 |
| E2-T13 | changed | four plugins per route (was five); criteria for kong config parse and tracing.py; fix 1: 1 s limit for a hanging Langfuse |
| E2-T14 | changed | written in full (size M, depends_on unchanged) |

## frontmatter changes
- arch_refs: epic.md, E2-T2, E2-T12, E2-T14.
- updated: every changed file.
- No title, size or depends_on change.

## arch gaps
1. No format or length rule for the client `X-Request-Id` (10 open questions says it is checked). E2-T14 says UUID only, marked ASSUMPTION.
2. `API_WORKERS`: the arch does not say that `run_api` passes it to uvicorn, or its local default. E2-T14 passes it, default 1 (ASSUMPTION). Without this the fuse division is wrong.
3. 06 6.5 and 08 8.5 want a Kong access log with a field whitelist for /llm. E2-T2 sets `KONG_PROXY_ACCESS_LOG=off`; no E2 ticket builds the whitelist log. Not changed here; check E7-T7.
4. Kong read and write timeout 65,000 ms, keep-alive 125 s and 6000 per minute: 10c gives them to E7-T7, although `kong.yml.tmpl` is made in E2-T2. E2-T2 does not set them.
6. 06 6.6 gives the demo an http internal ALB URL, but no doc says which http hosts the api URL check accepts. E2-T4 accepts `internal-*.elb.amazonaws.com`.
