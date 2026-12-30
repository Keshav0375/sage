verdict: FAIL s-k1-note-overclaims
sha: 0146b0906d671eca65e95e4cc17ed55f041143db

Paths below are relative to `context/.runtime/sde/worktrees/E2-T1`. `$R` = `/private/tmp/claude-501/s/498598513722/scratchpad/rev-infra`.
`$R/probe/run.sh` is a copy of run.sh with raw-socket probes added: `env -u OPENAI_API_KEY bash $R/probe/run.sh | grep PROBE` (ran twice, identical).

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | docs/spikes/S-K1.md:36 (same claim :28; checked only with tiny bodies at backend/scripts/spikes/s_k1/run.sh:526-528) | "A body with another `model` is refused with 400 on the chat and the `preserve` route" is false for a `preserve` body that ai-proxy cannot read because of its size. | With the 1 MB setting, `PROBE main preserve 1500000 model=text-embedding-3-large: status=200 stub="text-embedding-3-large"`: the other model reaches the upstream with Kong's key. At 1000 and 12288 bytes it is 400. With no setting it already passes at 12288. Chat stays refused at 1500000. E2-T5 would rely on the route fixing the model. | Limit the sentence to bodies under the in-memory size, say that above it `preserve` forwards any model, and add that case to row 14 so E2-T5 caps the body itself (for example `request-size-limiting`, not measured here). |
| fix | docs/spikes/S-K1.md:34 (and the row-7 cell); run.sh:191, 384, 575 | The no-setting edge "10241 passes, 12288 fails" is not a property of Kong. It depends on how much body nginx reads together with the headers. | `PROBE defaults chat 10241 one-write: 200 200 200` against `10241 headers-then-body: 400 400 400`; 10800 behaves the same; 11500 fails both ways; 10000 passes both ways. The three run.sh runs all passed 10241 only because of how http.client's two writes happened to arrive. | State the rule: the body is accepted when the part not read with the headers stays under 1.25 x client_body_buffer_size (10240 bytes at 8k), because the limit applies only to a body nginx wrote to a file (3.9.5 `pdk/request.lua:719-738`). Send headers and body separately in the edge probe, or drop 10241 from SIZES. |
| note | docs/spikes/S-K1.md:34 | "Not an exact cap" gives no cap. | Same rule with the 1 MB buffer: 1310000 gets 200, 1330000 gets 400 (`PROBE main chat ...`), so the real cap is about 1.25 MiB, not 1 MB. E2-T16 and E2-T5 need the number. | Add the measured value. |
| note | docs/spikes/S-K1.md:35 | "Body limit on `preserve`: not applied" rests on one size. | It is right that the body is forwarded whole, but the limit still changes behaviour: ai-proxy cannot read the body, so the model check is skipped (first finding). | Reword with the first fix: "not enforced; the body is forwarded unread". |
| note | backend/scripts/spikes/s_k1/run.sh:29 | HUP is not trapped. | SIGHUP cleans up but the script dies by the signal (shell status 129), not the documented exit 2. `python3 $R/clean.py`: `HUP-pid rc -1`, `HUP-group rc -1`. | `trap 'exit 2' HUP INT TERM`, if wanted. |

## Note against fresh runs (3 runs, unchanged code, /bin/bash 3.2.57, all exit 0)

| row | value in the note's result cell | value printed by the fresh runs | equal |
|---|---|---|---|
| 1 | PASS; 1.47 s (needed 1.20 s); 0.00 s default | PASS; 1.47 / 1.50 / 1.51 s, needed 1.20; 0.00 s | yes (timing only) |
| 2 | PASS; field and body equal; `top_k` removed | same | yes |
| 3 | PASS; `none`, `low` | same | yes |
| 4 | PASS; include_usage true; 6 of 6 twice; usage once; `[DONE]` last; no blank line | same | yes |
| 5 | PASS; store false | same | yes |
| 6 | PASS; `POST /v1/embeddings`, bytes equal, key added | same | yes |
| 7 | PASS; `8 * 1024`; 4096, 8193, 10241 pass; 12288, 16384, 20480, 1100000 get 400; 1048576 whole; 1048577 passes (length and chunked); 1500000 400; preserve 1500000 whole | same | yes (but see finding 2) |
| 8 | PASS; one usage line 7351/2467/5813; no error line; unbuffered | same | yes |
| 9 | PASS; 6 of 6 both times | same | yes |
| 10 | PASS; both `{"mode": "explicit"}`, last of 2 parts | same | yes |
| 11 | PASS; 5813, 6199; `openai/gpt-6.1-terra` | same | yes |
| 12 | PASS; both paths, 200 | same | yes |
| 13 | PASS; value on both routes; files hold reference only | same | yes |
| 14 | PASS; 200 / 400 / 200 / 400 with the quoted messages | same | yes (but see finding 1) |

Image digest: note `kong@sha256:f39e2df1...4683`, run prints the same: equal.

Values that differ between the 3 runs: only row 1 `first_to_last` (1.47, 1.50, 1.51 s). No status or edge changed.

## Addendum lines

| line | supporting output | result |
|---|---|---|
| :32 all 14 PASS, no fallback | 14 PASS lines | supported |
| :34 chat limit | row 7 details | matches the output; the edge does not generalise (finding 2) |
| :35 preserve limit not applied | `preserve 1500000 bytes: status=200 stub_received=yes (1500000 bytes)` | supported for that size; see findings 1 and 4 |
| :36 other model refused; absent model | row 14 four lines | the absent part is supported; "refused on preserve" is false for large bodies (finding 1) |
| :37 no blank line after `[DONE]` | row 4 `blank line after data: [DONE]: no` | supported |

## Cleanup (`python3 $R/clean.py`, private TMPDIR per case, leftovers filtered by the run's own pid)

| case | exit | result lines | containers / networks / temp dir left |
|---|---|---|---|
| normal end (and the 3 runs above) | 0 | 14 | none |
| `S_K1_KONG_IMAGE=kong:does-not-exist` | 2 | 0 | none |
| Kong cannot start (copy, unknown plugin in kong.yml) | 2 | 0 | none |
| SIGINT to the script pid, main phase | 2, after 23 s (bash waits for the running checks) | 14 | none |
| SIGINT to the process group (Ctrl-C), main phase | 2 | 0 | none |
| SIGINT group, defaults phase; SIGINT group twice | 2 | 0 | none |
| SIGTERM to the script pid | 2, after 23 s | 14 | none |
| SIGTERM to the group | 2 | 0 | none |
| SIGHUP to the pid or the group | killed by SIGHUP (129) | 0 | none |

Volumes: neither image declares one (`docker image inspect` gives `Config.Volumes` null), so run.sh creates none.

## Checked and fine

- bash 3.2 -> every run above used `/bin/bash` 3.2.57; the could-not-run cases exit 2.
- "so the setting is required" (row 1) -> the defaults variant changes three things at once, so I ran a control: `$R/buf` with only `response_buffering: true` in the main config gives `FAIL ... first_to_last=0.00s`. The conclusion holds, and row 1 can fail.
- FAIL results do not change the exit code -> that control run exited 0.
- kong.yml against arch 6.5 -> retries 0, read and write 65000, `response_buffering: false`, `max_request_body_size` 1048576 on both routes, body buffer 1m and status listen 0.0.0.0:8100 (run.sh), route types, models and `upstream_path` all match. `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s` is not set; no row depends on it. `connect_timeout` is left at the default, and arch names none. Arch 6.5 asks for a "1 MB body buffer", which run.sh uses.
- Secrets -> the auth value is random per run, passed by `-e NAME` (not on the command line), and the config files hold only the vault reference.
- Pins -> the Python image is pinned by digest. Kong is by tag, as the ticket says, and the run prints the digest.
- Exposure -> published ports bind to 127.0.0.1 only.
- Worktree unchanged -> `git status --short` is empty.

## Not checked

- Behaviour of real OpenAI -> no key; the upstream is the stub.
- A Linux host or a CI runner -> the spike is run by hand; only macOS with Docker here.
- Signals during `docker pull` or `docker run` itself -> timing window not forced.
- Whether `request-size-limiting` closes finding 1 -> not run.
- `ruff`, `mypy` and `pytest tests/spikes` -> outside the infrastructure lens.
