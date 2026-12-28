---
key: "E1-T12"
title: "Spike S-C2: Cognito same email in two tenants, custom claim"
type: "spike"
epic: "E1"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: []
arch_refs: ["deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042","decision-logs.md#adr-042"]
issue: {"repo":"Keshav0375/FinAdvisor","number":380,"id":7043460299,"node_id":"I_kwDOSfd6OM8AAAABo9Ksyw","url":"https://github.com/Keshav0375/FinAdvisor/issues/380"}
branch: "feat/E1-T12-spike-cognito"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/461"
updated: "2026-12-24"
---
## Summary
A measured result shows how Cognito names the tenant claim in the token and whether one email can exist in two tenants.

## Description
Why: 8.2 item 5: "The claim name and 'same email in two tenants' are checked in spike S-C2; the answer does not change v3 (one firm per user)". E1-T4 and E3-T5 read the claim; they need its exact name and token type.

Build (script `backend/scripts/spikes/s_c2_cognito.py`, creating the directory since E0-T16 deleted v2 `backend/scripts/`, plus `docs/spikes/` likewise, and the test file `backend/tests/spikes/test_spike_result_files.py` if E1-T1 has not created it; plus notes, run against a throwaway user pool; in demo mode with no AWS account, record UNVERIFIED and use Cognito docs):
1. Create a pool with immutable custom attributes `custom:tenant_id` and `custom:role`, admin-created users.
2. Try to create the same email in two tenants (a) as the same username/alias, (b) as two usernames. Record the Cognito error or result.
3. Log in via the Authorization-code flow (or `admin_initiate_auth` as a stand-in) and record the id token and access token claim names: is `custom:tenant_id` present in the access token, the id token or both; `token_use`, `client_id` vs `aud`, `iss` shape.

Pass threshold: `custom:tenant_id` and `custom:role` are readable from the token the api will verify (state which one) AND the behaviour for the same email is known. Result to `docs/spikes/S-C2.md`, plus one ADR-042 addendum line (`Addendum S-C2 (date): ...`).

Fallback on fail (plan.md section 7): "one firm per email" (already the v3 rule, D27); if the claim is only in the id token, E1-T4 verifies the id token (`token_use=id`, `aud`) instead of the access token, and the result says so.

Out of scope: building the pool in Terraform (E7), the SPA login (E3-T5).

## Acceptance criteria
- [ ] `docs/spikes/S-C2.md` records the exact claim names and which token (id/access) carries them, plus `token_use`, `iss` format and whether `aud` or `client_id` is present; test: `backend/tests/spikes/test_spike_result_files.py::test_s_c2_has_claim_names_and_verdict` (fails before the file exists).
- [ ] The file records the outcome of creating the same email in two tenants (error text or success) and states a pass/fail verdict against the threshold above (`docs/spikes/S-C2.md`; `backend/tests/spikes/test_spike_result_files.py::test_s_c2_has_claim_names_and_verdict`).
- [ ] The file names the fallback applied or "none needed" (same test).
- [ ] `grep -c "Addendum S-C2" decision-logs.md` returns 1 (ADR-042 addendum).
