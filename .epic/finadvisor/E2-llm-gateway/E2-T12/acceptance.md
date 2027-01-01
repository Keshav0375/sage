verdict: PASS
sha: ab5322886fa3a802ed4e5e37038774130a53914c

All runs below are my own, at this sha. T = backend/tests/llm_gateway. "Live" is real OpenAI and Kong: E9-T1, UNVERIFIED.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1 breaker: 5 in 30 s, probe, window, 429 | met | T/test_breaker.py::test_opens_after_5_in_30s, ::test_half_open_probe, ::test_window, ::test_429_does_not_open PASSED |
| 2 terra 500,500 then luna; open breaker | met | T/test_degrade.py::test_terra_to_luna, ::test_open_breaker_skips_terra PASSED (asserts routes and gpt-6-luna body) |
| 3 both fail; drop after first delta | met | ::test_retrieval_only, ::test_no_degrade_mid_stream PASSED |
| 4 100 streams, 101st Busy at 2 s, slot freed | met | T/test_concurrency.py::test_queue_full_busy, ::test_slot_freed (5 cases), ::test_cancel_releases PASSED |
| 5 SSE error BUSY, retryable | met | tests/chat_pipeline/test_busy.py::test_error_busy PASSED |
| 6 shed: terra short, luna short, both refuse | met (live header names and slow_down: E9-T1) | T/test_shed.py::test_terra_short_uses_luna, ::test_luna_short_stops_optional, ::test_both_refuse PASSED |
| 7 recovery by header, else 10 s | met (live header format: E9-T1) | ::test_recovery_from_header (2 cases), ::test_recovery_after_10s PASSED |
| 8 top_up False gives passages, no degrade call | met | test_degrade.py::test_fallback_needs_top_up (2 cases) PASSED |
| 9 transport error twice degrades | met | ::test_transport_error_degrades PASSED |
| 10 real KongTransport to stub Kong | met (stub only; live: E9-T1) | tests/integration/test_degrade_stub_kong.py::test_degrade_and_shed_headers PASSED; make test-integration 192 passed |

## Four points with their own evidence
| point | evidence |
|---|---|
| fallback answer saved and metered as the model that wrote it | test_degrade.py::test_fallback_saved_cached_and_metered_as_luna PASSED (saved model and ledger row gpt-6-luna, nothing cached); pipeline.py sets turn.model = degrade_model on the degraded event |
| Kong's own 429 starts no shed level | test_shed.py::test_kong_429_starts_no_level PASSED; transport.py::_observe skips replies with x-kong-response-latency (live header: E9-T1) |
| fallback through KongTransport and _top_up; a cancelled turn starts no new call | gateway.py::_answer calls self._top_up, then _tier, which uses self._transport.stream; test_fallback_needs_top_up, the integration test, and test_cancel_starts_no_new_call (4 cases) PASSED |
| slot freed on success, error, cancel, disconnect | test_slot_freed[success/error/exception/early_close], test_cancel_releases, test_disconnect_frees_the_slot, test_slot_held_through_degrade PASSED. On a client disconnect the turn runs on (E2-T11 design) and the slot is freed when the turn ends, not at the disconnect |

## Earlier follow-ups that name E2-T12
| item | state |
|---|---|
| T13: UTC backfill test | done: test_backfill_as_owner passes; in a scratch copy without AT TIME ZONE 'UTC' it fails (2026-11-01 != 2026-12-01) |
| T13: EMBED_DIM at most 1024 | done: config.py le=1024; test_embed_dim_capped PASSED (1025 refused) |
| T13: https COGNITO_JWKS_URL | done: test_https_jwks_url_is_accepted PASSED |
| T13: top_up, KongTransport, cancelling() | done: see above. The provider zero list is unchanged: no new provider |
| T11: turn.model on fallback, Busy to error BUSY, same top_up | done: rows above |
| T6: tell Kong's 429 apart; close the stream; never log repr(request) | done: by header instead of body (decision.md, E2-T12 research); aclosing used; grep finds no request logging |
| T14, T16: limit_chat override, ADDED_INTEGRATION count, app.state.settings | done: test_busy passes on build_app; test_service_gate.py counts test_degrade_stub_kong.py (1) |
| T17, other T13/T14 lines | nothing for this diff to change |

E2-T12-notes-for-later-tickets.md: the claims I checked match the code (retrieval_only without the first reason; optional_aux_allowed has no caller; Busy turn saved with the terra id; luna never cached; no connection limit; D20 top-up at terra price in pipeline.py; no test for a cut 429 body). Not measured again: the 2.4 GB stacked-gzip figure.

## Gates and tree
- make test-unit 1082 passed; make test-integration 192 passed; tests/ci 72 OK; service gate and import boundary 34 passed.
- ruff check, ruff format --check, mypy src clean; fit_gate --check and check_gate_committed ok; check_no_litellm exit 0; check_compose.sh exit 0.
- gitleaks on origin/master..HEAD (4 commits): no leaks. New noqa / type: ignore are on test imports, private access and the ticket's name Busy. Changed test expectations (UNAVAILABLE to degrade) follow the ticket.
- Diff holds only this ticket's work plus the three T13 items. docs/spikes/S-K1.md says the x-ratelimit headers PASS, so the header ladder applies.
- git status --porcelain empty at the end; no sde-e2-t12 containers or volumes left.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- E9-T1: x-ratelimit-* names and duration format, error.code slow_down, x-kong-response-latency on Kong's 429 and not on a provider 429, degrade on real models.
- PR text should say the httpx 100-connection limit is lifted (beyond the ticket, E2-T12 research).
- CI green is checked by ship.py after the PR opens.
- The rest: follow-ups/E2-T12-notes-for-later-tickets.md.
