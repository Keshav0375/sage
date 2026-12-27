# Arch fix, group b (06, 08, 09, 10)

| id | files changed | FIXED or OPEN + reason |
|---|---|---|
| B1 | 06 6.5; 08 8.11; 09 9.6; 10 10.2 | FIXED. The `/llm` exposure question in 10 is CLOSED; the `/readyz` path stays OPEN |
| B3 (port rows) | 08 8.3, 8.4 | FIXED. Listener rows already said prod 443, demo 80; added the fallback exception and that `core` makes the secret header |
| B7 | 08 8.3 IAM table | FIXED. See open points 3 and 4 |
| B8 | 08 8.4 | FIXED |
| B12 | 09 9.5 (settle step 2, E2-T11 tests) | FIXED |
| M1 | 08 8.3 row 5, 8.6; 06 6.1 | FIXED |
| M7 | 06 6.1 | FIXED |
| M9 | 08 8.3 | FIXED |
| M10 | 08 8.11; 06 6.6 | FIXED with ASSUMPTION names (open point 1). "16 KB (8.3 row 4)" done |
| M18 | 09 9.1, 9.8 | FIXED |
| M19 | 08 8.3 row 8 | FIXED |
| M20 | 06 6.5 | FIXED |
| M21 | 06 6.6; 08 8.4, 8.11 | FIXED |
| M22 | 06 6.5 | FIXED |
| M23 | 08 8.3 Internet row | FIXED with ASSUMPTION group (open point 2) |
| M24 | 09 9.4 | FIXED |
| M30 | 06 6.6 | FIXED. Agrees with M22: same `kong health` command; port 8001 only in the fallback |
| M32 | 06 6.1, 6.5; 08 8.3; 09 9.1 | FIXED. 09 "reads or sets `traceparent`" now drops the inbound one and sets its own |

## Changed anchors
None. No heading changed.

## Open points
1. ASSUMPTION: the three fuse key names `RATE_LIMIT_FUSE_CHAT_PER_MIN`, `RATE_LIMIT_FUSE_RESUME_PER_MIN`, `RATE_LIMIT_FUSE_OTHER_PER_MIN` (600, 600, 1,200) replace `rate_limit_per_min`. No source names them. Other writers and the ticket step (new ticket: api edge middleware) must use the same names.
2. ASSUMPTION: the only named WAF managed group is `AWSManagedRulesCommonRuleSet`. arch-check says "name the groups" but no source names them.
3. Which DB role and password `tenant-create` and `user-create` use is not decided (only `migrate` and `seed` read `fa_owner`).
4. The `ops-prod` role row covers `tenant-create`, `user-create`, `ingest`; the grants of `restore` and `index-flip` are not decided.
5. 10 10.2 `/readyz` bullet is still OPEN (E7 decides).
