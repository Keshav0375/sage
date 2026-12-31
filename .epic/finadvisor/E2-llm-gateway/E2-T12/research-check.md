PASS: research.md is safe to plan from; both findings of round 1 are fixed and the rewrite adds no contradiction.

verdict: PASS

## Round 2

| claim or check | result | evidence |
|---|---|---|
| Finding 1: outcome kept when the caller raises at the error event | fixed | Design 1 fixes `ok` before the yield; Design 2 records it in a `finally`, which runs on `GeneratorExit`; inner tiers are under `aclosing` (Design 3). Drop = failure, dropped probe reopens, `MALFORMED_OUTPUT` probe = success |
| Finding 1: a listed test goes red if the outcome is lost | yes | `test_breaker.py` cases (a) and (b) stop at `error` under `aclosing`: with nothing recorded, (a) sends a 6th terra request and (b) probes again at once. Case (c) needs the assertion in note 1 |
| `parser.py` yields no terminal event mid-stream, so terminal events come only from the end of `_events` | ok | `grep ErrorEvent/DoneEvent parser.py`: none; `gateway.py:163-175` |
| "Code today" bullet 2: `gateway.py:78-81`, `pipeline.py:700-701` | ok | `gateway.py:78-81` yields inside the response context, then `return`; `pipeline.py:686` `aclosing`, `:700-701` raises `_TurnError` |
| Finding 2: luna 429 with low token headers | fixed | Design 4 table is first-match; row 1 (429 from `degrade`/`aux`, not `slow_down`) is above the 20% row, so only "refused". A later "low" reply does not weaken it. Kong's 429 is dropped before the table |
| Finding 2: `test_both_refuse` goes red with the wrong order | yes | its luna 429 has no `slow_down` and under 20% tokens (Tests, Criteria row 6); "low" first would send a `/llm/degrade` request |
| Table against ticket, arch 12.15 and Decision 1 | agree | ticket lines 35-41; `12-1-token-limits-and-cost.md` 12.15 table ("real 429 from luna, or both refuse") |
| Criteria row 8, two budget fakes | ok | fake A (allow, then refuse): terra 500, 500, fallback top-up refused. Fake B (always refuse): one terra call. Both give D2, DR with no `/llm/degrade`; matches Design 3 steps 1 and 2b and the `test_retry_top_up` row |
| Criteria row 1 and Design 2 against ticket lines 23-24 | agree | window, probe, 429 and other 4xx unchanged |
| Worktree | unchanged | `git status --short` empty |

## Notes, not blocking

1. `test_breaker.py` case (c): "the next call sends terra" is also true when the outcome is lost (the probe is given back and the next call probes). Assert closure instead: after the `MALFORMED_OUTPUT` probe, one failing call does not reopen it, or two concurrent calls both send terra.
2. Design 4, level with no end time: "A 2xx reply that is low turns it into a new low level" should not apply to a "refused" level in its first 10 s (a rerank sent before the 429 can land after it). Apply the "does not weaken" rule to both kinds of level.
3. The connection-limit change (Design 5) goes beyond the ticket; name it in the PR (research Decision 6).

## Missing

None.

## Round 1 (FAIL breaker-outcome-lost-on-early-close), confirmed checks

Not repeated in round 2 unless listed above. The two exceptions in the first row are now closed.

| claim or check | result | evidence |
|---|---|---|
| Criteria 1-10 each have code facts, files, a test | ok, except the two cases above (1: mid-stream failure; 6: 429 with low headers) | Criteria table of research.md against ticket lines |
| Existing tests that go red | confirmed, exactly 10 ids | copy of the worktree in scratch, naive fallback patched into `gateway.py` with `aclosing`, `pytest -m "not integration" tests`: the 7 `test_retry_rules` ids, `test_retry_needs_top_up`, `test_interrupted_stream_upper_bound`, cassette `openai_answer_500_twice`. The only other failure, `test_check_no_litellm::test_real_repo_is_clean`, also fails on the unpatched copy. No breaker or shed in the patch; integration not run |
| Inner generators need `aclosing` | ok | without it the same run also reds `test_response_closed_when_consumer_stops_early`, `test_consumer_closes_keeps_one_row` (2), `test_aclosing_writes_the_row_before_exit` |
| `gateway.py:55-109` loop, retry top-up, cancel check only on `RequestError` | ok | opened |
| `transport.py` `_send`, local 413, `_unbilled`, ledger model from body, default limits | ok | opened |
| `budget.py:195-197` `top_up` returns False on any error | ok | opened |
| `pipeline.py:360,480,675-681,695-699,710-715`; `_RETRYABLE` has `BUSY`; `store.py:62` | ok | opened |
| `openai_adapter.usage_event` reads the three headers, takes `{}` | ok | opened |
| Kong 429 has `x-kong-response-latency`, proxied reply has not | ok | `E2-T13/research/probe/gaps/run.out:23,77`; `kong.yml.tmpl:17,26` |
| S-K1 passes the `x-ratelimit-*` row | ok | `docs/spikes/S-K1.md:23,44` |
| Arch quotes: 12.3 breaker, 12.12, 12.15 table and recovery, 9.5 top-up, 12.10 keys | ok, current sections | opened |
| T13 items: `halfvec(1024)`, `0007` cast, https JWKS | ok | `0002_v3_schema.py:113`, `0007...:24`, `test_llm_ledger.py:88-100`, `test_cognito_jwt.py:363-379` |
| Service gate takes the new integration file; `src/errors.py` can hold `Busy` | ok | `test_service_gate.py` `ADDED_INTEGRATION`; `errors.py` |
| Design questions: Kong 429 starts no level; terra short + luna refused; slot release; Busy, saved model, two degraded events; cancelled turn; D20 first top-up | answered with reasons; no hole found | Design 3-6 |

