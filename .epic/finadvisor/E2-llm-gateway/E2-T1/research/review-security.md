verdict: PASS
sha: 4bf860d41a2120b97b4583ead51e6a457c9156e2
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|

No findings. Scope: the delta `f532186..4bf860d` (run.sh plus note text) through the security lens; no full re-review.

`S` = `/private/tmp/claude-501/s/498598513722/scratchpad`, `W` = the worktree. Logs under `S` come from earlier runs (author or reviewers), not from a run of mine.

## Checked and fine

- Secrets: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: 4 commits, no leaks found.
- New run.sh lines cannot print a key, a request body or the caller's header: run.sh:708-709 builds the body from `answer_body()` plus "a" padding and only passes it to `send`; run.sh:720-723 prints only LARGE, the status, the event count, the time spread and two yes/no values (`large_data` is only compared, run.sh:723). No new line reads AUTH or CLIENT_AUTH. `sized` asserts a length only (run.sh:418), so a failure carries no value. `S/final-run.log` lines 72 and 84 are the output; the one `Bearer` match in that log is the row title with the placeholder `<key>` (line 56).

Note sentences (`W/docs/spikes/S-K1.md`, "request body settings" and "large body" table rows, "Chat fallbacks" and "Body limit on chat" bullets):

| sentence | result | evidence |
|---|---|---|
| third start: 1 MB buffer on both, `max_request_body_size` 1048576 on (b) | true | run.sh:806; kong-fallback.yml (preserve-chat `ai-proxy` config) |
| 1500000 bytes: (a) 1.51 s, (b) 0.00 s, status 200, 6 lines, bytes equal | true | `S/final-run.log` 72, 84 |
| both kept body bytes, `usage` chunk, six headers, `cache_write_tokens` | true | `S/final-run.log` 70-76, 82-88 |
| D4 streams at every measured size | true | `S/rev2-ai/size-1m.log` 8-14 |
| reason: unreadable body is an empty table, Kong sees no `stream` and buffers | true (source read) | `S/kong395/kong/llm/plugin/ctx.lua:166-170`; `llm/plugin/shared-filters/normalize-request.lua:133-149` |
| with both settings 1310000 streams and 1330000 does not; with neither, 12000 does not | true | `S/rev2-ai/size-1m.log` 19-20; `nolimit.log` (buffer=None, 12000: 0.00 s) |
| neither route enforces a body size: 1500000 reaches the upstream on both, 200 | true | `S/final-run.log` 72, 84 |
| D4 passes any `model` on | true | `S/final-run.log` 79-80 |
| D4 holds the key in clear text inside the Kong container | true | `S/final-run.log` 77 |
| `preserve` keeps the vault reference | true, for the config | `S/final-run.log` 89. The container env still holds the key on both routes (run.sh `start_kong`, `-e S_K1_AUTH_HEADER`); the sentence does not claim otherwise |
| `preserve` refuses another `model` only in a small body | true | `S/final-run.log` 91 (400), 92 (200 at 1500000) |
| chunked: 1100000 and 1310000 get the 400 | true | `S/rev2-infra/chunked.log` (20 of 20 each) |

- Worktree: `git status --short` empty at 4bf860d. I started no container. The `fa-s-k1-87728-*` containers and network seen during this review belong to another run and were not touched.

## Not checked

- Fresh run of run.sh and my own probe -> every claim had evidence; another reviewer does the fresh run.
- The rest of the diff (ports, routes, unit and lint) -> unchanged since the f532186 security pass.
- Note changes outside keys, model refusal and body limits (the "4 of 8" count, the gzip paragraph) -> outside this brief.
