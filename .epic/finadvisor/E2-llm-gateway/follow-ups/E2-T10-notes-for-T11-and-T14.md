# How E2-T11 and E2-T14 must use the Valkey client

- Type: story (input for E2-T11 and E2-T14, no new ticket). Epic: E2. Human only: no.
- E2-T11: pass `Principal.tenant_id` to `get` and `put`; pass citations as `model_dump(mode="json")`, else `put` raises. XREAD needs a second client, closed at shutdown, with BLOCK shorter than its socket timeout (equal values raise TimeoutError, measured at 0.5 s).
- E2-T14: INCR + EXPIRE in one MULTI works on `app.state.valkey`; catch `ValkeyError` to fail open and log the class only, because pipeline errors can quote the key.
- Evidence: `E2-T10/review.md`.
