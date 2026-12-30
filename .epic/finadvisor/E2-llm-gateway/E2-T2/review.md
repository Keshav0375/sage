verdict: FAIL live-run-not-safe
sha: a487aa9c8e536f23fb0f5fdaf00ce9a6f0c7c3af

Paths: `S/` = `backend/scripts/spikes/`, `K1/` = `backend/scripts/spikes/s_k1/` in the worktree.

## Result per skill

| skill | reviewer verdict | report |
|---|---|---|
| sde:review-code | FAIL (3 fix) | research/review-code.md |
| sde:review-security | FAIL (2 fix) | research/review-security.md |
| sde:review-ai | FAIL (4 fix) | research/review-ai.md |
| sde:review-infra | FAIL (2 fix) | research/review-infra.md |

After confirmation: 0 blockers, 8 fixes. The keyless criteria are met and the metric formulas are right. What fails is the later paid run: it can reach the wrong server, pass on a key, lose its data, or print a PASS it has not earned.

## Standing findings

| # | severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|---|
| 1 | fix | K1/up.sh:101-108 | Readiness is checked only inside the container. | Reproduced on this machine (OrbStack): with another process on 127.0.0.1:8100, `up.sh stub` prints "Kong is ready", exits 0, and that process answers the POST and gets the `apikey` header. A listener on 0.0.0.0:8100 is harmless: Kong answers. | infra |
| 2 | fix | K1/kong-live.yml:57-80 | `/llm/embeddings` does not remove `apikey`; the three chat routes do. | Reproduced: the stub received the dummy `apikey` on `/v1/embeddings`. In live mode the consumer key goes to OpenAI, against arch 08 line 48. The `env -u` advice is only prose, and the commands in both script docstrings (s_l1.py:3-5, s_e1.py:3-5) omit it. | infra, security |
| 3 | fix | S/s_l1.py:98-103 | The httpx client uses proxy settings from the environment (on macOS also the system proxy), for 127.0.0.1 too. | With HTTP_PROXY set and no NO_PROXY, the proxy gets the `apikey` and all prompts in clear text, and the latency numbers include the proxy. The proxy choice was probed, and I read it in `httpx/_utils.py:30-76`. | security |
| 4 | fix | S/s_l1.py:426, S/s_e1.py:272, S/s_l1.py:343 | Without `--live` nothing checks that the stub answered. | Kong is in live mode and `--live` is forgotten: up to $0.24 (S-L1) and $3.05 (S-E1) are spent, rerank is unpaced, the data is thrown away, and the note says "stub, no OpenAI key", which is false. | ai |
| 5 | fix | S/s_l1.py:453, 484, 491, 498 | `complete` means "all HTTP 200", not "every call gave a sample". | 19 of 20 terra replies are `{"sufficient":false,"sentences":[]}`: "first sentence" is PASS from 1 sample and "full answer" is PASS on short refusals, both printed as `ok=20/20`, and no other row fails. The output rate row does the same when `completion_tokens` is missing. | code, ai |
| 6 | fix | S/s_l1.py:391-393, 636-641; S/s_e1.py:415-423 | The folder of `--out` is first used after all paid calls. | `--live --out <missing folder>/x.md` ends in FileNotFoundError after the last call. S-E1 loses about $3 and 2,000 calls. | code |
| 7 | fix | backend/tests/spikes/test_s_l1_script.py:266-284, test_s_e1_script.py:264-266 | No test asserts an S-L1 verdict or limit, and no S-E1 latency or embedding FAIL is tested. | Set any `passed` value in `s_l1._rows` to `True`: the suite stays green (`_check_note` only compares verdict with fallback). These rules first run on a paid call. | code |
| 8 | fix | S/s_l1.py:605-607, S/s_e1.py:394-396 | The live recipe never says `up.sh down`. Raised from note: this is the only live instruction, and the text is rewritten for #2 anyway. | After a live run Kong stays up with the real key and asks for no apikey, so any local process can spend it. | security |

### Smallest fixes
1. After `remove_all` (up.sh:80), before the trap: `if (exec 3<>/dev/tcp/127.0.0.1/8100) 2>/dev/null; then` message on stderr, `exit 1; fi`. Tested on a copy, also as a restart over its own running stack.
2. Add `request-transformer` with `remove.headers: ["apikey"]` to the embeddings route. Tested on a copy: 200, and the stub sees no `apikey`. Then correct the warning at s_l1.py:603-604 and s_e1.py:392-393.
3. `trust_env=False` in `make_client`.
4. Without `--live`, raise `SystemExit` on the first 200 chat reply whose id is not `STUB_REPLY_ID`, in both scripts. In S-E1 the rerank warm-up is already first, so at most one paid call is made. Add a test.
5. For the terra latency rows, `complete` also needs one first-sentence sample per call; the rate row needs one speed sample per call. Print the sample count in the row. Add the 19-of-20 case as a test.
6. Refuse before the first request when `out.parent` is not a directory. Add a test.
7. A parametrized test of `_rows`: at the limit PASS, just over it FAIL, for all six S-L1 rows and the S-E1 embedding and latency rows.
8. Add `bash scripts/spikes/s_k1/up.sh down` as the last step of the live line in both notes.

The notes are rendered by the scripts (plan edit 10), so after #2, #5 and #8 write both again with a stub run; no hand edits.

## Port 8100: does it need a fix now?
Yes. A server that does not answer `/llm/*` with a valid reply is stopped by the warm-up, so a false measurement needs a server that speaks the chat format, such as another Kong or a test stub. But the prompt and `KONG_LLM_API_KEY` are sent before that check, "ready" is untrue, and the fix is four lines. On Docker Desktop or Linux `docker run` probably refuses the port; that was not tested.

## Live-only paths read line by line
I read these in full myself, and the reviewers did too.
- `up.sh live`: a blank key exits 2 with 0 docker calls; the key is passed by name only; Kong 3.9.5 starts with the three TLS values and refuses a self-signed upstream with 502 (own container, no network). Apart from #1, fine.
- `--live` refusal of the stub: works in both scripts and writes no note. The opposite case is #4.
- Pacing: 80% of the tier limit, capped at 1M tokens per minute. 15 and 30 candidates together take 3.1 h at 200k, 0.8 h at 800k and 0.6 h at 2M tokens per minute.
- Budget: a normal run fits. S-L1 is $0.24 of $1. S-E1 is $3.05 of $4, or $3.75 when `cache_write_tokens` is missing. These use mock usage and chars/4 as the token count.
- Verdicts and fallbacks: limits and fallback texts equal the ticket table. Apart from #5, the PASS rules follow the plan.

## Metric code, checked with own input
First delta, first sentence (cut inside an escaped quote and after a brace in a string), tokens/s, p50/p95, quote match, cut stream, refusal, `length`, failure rate (3 and 4 of 1,000, 0 of 999) and hedge all gave the expected value. Table in research/review-code.md. `pytest tests/spikes` 47 passed, ruff and format clean, gitleaks clean, run.sh as before (only the known S-K1 row 2 fails).

## Notes (do not fail)
- S/s_l1.py:157, S/s_e1.py:185: a budget abort writes nothing. The S-E1 margin is thin (6%) when `cache_write_tokens` is missing, and a run where every call is hedged can reach $8.27 of the advised $8. Run with a higher `--budget-usd`.
- S/s_e1.py:337: rerank latency can be PASS while most calls fail fast. Lowered from fix: more than 0.3% missing samples always fails the failures row, and the result prints `failures=`.
- S/s_l1.py:469, 512: one failed call shows as `20/21 valid` with "stop and report". Lowered from fix: it errs to FAIL and follows the plan's rule. Printing `ok=` in the row would help.
- S/s_l1.py:142-146, 280-282: a `null` usage field raises TypeError and the run is lost. OpenAI is not known to send one.
- `--n 0` gives PASS on strict-schema from the unanswerable calls alone; `--n 1` can pass rows on one call. The count is printed.
- S/s_l1.py:92: all passages share the same padding text, so a quote of the padding would count as a hit in any passage.
- S/s_l1.py:99: an exported `KONG_LLM_BASE_URL` decides the target; `env -u KONG_LLM_BASE_URL` fits in the live line.
- K1/up.sh:12: `kong:3.9.5` has no digest, as in run.sh. K1/up.sh:67-71: `down` exits 0 even when a removal fails. K1/up.sh:95: the key is in the argv of `sed` inside the container for a moment.

## Dropped findings
- Answer body has no section path, as_of or jurisdiction (ai, note): the ticket asks for passages and question only.
- S-E1 checks the stub id only on the rerank warm-up (ai, note): `up.sh` cannot build a mix of real and stub routes.
- The log mask misses a key with a space or quote in it (security, note): OpenAI keys have neither.
- The ticket says `ai-proxy` for chat routes and the config has none: D11 wins.

## Not checked
- Anything against OpenAI: real token counts, tier headers, acceptance of the schema and cache fields, latency. UNVERIFIED until the live run (E9).
- `up.sh live` with a non-blank key: not run, by the brief.
- mypy and `make test-unit`: not run in this stage.
- execution.md was not read, by the reviewer rules. Its claims were not compared; the reviewers ran the checks themselves.

## Follow-ups (real, but outside this ticket)
- E2-T5: every `/llm` route must drop `apikey` before OpenAI, embeddings too (`hide_credentials` in arch 08 line 48). Prove it with the stub.
- Left on this machine by the E2-T2 research check: 8 stopped containers and 3 networks with label `fa.spike=rc-e2t2-12153` (research-check.md:40). Nobody in this review touched them.
