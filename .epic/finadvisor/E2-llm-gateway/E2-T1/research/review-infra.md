verdict: FAIL chat-cap-holds-only-with-content-length
sha: f532186022d24fe5104ce1415d6ed6242d384391

Paths are relative to `context/.runtime/sde/worktrees/E2-T1`. `$R` = `/private/tmp/claude-501/s/498598513722/scratchpad/rev2-infra`.
Logs: `$R/run-full-73679.log` (run.sh), `$R/probe.log` (sizes, `$R/h/p.py`, 3 tries each way), `$R/chunked.log`, `$R/signals.log`, `$R/loaded.txt`.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | docs/spikes/S-K1.md:56 and :21 (probe: backend/scripts/spikes/s_k1/run.sh:474-476) | The chat cap statement ("1310000 bytes pass, 1330000 get the 400") holds only for a body with Content-Length. "1048577 (with Content-Length and chunked) reach the stub whole" depends on how the client writes. | Chunked, 1 MB limit and buffer: 1100000 and 1310000 get 400 both ways (3 of 3; also 20 of 20 sent run.sh's way). 1048577 chunked: 200 in one write, 400 with headers first (3 of 3 each); run.sh's way 200 in 20 of 20. So a chunked body is capped at about 1 MB, not about 1.31 MB. E2-T5 copying "the cap is not 1 MB" would be wrong for chunked callers and tests. | Say "with Content-Length: between 1310000 and 1330000; chunked: about 1 MB (1048577 depends on the writes, 1100000 gets 400)", and print a chunked 1100000 or 1310000 probe in row 7. |
| fix | docs/spikes/S-K1.md:55 and :48; backend/scripts/spikes/s_k1/kong-fallback.yml:9-23, :37 | Neither chat fallback keeps the 1 MB body limit of arch 6.5, and the note does not say so. (a) has no limit setting at all; (b) has `max_request_body_size`, which does not act. The "not enforced" bullet (:57) names `/llm/embeddings` only. | 1500000 byte chat bodies with the configured model and with another model, Content-Length and chunked: 200 on `/llm/d4` and `/llm/preserve-chat`, all bytes at the stub. Today's `llm/v1/chat` route refuses 1330000. A re-plan that takes either fallback loses the chat cap without knowing it. | Add to the "Chat fallbacks" bullet: neither route enforces a body size; each needs its own cap. |
| note | docs/spikes/S-K1.md:21 | "12288 and more get 400" holds for small request headers only. | With one extra 6000 byte header, 12288 bytes in one write: 200 (3 of 3); headers first: 400. The edge counts what nginx did not read with the headers. | Say "with the small headers of this probe", or leave it. |

## Question 1: every size, in one write and headers first (my own Kong, 3 tries each)

| setting | size | one write | headers first | note says | result |
|---|---|---|---|---|---|
| none | 4096, 8193, 10000 | 200 | 200 | pass | true |
| none | 10241, 10800 | 200 | 400 | depends on writing | true |
| none | 11500, 12288, 16384, 20480, 1100000 | 400 | 400 | 400 | true (see note finding for 12288) |
| 1 MB | 1048576, 1048577, 1310000 | 200 whole | 200 whole | whole | true |
| 1 MB | 1330000, 1500000 | 400 | 400 | 400 | true |
| 1 MB, `preserve` | 1500000 | 200, 1500000 bytes | same | same | true |

- No-setting edge: depends on the way of writing (10241 and 10800). 10240 headers first was mixed (2 x 200, 1 x 400); the note claims nothing about it.
- 1 MB cap, Content-Length: 1310000 and 1330000 do not depend on the way of writing. Between them the edge does: 1310720, 1310721 and 1311000 give 200 in one write and 400 headers first.
- 1 MB cap, chunked: see finding 1.
- The 400 message is `request body doesn't contain valid prompts` every time, stub not called.
- Row 14 small bodies, both ways: chat absent 200 `gpt-6.1-terra`; chat other 400; `preserve` absent 200 with no `model`; `preserve` other 400. Messages equal the note.

## 1500000 bytes, another model (both ways of writing)

| route | status | model at the stub | bytes at the stub | note | equal |
|---|---|---|---|---|---|
| (a) `/llm/d4` | 200 | `gpt-6-luna` | 1500000 | passed on | yes |
| (b) `/llm/preserve-chat` | 200 | `gpt-6-luna` | 1500000 | passed on | yes |
| `/llm/embeddings` | 200 | `text-embedding-3-large` | 1500000 | passed on | yes |
| `/llm/answer` (today) | 400 | stub not called | - | refused | yes |

"On `preserve` only for a body Kong can read" holds: `/llm/embeddings` with another model is refused at 1100000 and 1310000 with Content-Length, and passed on at 1330000, and at 1100000 chunked.

## Question 2: the third start

- Loaded config: `/usr/local/kong/.kong_env` in my third Kong says `declarative_config = /tmp/kong.yml`. `diff kong-fallback.yml /tmp/kong.yml` shows one line, :22, the placeholder replaced by the key. `/llm/answer` gets 404 `no Route matched` there, so it did not load `kong.yml`. run.sh's own run: `(a)` and `(b)` answered, and `routes_loaded` passed.
- `kong-fallback.yml` against `kong.yml`, line by line: the only differences are the comments, names and paths; (a) a real `url` and `request-transformer` in place of `ai-proxy`; (b) `route_type: preserve`, `upstream_path` and `upstream_url` for chat, model `gpt-6.1-terra`. So (a) and (b) differ in plugin and service URL, which is what the table compares. `s-k1-hello` is on both.
- Against arch 6.5: retries 0, read and write 65000, `response_buffering: false` on both; body buffer 1m at run.sh:800; vault reference on (b). (a) has no body limit (finding 2). `key-auth` and `rate-limiting` are E2-T5's. `connect_timeout` is default in both files; arch names none.

## Signals and failures in the third phase (/bin/bash 3.2.57, copy of the tree)

Leftovers filtered by the run's own pid; temp dir path recorded by a `mktemp` shim. "starting" is while the third Kong starts; "checks" is while `checks.py fallback` runs. Signals go to the process group.

| case | exit | containers, networks | temp dir |
|---|---|---|---|
| INT, starting and checks | 2 | none | removed |
| TERM, starting and checks | 2 | none | removed |
| HUP, starting and checks | 2 | none | removed |
| TERM to the script pid only, checks | 2 (after the checks end) | none | removed |
| broken `kong-fallback.yml` (`no-such-plugin`) | 2, `could not run: Kong did not get ready`, Kong's error printed | none | removed |

The 14 result lines are already printed before the third start, so a failure there gives exit 2 with a complete table above it. That matches the header's "Exit 2: a check could not run".

## Earlier findings

| item | state | evidence |
|---|---|---|
| finding 2 (large `preserve` body with another model) | closed | row 14 prints 200 `text-embedding-3-large`; addendum :57-58; my probe |
| finding 3 (no-setting edge, cap) | closed for Content-Length; chunked open (finding 1) | edge probed both ways in row 7; cap stated at :56; the buffer reason matches `pdk/request.lua:719-738` |
| HUP note | closed | `trap 'exit 2' HUP INT TERM`; HUP exit 2 in both instants |
| cleanup paragraph | holds | table above; normal run exit 0 |

## Checked and fine

- run.sh with `/bin/bash` 3.2.57, `env -u OPENAI_API_KEY` -> exit 0; 13 PASS, row 2 FAIL, as the note says; digest `f39e2df1...4683` equal; every row 7, row 14 and fallback value equals the note (row 2 `sufficient` first was 3 of 8 here, 5 of 8 in the note: random per call, as the note says).
- Worktree -> `git status --short` empty, HEAD unchanged.
- My containers and network (`rev2infra-*`) removed; no other reviewer's container touched.

## Not checked

- Real OpenAI -> no key; the upstream is the stub.
- A cap for any route (`request-size-limiting`, `client_max_body_size`) -> not run; belongs to E2-T5.
- Signals during `docker pull` or inside one `docker run` call -> timing window not forced.
- HTTP/2 callers, Linux host -> not run.
- `ruff`, `mypy`, `pytest` -> other lenses.
