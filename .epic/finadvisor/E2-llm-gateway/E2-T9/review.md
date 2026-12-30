verdict: PASS
sha: 40e8ed3871afe44d064d46fe0c4ee21f36f37e2b

No blocker or fix finding stands. Two notes stand; they do not fail the ticket.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note N1 | backend/src/config.py:142 | `RERANK_CANDIDATES` has only `gt=0` (what the ticket asks, research Decision 10), so 1 to 5 boot although `RERANK_TOP_N` has `ge=6` for the gate's sake | `RERANK_CANDIDATES=1` with a good reply of 99: one passage, gap 0.0 (gate.py:81-83) < 0.38, so every reranked question is refused. Fails closed; the default 15 is safe. Fix: `ge=6`, and 6 instead of 3 in `test_sends_first_15_once` | code, ai |
| note N2 | backend/src/config.py:271-276 (test belongs in backend/tests/test_settings.py) | Deleting `TestVoyageBaseUrl` removed the only accept cases of `_url_safe`, which still guards `COGNITO_JWKS_URL`. The ticket orders the deletion; research Decision 11 accepts it | Mutation `LOCAL_HTTP_HOSTS.__contains__` -> `lambda h: False`: 894 tests stay green, but `COGNITO_JWKS_URL=http://localhost:1/j` would stop boot. The guard is unchanged in this diff, and the reject cases stay (tests/unit/test_cognito_jwt.py:368-369). Fix: one parametrised accept test | code |

## Result per review skill

| skill | result | report |
|---|---|---|
| sde:review-code | PASS, 2 notes (N1, N2) | research/review-code.md |
| sde:review-security | PASS, 2 notes (both dropped below) | research/review-security.md |
| sde:review-ai | PASS, 1 note (N1) | research/review-ai.md |

## The three questions of the goal

I read rerank.py, transport.py, config.py, embeddings.py, gate.py and the new tests myself. The runs are the parts'.

- Wrong score: none found. Strict int id and score, extra and repeated keys refused, range checked on ints before dividing, repeated or missing ids refused, ids outside 0..n-1 never used as an index (rerank.py:80-99). Scores map to the same slice that was sent (rerank.py:163-174). 54 more hostile replies: none put a wrong score on a passage.
- Escaping exception: none from a real transport. The one escape in the ai part's script was a raw `OSError` raised by the mock. In the installed httpcore (`_backends/anyio.py:25-50, 98-123`), connect maps `OSError`, and read and write map anyio's broken and closed stream errors, to httpcore errors, which reach us as `httpx.TransportError`. Cancel and programming errors propagate on purpose.
- Second call: none. One `post_json`, no loop, no retry in the transport; Kong `llm-aux` has `retries: 0`. A retry mutation fails 9 tests.
- Dropped guards: `_header_safe` stays for the Kong key, `_unfilled_is_unset` for `PERSIST_BUCKET`, `_url_safe` for the JWKS URL, `_finite` for embeddings. The `.env.example` key check stays (test_settings.py:272). Each deleted old rerank test has a successor or no subject left (table in research/review-code.md). The only gap is N2.

## Evidence run by the parts

- 431 targeted tests and `make test-unit` (894) passed; ruff, format and mypy clean; gitleaks found no leaks.
- `fit_gate.py --check` and `check_gate_committed.py` exit 0; the grep of criterion 7 prints nothing.
- 13 mutations: 12 are caught, 1 survives (N2).
- Criteria 1 to 8 are met. Criterion 9: the test and its count pin are right by reading, and the pin test passed; the integration test itself was not run here (the tester runs it).

## Dropped findings

- security, config.py:142, `RERANK_CANDIDATES` has no upper bound: needs an operator to raise two settings to about 90, and the effect is an estimate that was not run. The failure would be RRF order, not a wrong score. If N1 is fixed, an upper bound can go on the same line.
- security, transport.py:163, no reply size cap: the line is not in this diff, research Decision 8 accepts it, and it needs a broken upstream. Kept as a follow-up.
- ai, raw `OSError` escapes: only a mock can raise it there (see above).
- ai, a repeated key in the outer envelope (`finish_reason` "length", then "stop") is accepted: the provider's server writes the envelope, not the model; the content, which the model writes, refuses repeated keys.

## Follow-ups (real, but outside this ticket)

- N1: lower bound for `RERANK_CANDIDATES` (or a cross-check with `RERANK_TOP_N`), at the latest when E2-T11 wires the client.
- N2: an accept test for `COGNITO_JWKS_URL` (localhost, 127.0.0.1, ::1, https).
- A reply size cap in `KongTransport.post_json`.
- Owner note: a developer `.env` that still has `RERANK_MODEL=rerank-3-lite` now fails boot, as intended.

## Not checked

- Integration and compose stacks (the tester's), `poetry check --lock` (comment-only change).
- Live OpenAI through Kong: reply shape, latency against 1,500 ms, score stability. UNVERIFIED (E2-T2, E9-T1).
