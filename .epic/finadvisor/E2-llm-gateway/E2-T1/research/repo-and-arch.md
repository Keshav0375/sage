# E2-T1 What the repo and the arch require of the S-K1 files

Paths: `WT/` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T1/`, `ARCH/` = `/Users/keshav/Projects/sage/context/finadvisor/arch/`, `T/` = `/Users/keshav/Projects/sage/context/finadvisor/epic/E2-llm-gateway/tickets/`. Kong behaviour is not covered (other parts).

## Answer

- Files (T/E2-T1:25-29, 57): `backend/scripts/spikes/s_k1/{stub_openai.py, kong.yml, run.sh, plugins/kong/plugins/s-k1-hello/{handler.lua,schema.lua}}`, `docs/spikes/S-K1.md`, plus `test_s_k1_has_every_row` added to the existing `backend/tests/spikes/test_spike_result_files.py`. No compose, settings, `.env.example`, workflow or dependency change.
- Guards that can really fail: ruff on `stub_openai.py` and the test (N802 on `do_POST`/`do_GET`, A002 on `log_message(format)`, E501, format check), gitleaks on a secret-looking demo string (unproven), `*litellm*` wording. Nothing else reads the new files.
- The note: title, `Date:`/`Ticket:` line, command, `## Model egress` (14-row table), then `## ADR-054 addendum` as the last section.

## Evidence

### Binding arch text

`ARCH/deep-dive/06-interfaces-and-contracts.md`, "### 6.5 Kong routes and plugins (OSS 3.9.5, DB-less; D22, D29, D33, D34, ADR-054)":
- :92 "Which plugins load unlicensed and the SSE behaviour are spike S-K1 (D26)."
- :94 "Plugins on each of the five routes: `key-auth`, `rate-limiting`, `ai-proxy`, `langfuse-tracer`."
- :104 "`ai-proxy` in 3.9 fixes one model per plugin and has no embeddings route type (`llm/v1/embeddings` needs 3.11), so each route has one model, and embeddings use `preserve` (UNCONFIRMED; fallback: a plain Kong service with `request-transformer` that adds the key)."
- :106 "**Body size:** set `ai-proxy` `max_request_body_size` and the Kong body buffer to 1 MB (ASSUMPTION); plugin default UNCONFIRMED (S-K1)."
- :108 "the OpenAI key lives only in Kong (Kong `env` vault reference)"
- :109 "Kong service read and write 65,000 ms; retries 0; `response_buffering=false`"

`ARCH/deep-dive/10-open-questions.md:11`, "### 10.1 Phase 0 spikes": "Kong 3.9.5 without a licence: which OSS plugins load unlicensed; `ai-proxy` chat SSE not buffered; pass-through of `response_format`, `reasoning_effort`, `stream_options`, `store`; body size; `preserve` for embeddings; custom plugin loading and trace export; `x-ratelimit-*` headers back, `prompt_cache_options` and breakpoints through, `cache_write_tokens` in `usage` | D22, D33, D34, 06.5 | embeddings: plain Kong service with `request-transformer` that adds the key; other parts: TBD"

`ARCH/deep-dive/12-ai-system.md`, "### 12.4 Answer call ...":
- :87 "Answer call: model `gpt-6.1-terra`, streamed, no tools, `max_completion_tokens=1200`"; the sample request :90-115 has `reasoning_effort: "none"`, `stream: true`, `stream_options: {"include_usage": true}`, `store: false`, `response_format` `json_schema` `cited_answer`.
- :118 "The request sends `prompt_cache_options: {"mode": "explicit"}` and `prompt_cache_breakpoint` on the last content part of the static policy; rerank and aux calls send explicit mode with no breakpoint." / "The gateway reads `usage.prompt_tokens_details.cache_write_tokens` ... E2-T1 must prove that Kong passes these fields." / "`store: false` is sent where the endpoint supports it (UNCONFIRMED through Kong)."
- :236 (12.14) "S-K1 (grown): on Kong 3.9.5 without a licence, `ai-proxy` chat SSE not buffered; pass-through of ...; body size; `preserve` for embeddings; custom plugin loading and trace export."

`ARCH/deep-dive/12-1-token-limits-and-cost.md`, "### 12.15 OpenAI token limits, tiers and shed ladder":
- :40 "It starts when the remaining tokens (OpenAI headers) are < 20%, or on a 429 `slow_down`."
- :48 "Recovery: a level ends at the time in `x-ratelimit-reset-tokens` or `retry-after`. With neither, one call tests it after 10 s."
- :49 "If Kong does not pass the headers (E2-T1), only 429 and `retry-after` drive the ladder."

`ARCH/decision-logs.md`, "## ADR-054: Model egress through Kong, custom `langfuse-tracer` plugin":
- :623 "Each route has one model (`ai-proxy` 3.9 fixes one model per plugin)"; "The OpenAI key lives only in Kong (SSM SecureString, Kong `env` vault reference)."
- :627 "It reads `usage` in `body_filter` (3.9.1 returns no token metadata for streams, so the api always sends `stream_options: {include_usage: true}`)"
- :631 "**Spike.** S-K1 (grown): ... edge SSE no-buffer; ... custom plugin loading and trace export. ... Fallback: embeddings use a plain Kong service with `request-transformer` that adds the key; other parts TBD."
- :637 "**Trigger to revisit.** S-K1 fails; a Kong licence; Kong OSS stops at 3.9.x."
- :643 (amended v3.3) "Kong is a separate internal service that serves `/llm/*` only." / "The loopback `ip-restriction` rule goes (ADR-070)."

Also `ARCH/architecture.md:46` (risk table) repeats the S-K1 row: "Embeddings: plain Kong service with `request-transformer` that adds the key; other parts: TBD".

Addendum style (`ARCH/decision-logs.md:811`): "Addendum S-V1 (2026-12-23): FAIL, ... ; fallback: ... Result: FinAdvisor `docs/spikes/S-V1.md`." Also :771 and :897 use "Addendum (date, ticket as built): ...".

### Ticket against arch (differences)

1. Arch keeps "which OSS plugins load unlicensed" (06:92, 10:11) and "trace export" (10:11, 12:236, ADR-054:631). The ticket puts trace export out of scope (T/E2-T1:54) and has no row for `key-auth` / `rate-limiting` loading. Do not add rows (the 14 are fixed). E2-T2 expects no `apikey` on the spike Kong (T/E2-T2:20), so do not put `key-auth` in the spike `kong.yml`. So unlicensed load of those two is first proven in E2-T5.
2. ADR-054:631 still lists "edge SSE"; the ticket removed it (T/E2-T1:20); arch 6.5 has no user route (06:92). Ticket agrees with the newer arch.
3. Ticket says "One section `## Model egress`" (:29) and also "The note ends with `## ADR-054 addendum`" (:52). Write both H2s.
4. Ticket row fallbacks "TBD (report to the boss)" match arch "other parts TBD". The x-ratelimit fallback (:45) matches 12.15:49. The 1 MB fallback (:43) matches 6.5:106.
5. Arch 6.5:109 sets `response_buffering=false`, retries 0, timeout 65,000 ms for the product. The ticket is silent. Mirror `retries: 0` (T/E2-T2:27 expects it) and `response_buffering` in the spike `kong.yml` so the SSE row tests the arch setting; which field does what is for the Kong parts.
6. Ticket arch_ref anchor for 6.5 (`...adr-054`) differs from the file's `<a id="65-...-edge-only-d22-r4">` (06:89). Cosmetic.

### Patterns to copy

- Bash header: `#!/usr/bin/env bash`, comment block (ticket key, needs, usage "from any directory", knobs), `set -euo pipefail`, `ROOT="$(cd "$(dirname "$0")/../.." && pwd)"` (WT/tests/compose/check_compose.sh:1-12), `fail() { echo "FAIL: $*" >&2; exit 1; }` (:22), `cleanup` + `trap cleanup EXIT` (:24-33), `mktemp -d` work dir (:18), `ok: ...` lines (:52), `KNOB="${KNOB:-default}"` (:14-17). `run.sh` sits at depth 4, so its repo root is `../../../..`.
- Throwaway container: `docker run -d --rm --name "$C" ... -p 127.0.0.1::5432`, poll loop, `docker port` for the port (WT/backend/tests/docker/check_image.sh:116-125); `python3 -I - args <<'PY_EOF'` heredoc (:74).
- Host ports bind 127.0.0.1 only (check_compose.sh:61).
- Python image pin: `python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14` (WT/backend/Dockerfile:10, 16, 30, 43, 60).
- Note header: `# Spike S-V1: ...`, `Date: 2026-12-23. Ticket: E1-T1.` (WT/docs/spikes/S-V1.md:1-3), `## Command and sample` (:14).
- Not found: no `docker network` or `--label` use in the repo (grep `docker network|--network|--label` over `*.sh,*.yml,Makefile`); those are new here.

### Guards

| Guard | Result | Grep / read |
|---|---|---|
| `ruff check .` from `backend/` (ci.yml:68-69), rules `E F I N UP B A SIM`, line 100, py312 (WT/backend/ruff.toml:1-6); no `exclude` | HIT: `stub_openai.py` and the test | Read ruff.toml |
| `ruff format --check .` (ci.yml:71-72) | HIT: same files | ci.yml |
| N802 on `do_GET`/`do_POST` | HIT unless decorated. Ruff docs: "This rule exempts methods decorated with @typing.override." Use `from typing import override` + `@override` (3.12) rather than `noqa`. No ignore-names in ruff.toml | docs.astral.sh/ruff/rules/non-lowercase-function-name/ |
| A002 on `log_message(self, format, *args)` | HIT unless decorated: "Function definitions decorated with @override or @overload are exempt from this rule by default." | docs.astral.sh/ruff/rules/builtin-parameter-shadowing/ |
| `print` | No ruff hit (`T20` not selected, ruff.toml:5). Repo rule still says no `print` (WT/CLAUDE.md "never `print()`"): use `sys.stdout.write` + flush, or `python -u` | ruff.toml |
| mypy | No hit: CI runs `mypy src/` only (ci.yml:74-75; strict, pyproject.toml:44-50). Keep full type hints and `from __future__ import annotations` anyway | Read |
| pytest | HIT: `testpaths = ["tests"]` (pyproject.toml:66), job `backend-unit` runs `-m "not integration"` (ci.yml:126); unmarked = unit (conftest.py:117-118) | Read |
| Docker image suite | The dev image has `tests` but no `scripts/` or root `docs/` (Dockerfile:51-54; tests/spikes/__init__.py:3-5). The new test must stay under the module `pytestmark` skipif (test_spike_result_files.py:9) | Read |
| test_service_gate | No per-file count hit (unit test). HIT only if a `tests/*.py` contains the word "local"+"dev" (test_service_gate.py:220-227) | Read |
| `test_no_hardcoded_models` | No hit: scans `backend/src` for `claude-*` only (:7-20) | Read |
| `test_retrieval_static` | No hit: scans `src/retrieval` (:10, 30) | Read |
| `scripts/check_no_litellm.sh` | No hit unless a new file says the word: `git grep -il litellm` over all tracked files (:28) | Read |
| `scripts/check_no_skips.sh` | No hit: reads only the integration log (ci.yml:234-238) | ci.yml |
| `tests/ci/*` | No hit: no workflow changes; `.github` scan is for ".[dev]" (test_ci_workflow.py:77-80) | Read |
| `check_compose.sh` | No hit: the `kong` rejection is on compose config images only (:55, 58); compose unchanged | Read |
| repo-layout doc | No hit: grep `repo-layout` in `*.py,*.sh,*.yml,*.toml` found nothing. It lists neither `backend/scripts/spikes` nor `docs/spikes`; no edit needed | Grep |
| gitleaks | Possible HIT: history scan, default rules + `.gitleaks.toml` (ci.yml:320-323), no `.gitleaksignore` allowed. Whether a demo `Bearer ...` string fires is UNVERIFIED. Use `demo-openai-api-key` (no `sk-`, T/E2-T5:40), build the header from a variable, never a literal `Authorization: Bearer x` | Read |
| trivy | No new Dockerfile; `fs --scanners vuln,misconfig` has no secret scan (ci.yml:341) | Read |
| `.gitignore` | No hit on the new paths; `*.log` is ignored (:64), so logs belong in `mktemp`, not the repo | Read |
| `.dockerignore` | No hit: does not exclude `scripts/`, but the Dockerfile copies no `scripts/` (:51-54, 67-71) | Read |

Library versions (backend/poetry.lock): ruff 0.15.13 (:2722-2723), mypy 2.1.0 (:1777-1778), pytest 9.0.3 (:2451-2452). The ruff doc pages are "latest", not 0.15.13: run `ruff check` to confirm.

## For the plan

### `test_s_k1_has_every_row`

How the two existing tests parse: read the note from `SPIKES_DIR / "S-V1.md"` by fixed name (test_spike_result_files.py:11, 19, 46), split sections with `re.split(r"^## Measurement \d", text, flags=re.MULTILINE)` (:21), and check lines with `re.search(..., flags=re.MULTILINE)` (:29-32; `line()` helper :48-49).

Shape:
- Write a helper `_check_s_k1(text: str) -> None` (assertions), call it on the real note, then on mutated copies inside `pytest.raises(AssertionError)` (same good/bad self-check idea as unit/test_retrieval_static.py:30-35). Guard each mutation with `assert bad != text`.
- Sections: `parts = re.split(r"^## (.+)$", text, flags=re.MULTILINE)`, then `dict(zip(parts[1::2], parts[2::2]))`. Require `Model egress` and `ADR-054 addendum`, the addendum last.
- Table: lines of `Model egress` starting with `|`; drop header and `---`; header must be `question | command or check | result | fallback` (T/E2-T1:33). Split with `re.split(r"(?<!\\)\|", line.strip())[1:-1]`, strip, require 4 non-empty cells. So no bare `|` in command cells (no shell pipes).
- Require `[cells[0] ...] == list(FALLBACKS)`: exactly 14 rows, literal names, in order. Keys and fallbacks, copied from T/E2-T1:37-50 (split long literals for E501):

| # | question (first cell, exact) | fallback (exact) |
|---|---|---|
| 1 | `` `ai-proxy` chat SSE is not buffered `` | TBD (report to the boss) |
| 2 | `` `response_format` passes through `` | TBD (report to the boss) |
| 3 | `` `reasoning_effort` passes through `` | TBD (report to the boss) |
| 4 | `` `stream_options` passes through, and the `usage` chunk comes back `` | TBD (report to the boss) |
| 5 | `` `store: false` passes through `` | TBD (report to the boss) |
| 6 | `` `route_type: preserve` with `upstream_path: /v1/embeddings` works `` | `` plain Kong service + `request-transformer` that adds the key `` |
| 7 | `` `ai-proxy` body size default `` | set 1 MB (arch ASSUMPTION); if 1 MB still fails, TBD |
| 8 | `` The custom plugin loads (`KONG_PLUGINS=bundled,s-k1-hello`) and reads `usage` from a stream in `body_filter` `` | TBD (report to the boss) |
| 9 | `` `x-ratelimit-*` response headers (requests and tokens) come back to the caller `` | `` the shed ladder runs on 429 and `retry-after` only (arch 12.15) `` |
| 10 | `` `prompt_cache_options` and `prompt_cache_breakpoint` pass through `` | TBD (report to the boss) |
| 11 | `` `cache_write_tokens` comes back in `usage` `` | TBD (report to the boss) |
| 12 | `` `upstream_url` (the `OPENAI_UPSTREAM_URL` test stub) redirects the `openai` provider, chat and `preserve` `` | TBD (report to the boss) |
| 13 | `` The provider auth header can come from an env vault reference (`{vault://env/...}` holding `Bearer <key>`) `` | TBD (report to the boss) |
| 14 | `` What `ai-proxy` does when the body's `model` is absent or differs, per route type `` | record only |

- Rows 9, 10, 11 are the three of criterion 4 "by name"; the full list covers them.
- Result cell: must match `^(PASS|FAIL)\b`; only rows 7 and 14 may instead be a recorded value (start it `recorded: ...`).
- Fallback cell equals the dict value on every row (covers criterion 3 without a special case).
- Addendum: a line matches `^Addendum S-K1 \(\d{4}-\d{2}-\d{2}\):`. For each FAIL row, one line of the addendum section must contain both the question text and its fallback (criterion 3). If any FAIL, the section must not contain `model egress confirmed`. Line shape: `Addendum S-K1 (2026-12-30): FAIL <question>; fallback: <fallback>. Result: FinAdvisor `docs/spikes/S-K1.md`.` (repeat per FAIL). No FAIL and nothing changed: `Addendum S-K1 (<date>): model egress confirmed. Result: ...`. "Changed" items (ticket :52) cannot be checked by the test.
- Do not require PASS anywhere: a FAIL note with its fallback is a valid result.

One mutation per rule (each must turn red):

| Rule | Mutation |
|---|---|
| `## Model egress` exists | rename the heading |
| 14 rows | delete one row |
| literal names | change `x-ratelimit-*` to `ratelimit` in row 9 |
| 4 non-empty cells | remove one row's fallback cell |
| result value | set a non-7/14 result to `UNKNOWN` |
| fallback literal | change row 6 fallback to `TBD` |
| addendum heading | rename `## ADR-054 addendum` |
| addendum last | append `## Other` |
| addendum line prefix | remove `Addendum S-K1 (` |
| FAIL named in addendum | flip one row's result `PASS` to `FAIL`, addendum unchanged (also removes "confirmed" rule overlap: add a second case below) |
| no "confirmed" with FAIL | flip to FAIL and also append the proper FAIL line while keeping `model egress confirmed` |

If the real note already has FAIL rows, build the last two mutations from its own text.

### `run.sh` skeleton (words)

1. Header as above. Needs docker and host `python3` (check_compose.sh already needs both). Never reads `OPENAI_API_KEY` or any host key; it sets its own demo value `Bearer demo-openai-api-key` and passes it only to the Kong container with `-e` for the env vault reference. Name the variable something other than a real host variable.
2. Names: prefix `S_K1_PREFIX` default `fa-s-k1-$$` (as `fa-check-pg-$$`, check_image.sh:116): network `<prefix>-net`, containers `<prefix>-stub`, `<prefix>-kong`, label `fa.spike=<prefix>` on each. `kong.yml` must be static, so give the stub a fixed network alias (`openai-stub`, port 8080) and use it in `upstream_url`.
3. Stub: in a container on the private network, the pinned `python:3.12-slim` above, `stub_openai.py` mounted read-only, `python -u`. No host port, no `host.docker.internal` (that needs `--add-host host.docker.internal:host-gateway` on Linux, check_image.sh:132, and binding the host stub beyond loopback). Stub records: one JSON line per request (path, headers, body) on stdout; checks read `docker logs <stub>`. Gap and port as env with the ticket's defaults (500 ms).
4. Kong: `kong:3.9.5` (pull first; on failure print why and exit 2, ticket :22 "stop and report"), same network, proxy published `127.0.0.1::8000` (read with `docker port`; allow `KONG_HOST_PORT` override, E2-T2 needs 8100), `kong.yml` and the plugin folder mounted read-only, `KONG_PLUGINS=bundled,s-k1-hello`. Env var names for config and plugin path: Kong parts. Record the image digest in the note for E2-T5.
5. Readiness: bounded poll (about 60 x 0.5 s) until the proxy answers and the stub runs; on timeout or container exit, `docker logs` then exit 2. If Kong will not boot only because of the plugin or vault reference, that is a row 8 / row 13 FAIL, not an abort: start a reduced config and finish the other rows (ticket :52).
6. Cleanup: `trap cleanup EXIT` set before the first `docker` create: `docker rm -f` both, `docker network rm`, remove the temp dir, all with `|| true`. Add `INT TERM` traps that `exit`, so EXIT runs.
7. Checks: one function per row, run so that a failure never trips `set -e`. Exactly 14 lines starting `PASS ` or `FAIL ` followed by the row question; details (missing header or field, recorded value) on indented lines so the count stays 14. Row 9 requires all six `x-ratelimit-{limit,remaining,reset}-{requests,tokens}` with the stub values; row 10 both fields; row 11 both streamed and non-streamed values. A missing item = FAIL.
8. Row 1: measure on the client; with a 500 ms gap, assert the first chunk arrives well before the end of the stream. Comparing host and container clocks is fragile. Row 7 needs a second Kong start (no setting, then 1 MB plus 1 MB buffer): generate the variant in the temp dir; remove the first container before or reuse the name.
9. Exit: 0 when all 14 checks ran, whatever PASS/FAIL; 2 when a check could not run (no docker, pull failed, Kong not up, client script crashed). The checker must distinguish "assertion false" (FAIL) from "exception" (could not run).
10. Row 13 also checks the mounted `kong.yml` holds no key (grep for the demo value returns nothing).
11. Criterion 1 command: `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh`; after it, `docker ps -aq --filter label=fa.spike` must be empty.

### What E2-T2 and E2-T5 need to reuse

- E2-T2 (T/E2-T2:27-29, 60): adds `kong-live.yml` (four POST routes, `retries: 0`, env vault key), `up.sh stub|live|down` with Kong on `127.0.0.1:8100` only, and changes `stub_openai.py` (schema-valid streamed answer, `cache_write_tokens`, rerank scores for sent ids, 1024-number vector). So: route paths under `/llm/...` in the spike `kong.yml` (scripts call `{KONG_LLM_BASE_URL}/{route}`, T/E2-T2:20), one response-builder function per endpoint in the stub, and stable alias/port. Do not write `up.sh` in E2-T1.
- E2-T5 (T/E2-T5:25, 57-58): copies the stub to `tests/kong/stub_openai.py`, uses it in a compose override with `OPENAI_UPSTREAM_URL`; E2-T15 extends it. Keep the stub one stdlib file, bind `0.0.0.0`, config by env.

### Traps

- Old `CLAUDE.md` says Anthropic direct and "Ask the user"; the arch wins.
- `kong:3.9.5` is not local (epico note line 52-53: only 3.9.4); it must be pulled.
- Body over 1 MB in row 7: generate in Python, do not write a fixture file.

### Follow-ups: who reads which S-K1 result

| Ticket | Reads | Source |
|---|---|---|
| E2-T2 | all fallbacks; `x-ratelimit-*` (rate tier "TBD if Kong drops them"); stub, `kong.yml` | T/E2-T2:20, 27-29, 35 |
| E2-T5 | embeddings route (rows 6, 12), vault header (13), body size (7), SSE (1) | T/E2-T5:20, 24, 35 |
| E2-T6 | pass-through rows 2-5, 10, 11; `model` behaviour (14). "where they differ from the request below, the spikes win" | T/E2-T6:20 |
| E2-T12 | `x-ratelimit-*` row (9): FAIL means only 429 and `retry-after` | T/E2-T12:45 |
| E2-T15 | plugin loading and `usage` in `body_filter` (8) | T/E2-T15:20 |

The ADR-054 addendum paste into the sage decision log is a follow-up (the factory does not edit arch). `trace export` and unlicensed `key-auth`/`rate-limiting` loading stay open after S-K1 (difference 1).

## Decisions

- Stub runs in the pinned `python:3.12-slim` container on a private network, records to stdout: no host port, no key, works on Linux and macOS.
- Fallback cells carry the ticket's literal text on every row (column "fallback" of the ticket's table), not "none needed"; the ticket shape wins over the S-V1 `Verdict:`/`Fallback:` shape.
- One `PASS`/`FAIL` line per row (14); per-header and per-field detail is indented, which satisfies criteria 1 and 4 together.

## Unverified

- That ruff 0.15.13 flags `do_POST` without `@override` and honours the exemption (latest docs only; not run, no shell).
- Whether any gitleaks default rule fires on the demo strings; whether trivy misconfig reads `kong.yml`.
- That the python image digest is present locally or pulls on arm64 (not run).
- All Kong behaviour, including config and plugin env var names (other parts).
- "Three rows by name" in criterion 4 is read as rows 9, 10, 11, not six separate header rows.
