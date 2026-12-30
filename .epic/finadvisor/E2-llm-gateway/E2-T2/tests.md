verdict: PASS
sha: dff2f5fa0185bd3c07969ba49cd2cfd789e6b750

| command | exit | passed/failed/skipped |
|---|---|---|
| `sh -c 'cd backend && poetry install --with dev'` | 0 | n/a (lock already satisfied) |
| `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'` | 0 | ruff: All checks passed; format: 114 files already formatted; mypy: no issues in 32 files |
| `make test-unit` | 0 | 660 passed, 0 failed, 0 skipped (127 deselected as integration) |
| `sh -c 'cd backend && poetry run pytest tests/spikes -q'` | 0 | 85 passed, 0 failed, 0 skipped |
| `python3 -m unittest discover -s tests/ci -p "test_*.py"` | 0 | 66 ran, 0 failed, 0 skipped |
| `bash scripts/check_no_litellm.sh` | 0 | no output |
| `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` (compose slot) | 0 | 13 PASS, 1 FAIL (`response_format`, the known E2-T1 finding; allowed) |
| `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/up.sh stub` (compose slot) | 0 | Kong ready on 127.0.0.1:8100 (stub) |
| smoke, plan form (no apikey header): answer, degrade, aux, embeddings, answer/x | 0 | answer 200, degrade 200, aux 200, embeddings 200, answer/x 404 |
| smoke, with `apikey: dummy-test-key` header: answer, degrade, aux, embeddings, answer/x | 0 | answer 200, degrade 200, aux 200, embeddings 200, answer/x 404 |
| `poetry run python scripts/spikes/s_l1.py --n 3` (no --out) | 0 | stdout UNVERIFIED on every row; no "Verdict: PASS" |
| `poetry run python scripts/spikes/s_e1.py --n 3 --rerank-n 20` (no --out) | 0 | stdout UNVERIFIED on every row; no "Verdict: PASS" |
| `up.sh down` then `docker ps -aq --filter label=fa.spike=s-k1-live` | 0 | listing empty |
| `env -u OPENAI_API_KEY bash .../up.sh live` (compose slot) | 2 | "OPENAI_API_KEY is blank; nothing was started" |
| `OPENAI_API_KEY="   " bash .../up.sh live` (compose slot) | 2 | same refusal, nothing started |
| `make test-integration` (integration slot) | 0 | 127 passed, 0 failed, 0 skipped (660 deselected) |

Post-run checks: `git status --short` empty at dff2f5f; `docker ps -aq --filter label=fa.spike=s-k1-live` empty; no `fa.spike=rc-e2t2-12153` object touched; no `--live` run; `docker compose ls -a` shows no E2-T2 leftovers.

## Failures

None that fail the verdict. The one FAIL in the s_k1 regression is `response_format passes through` (8 of 8 requests status 200, values equal, key order differs at the stub in 8 of 8 requests), the known E2-T1 finding, allowed by the ticket.

Probe note: the first smoke POST to /llm/embeddings with the `apikey` header sent the chat model name and returned 400. That was my probe body, not the stack. Repeated with `text-embedding-3-small` and `dimensions: 1024`: 200.

Observation (not a failure): the s_k1 run prints that the rendered `/tmp/kong.yml` in the Kong container holds the stub key in clear text. The key is a stub value, not a live key, but the design rule says keys come from a vault reference.

## Not run

- `sh -c 'cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'` (CI-only, with `.env.integration`): not in this ticket's done-when and listed under "Not run" in plan.md (`src/` unchanged in this ticket).
- `bash tests/compose/check_compose.sh`, `bash backend/tests/docker/check_image.sh`, `bash tests/kong/check_kong.sh`: not listed in done-when; ticket changes no compose, image or Kong files.
- Frontend checks (`npm ci`, lint, typecheck, coverage, build): `git diff --name-only origin/master...HEAD -- frontend` printed nothing.
- S-L1 and S-E1 live rows and their latencies: UNVERIFIED (stub, no OpenAI key); measured by E2-T2 live run / E9-T1, not here.
