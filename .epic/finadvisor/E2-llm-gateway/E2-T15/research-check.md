verdict: PASS

# E2-T15 research check (attempt 2, on the rewritten `research.md`)

The first check's FAIL `failure-test-order` is fixed. No other claim the plan hangs on broke in the rewrite.

Worktree at `0024905`, unchanged. "reused" = measured or opened by the first check, and the text it supports did not change.
New run: `research/probe/check/row_run.sh` with `stub/row.py` (merged plugin, `kong:3.9.5` on arm64, `--internal` network,
demo keys; all `fa-t15k-` containers, the network and both images removed).

## The failure test (row `langfuse_failure`, change 8, "Why this order")

| mode | same status and bytes, slowest call | POSTs | times each own request id was sent |
|---|---|---|---|
| ok | yes, 45 ms | 1 | 1 1 1 1 1 |
| 401 | yes, 46 ms | 1 | 1 1 1 1 1, one `langfuse_drop reason=status_401` line |
| hang | yes, 46 ms | 1 (seen after 0.8 s) | 1 1 1 1 1 |
| 500 | yes, 47 ms | 8 (first after 1.9 s) | 0 0 0 0 0 (all are the `hang` batch) |
| closed port, new start | yes, 44 ms | - | - |

- Against `queue.lua` `handle()`: a `true` return ends the batch, so `401` (final, change 2) leaves the queue empty; `false`
  retries that batch and everything behind it waits. That is what "Why this order" says. The `40 s` figure follows from
  delay `0.01 * 2^n` (next try near 41 s, then 82 s).
- "each of its request ids is in exactly one POST" holds even if the five calls split into two batches, and it is not
  vacuous: with change 2 removed from the plugin, `401` gave 9 POSTs and counts of 9, and no drop line.
- Change 8 describes `tests-ci.md` correctly (it runs `500`, then `hang`).

## Cost rule (Decision 4)

| case | counts and prices | result |
|---|---|---|
| answer | 7351 / 1000 / 2467 at 1.00 / 0.05 / 5.00, all known | (6351 x 1.00 + 1000 x 0.05 + 2467 x 5.00) / 1e6 = 0.018736 |
| embeddings | prompt 7351; no cached, no completion (`stub_openai.py` `embeddings_reply`); template prices 0.02 / 0.02 / 0 | both exceptions apply: 7351 x 0.02 / 1e6 = 0.00014702 |
| chat, cached or completion missing | prices differ from `price_in` or are not 0 | no cost |

This matches "A missing value is omitted, never guessed": a count is left out of the sum only when its value cannot change it.
The template prices equal `prices.py` (input, cached input, output).

## Checks

| claim or check | result | evidence |
|---|---|---|
| Criteria 1-14 (ticket lines 62-75) and D17 map to facts, files, a named test | ok | ticket lines re-listed; `decision.md:76` = D17; `#` column of the two test tables covers 1-15 |
| "Merged plugin" paragraph | ok | handler read: phases, queue, OTLP, changes 1 and 2, 413 guard, both drop lines; it sends no `completion_start_time`, `level`, `status_message` or span status, and prices a missing cached or completion as 0 |
| `kong/Dockerfile:10,12,23` | ok | COPY 0644 of the template, `KONG_PLUGINS=bundled`, `... error.log crit` |
| `kong/entrypoint.sh:17,21,40-42,55-58,60` | ok | `check_chars`, `require_key`, `EMBED_MODEL`, log level, `set --` |
| `transport.py:36-46,117,146,206,253`; `gateway.py:66-73` | ok | `_ids`, `stream`, `post_json`, `max_completion_tokens`, `apikey`; `tenant_id` passed at `:70` |
| `config.py:185-190,272-277,303-314`; `types.py:81,146`; `tracing.py:213-215`; `logging.py:42` | ok | opened |
| `test_render.py:101,235-240`; `http_cases.py:159-162`; `check_kong.sh:22-24,80`; `kong.yml.tmpl:52-53` | ok | opened |
| `ci-kong.yml:60`; `test_ci_workflow.py:43`; `test_settings.py:123,135`; `check_compose.sh:145`; `docker-compose.yml:46-49,140-151`; `docs/ci.md:24` | ok | opened |
| `git grep -nE "as_type=.generation" -- backend/src` | ok | no match |
| Callers of `KongTransport.stream` / `post_json`; users of `KONG_PLUGINS`, `KONG_NGINX_`, `LANGFUSE_HOST` | ok, reused | first check's `git grep`, same commit |
| CI job lists and guards; `test_settings` key sets | ok, reused | scratch copy: `tests/ci` 71 tests OK |
| Queue full, `queue.lua:337` message, 100-header limit, refused calls and the 413 guard, gzip table, `body_filter` error | ok, reused | `phases/out*`, copied source |
| Langfuse attribute names, `ingestion-version: 4`, exclusive buckets | ok, reused | pages read 2026-12-30 |
| Vault, httpx/h11 header errors, `extra_hosts` 502, D17 refusals | ok, reused | `config/out/`, first check |
| No text out of the merged plugin at `info`; no delay under 401, hang, 500 | ok, reused (delay measured again above) | first check's run |
| Same-file table against E2-T9 | ok, reused | first check |

## Notes for the planner (not fails)

- The merged handler also does not treat `""` as absent for host and keys (`""` is true in Lua). The Traps line says to.
- `langfuse_failure` must clear the stub records at each mode change (`DELETE` on 8091), or "a POST arrived" is empty.
- `stub_langfuse.py` needs the `401` mode, which `tests-ci.md` section 2 does not list.
- No named test covers "cost left out when a count is unknown". No criterion asks; a stub reply without cached tokens would.
- `cached > prompt`: Decision 4 drops the cost but says nothing on `usage_details`, where `input` would go negative.
- `generation_fields`: assert `0 <= ttfc`, as the research says (whole milliseconds).
- Not checked: amd64, several workers, real Langfuse and OpenAI (all marked in the research); library pages not read again.

## Missing

Nothing.
