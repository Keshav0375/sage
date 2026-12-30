verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

No blocker or fix stands. The earlier finding, closed-port-case-vacuous, is fixed and proven. The merge of E2-T9 is clean and works with the tracer. Runs are by the review parts; I read the script, handler.lua, transport.py, rerank.py and the merged settings myself.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note N1 | tests/kong/langfuse_cases.py:401-406 | The new streamed call is timed only to its first chunk | A plugin that holds back the end of a stream still passes; only the socket timeout bounds the rest. The product code does not do this (load runs with streams at b4b1bbc) | code |
| note N2 | backend/tests/integration/test_rerank_stub_kong.py:45-55 | E2-T9's "Kong" test uses a fake asyncio server, not Kong | No committed test sends the rerank client through real Kong with the tracer. Infra did it once by hand (below) | infra |
| note N3 | backend/src/retrieval/rerank.py:139 | A rerank cut at its deadline writes no ledger row, though it may be billed | E2-T7 and E2-T9 behaviour, already filed for E2-T13 | ai |
| note N4 | kong/kong.yml.tmpl:37 | The aux price stays luna when AUX_MODEL changes | Langfuse cost is then wrong; the ledger stays right. The ticket orders fixed prices per route | ai |

## Result per review skill

| skill | result | report |
|---|---|---|
| sde:review-code | PASS, 1 note (N1) | research/review-code.md |
| sde:review-security | PASS, 1 note (old note 1) | research/review-security.md |
| sde:review-infra | PASS, 4 notes (N2, three old ones) | research/review-infra.md |
| sde:review-ai | PASS, 2 notes (N3, N4) | research/review-ai.md |

## The closed-port fix (c0f6460)

- As committed: `check_langfuse_tracer.sh` exits 0 with all 7 `ok:` lines.
- Mutation in a copy, only line 131 changed to `LANGFUSE_HOST=REPLACE_ME`: exit 1, last line `FAIL: check_langfuse_tracer.sh::langfuse_failure: no export was tried against the closed port`. That text exists only in the new poll (lines 137-141).
- The poll is sound: its text is that of handler.lua:105. `--force-recreate` and the overwritten b.log rule out an old line. `fail` exits the script also inside the `until` condition.
- Not flaky in the measured run: the line came about 1.0 s after the first call (limit 15 s). The streamed first chunk took 0.001 to 0.009 s (limit 1 s).
- Old notes 3 and 5 are closed: line 127 now asks for `reason=status_401`, and a streamed call is timed.

## The merge (f6c317d)

- `git diff b4b1bbc f6c317d`: `kong/`, `backend/src/llm_gateway/` (with transport.py) and `backend/src/observability/` are byte-equal. This ticket's own part is the two files of c0f6460 under tests/kong. The other 21 files are from E2-T9.
- `git show --remerge-diff f6c317d` has no hunk. Both sides' edits are present in config.py, test_settings.py, docker-compose.yml and .env.example, with no lost or doubled line.
- Headers: rerank.py:140 passes no ids, so transport.py:40-50 takes them from the context. With the real client and transport, a bound context gives Request-Id, Tenant-Hash, Trace-Sample and traceparent; an unbound one gives only Trace-Sample. No Prompt-Version is ever sent.
- "Its new Kong test": E2-T9 changed nothing in tests/kong. Its test_rerank_stub_kong.py and test_rerank.py give 76 passed at this sha, but see N2.
- Real client through real Kong with the tracer (stub OpenAI and Langfuse, 15 candidates): 0.057 s, one `llm.aux` span, cost 0.0005326, equal to the ledger row. OpenAI saw no `X-FA-*`; no marker or key in the OTLP body or Kong log. With Langfuse hanging: 0.026 and 0.029 s.

## Other runs at this sha

- `check_kong.sh` and `check_compose.sh` exit 0 (with `kong_healthy_with_plugin`).
- `make test-unit` 912 passed; tests/ci 72 OK; tests/kong 16 OK; ruff, format, mypy, shellcheck and actionlint clean.
- gitleaks: no leaks.

## Notes still open from history/attempt-2/review.md
1, 2, 4, 6, 7, 8, 9 and 10: unchanged, because their lines are unchanged. None fails the ticket.

## Dropped findings
None. No part reported a blocker or fix.

## Follow-ups (real, but outside this ticket)
- E2-T11, which wires the rerank client: bind request_id and tenant_id in the context before the call, else its Langfuse generation has no request id or tenant.
- E2-T16: keep a client `X-Request-Id` only when it parses as a UUID (old note 1).
- E7: choose Kong's stop timeout with a hanging Langfuse in mind (old note 2).
- E2-T13: ledger estimate for a call cut at its deadline (N3, already filed).

## Not checked
- Real Langfuse and real OpenAI (E9-T3), amd64, more than one Kong worker.
- Full `make test-integration`; only the E2-T9 rerank integration test was run.
- Load, full queue and injected Lua errors were not repeated: kong/ is unchanged since b4b1bbc.
