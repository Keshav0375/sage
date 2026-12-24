## Summary

Spike S-C2 (E1-T12): can Cognito carry a tenant claim, and can the same email exist in two tenants?

Verdict: PASS, with open points for the designer (below).

Closes Keshav0375/FinAdvisor#380

## Important limits

- The PASS verdict rests on AWS docs only. There was no AWS account, nothing was run, and all facts are UNVERIFIED live.
- E1-T4 verifies the ID token (signature RS256, iss, aud, token_use=id, exp), then reads custom:tenant_id. The access token has no custom attributes by default, so do not read the tenant from it.
- Same email with distinct usernames and no alias is an inference, not a documented fact.
- Correction to S-V1.md: one sentence there was changed. The shown command was tidied after the run.

## Open for the designer

- Immutable custom:role
- WriteAttributes
- Case sensitivity of the email
- Fixed sign-in settings
- Whether role comes from the token (06 6.1) or from the DB (08 8.2)

## Changes

- `docs/spikes/S-C2.md` (new): the spike write-up and verdict
- `docs/spikes/S-V1.md`: one-sentence correction (see above)
- `backend/scripts/spikes/s_c2_cognito.py` (new): the spike script
- `backend/tests/spikes/test_s_c2_script.py` (new): script tests
- `backend/tests/spikes/test_spike_result_files.py`: checks that S-V1 and S-C2 have their numbers, claim names and verdicts

## Tests

- 354 non-integration tests passed locally.
- Integration tests run in CI.

## Evidence

Verifier verdict: GREEN for d7943f301dc2e9dd4c86bdb301ca83a57a07863a. Reviews: tests, security, arch, and the code, standards and design lenses.

## Refs

Arch: `context/finadvisor/arch` (06 6.1, 08 8.2)
