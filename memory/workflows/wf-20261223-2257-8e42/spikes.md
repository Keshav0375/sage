# Spikes S-V1 and S-C2: result (2026-12-23, both merged to FinAdvisor master)

Nothing was measured live: the Voyage key was rejected (HTTP 401) and there is no AWS account. Every fact below is UNVERIFIED (docs only) unless it says otherwise.

## S-V1 Voyage (E1-T1, PR #460, merge 72676cd, verifier a1a8da3890e42b1b0)
- Verdict: FAIL, because latency is unmeasured (0 requests timed). Voyage was not seen to be slow.
- Embed dim: 1024 is the `voyage-4` default, so `EMBED_DIM` and `halfvec(1024)` stay.
- Free tier: 200M tokens against 1,281,600 needed (computed; assumes 40 tokens per eval query).
- Threshold: query-embed p95 <= 350 ms (arch 12.2 stage 5). The ticket says 150 ms; the arch wins.
- Fallback: keep voyage-4, with the FTS-only `retrieval_degraded` path as budget guard.
- For E1-T5: arch 12.2 stage 5 falls back on 429/5xx only and gives no embed timeout. A latency guard needs one.

## S-C2 Cognito (E1-T12, PR #461, merge aa05e78, verifier ad37b589d0db403ff)
- Verdict: PASS (docs only, not run).
- E1-T4 verifies the ID token: signature (RS256 only), `iss`, `aud`, `token_use=id`, `exp`. Then it reads `custom:tenant_id`; missing or empty means unauthenticated.
- `custom:tenant_id` and `custom:role` are in the ID token. The access token has neither by default; it has `client_id` and `token_use=access`.
- Same email twice, same letter case: refused with email as username (`UsernameExistsException`), or with a verified email alias and no ForceAliasCreation (`AliasExistsException`). Expected to succeed with distinct usernames and no alias (inference).
- Fallback: E1-T4 verifies the ID token; one firm per email (D27) stays.

## Open for the designer
- Role source, needed before E1-T4: 06 6.1 and 04-components take `custom:role` from the token; 08 8.2 item 3 loads role from `users`.
- For E7: an immutable `custom:role` can never be changed for a user, while arch 8.2 makes it immutable.
- For E7: app clients can write custom attributes by default (WriteAttributes); sign-in settings and case sensitivity are fixed at pool creation.

## Still to do
- With a real Voyage key: run `backend/scripts/spikes/s_v1_voyage.py`, then update S-V1.md.
- With an AWS account: run `backend/scripts/spikes/s_c2_cognito.py` (so far run only against a fake client), then update S-C2.md.
- Both addendum lines in sage `context/finadvisor/arch/decision-logs.md` are uncommitted; the close step ships them.

AWS evidence with quotes: cognito-docs.md in this folder.
