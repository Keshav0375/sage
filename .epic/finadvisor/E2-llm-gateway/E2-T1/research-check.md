# E2-T1 research check (second)

verdict: PASS

The three points of the first check (`bad-kong-recipe`) are fixed, and the rewrite (`git diff` of `research.md`, read in full) broke nothing a builder needs. No missing item blocks planning.

`K/` = the 3.9.5 source copy. "Probe 2" = my own throwaway `kong:3.9.5` run of 2026-12-30: `kong.yml` cut from the yaml block of `research.md`, the `sed` variant made from it, the plugin and stub of the first probe (`scratchpad/rc-e2t1/`), scripts in `scratchpad/rc2-e2t1/`. Containers and network are removed. A probe is not a spike result.

## Checked anew

| claim or check | result | evidence |
|---|---|---|
| `run.sh` step 4: one mounted file + `KONG_DECLARATIVE_CONFIG`, `kong.yml` | confirmed | probe 2 "main": chat and embeddings routes answer 200 and reach the stub; no `[error]` line |
| same, `sed` variant + `OPENAI_TEST_PORT=8080` + alias `api.openai.com` | confirmed | 6 lines removed (2 of each); probe 2 "defaults": both routes reach the stub |
| `KONG_DECLARATIVE_CONFIG_STRING` as the way to go | gone | only `research.md:70` (finding) and `:150` ("Never use"); no hit in the three parts |
| row 7 status and message: 400 `request body doesn't contain valid prompts` | agrees | `normalize-request.lua:89-91`; probe 2: chat 20480 (defaults) and 1500000 (1m) give exactly this |
| row 7 source chain | agrees | `plugins/ai-proxy/schema.lua:17-22`, `parse-request.lua:41-48`, `pdk/request.lua:719-738`, `llm/plugin/ctx.lua:146,166-170` |
| row 7 guard | holds | the same text answers a body with no `messages` (`validate_incoming`, `:54-61`); the guard asks for a real `messages` list and a passing small body. Probe 2: 200 small, 200 at 1048576 |
| old 400 message left anywhere | not in `research.md` | `preserve-body-vault-plugin.md:45,54,262` still has it; `research.md:4` names it as a known error and the main file wins |
| `max_request_body_size` does not cap `preserve` | true | `normalize-request.lua:85-92` skips the prompt check, `:106-111` sees an empty table, `llm/init.lua` `is_compatible` returns true for `preserve`. Probe 2: a body with `model: "other"` is refused with 400 when small, and answered 200 and forwarded whole at 20480 (defaults) and 1500000 (1m) |
| 5 criteria and 14 rows | all present | `research.md:10-14`; rows 1-14 each have prediction, source, check, guard. Only rows 7 and 14 changed |
| other rewrite changes (findings, addendum changed items, follow-ups, Unverified) | consistent | diff read; `upstream_url` not referenceable (`llm/schemas/init.lua:184`); the pinned Python digest ran in probe 2 |
| worktree, callers, CI | agree | `git status` clean; `git grep "test_spike_result_files\|scripts/spikes\|docs/spikes"`: docstrings and older notes only; no hit for `spikes` or `shellcheck` in `.github`, `tests/ci`; `check_image.sh` single-file `-v ...:ro` near :39 |

## Still holds from the first check (not repeated)

- Citations of rows 1-6 and 8-14, opened against `K/`; arch quotes 6.5, 12.4, 12.15, not superseded.
- New paths absent, the test file exists, test names named, `ruff.toml` rules and image pin agree.
- D4 fallback texts (Decision R1) cover the "TBD" cells.
- First probe: SSE events 0.5 s apart on the unbuffered route; plugin loads and logs the three token numbers; vault value reaches the stub; non-stream calls work with `response_buffering: false`.

## Notes for the planner (not findings)

- Row 7, "1048576 must reach the stub whole": on the chat route Kong re-encodes and adds `model`, so the stub got 1048615 bytes for a 1048576 request. Compare the parsed message content, not the raw length.
- The `preserve` over-limit finding says "from source, not run". Probe 2 saw it happen; `run.sh` still has no row for it, so the note marks it "from source".

## Missing

None.
