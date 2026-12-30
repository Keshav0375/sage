# E2-T5 execution

## Tests written

sha: `a80eea8` (worktree `context/.runtime/sde/worktrees/E2-T5`, edits 1 to 12, tree clean). No file of sections B to E changed.

Criterion numbers are the rows of `plan.md`.

### Red today

| Test | Criteria | Failure seen |
|---|---|---|
| `tests/kong/test_render.py::test_routes_and_plugins` | 5, 18, 20 | `127 != 0 : sh: kong/entrypoint.sh: No such file or directory` |
| `::test_blank_key_exits_non_zero` | 5 | same (the control render fails first) |
| `::test_debug_log_level_refused` | 5 | same |
| `::test_rate_limit` | 6 | same |
| `::test_equal_next_key` | 2, 13 | same |
| `::test_optional_blocks` | 3 | same |
| `::test_body_size` | 17, 19 | same |
| `::test_compose_model_env` | 5 | `docker-compose.yml has no kong service` |
| `::test_image_settings` | 16, 21 | `Lists differ: [] != ['FROM kong:3.9.5@sha256:f39e2df1...']` |
| `tests/kong/check_kong.sh` with `http_cases.py` | 1-4, 16, 18-21 | `ERROR: failed to build: unable to prepare context: path "kong" not found` |
| `tests/compose/check_compose.sh` (`RUNTIME=0`) | 7 | `FAIL: kong pin missing` |
| `test_lifespan.py::test_starts_without_anthropic_key` | 14 | `pydantic ValidationError: 1 validation error for Settings` |
| `test_settings.py::test_missing_db_password_fails_boot` | 14 | `'ANTHROPIC_API_KEY' not in ...stderr` fails |
| `test_settings.py::test_voyage_key_loaded` | 14 | kong keys are not in `.env.example` (`>= KONG_ONLY_KEYS`) |
| `test_model_lifecycle.py::test_missing_env_prints_one_line_with_names_and_exits_1` | 14 | stderr names `ANTHROPIC_API_KEY`, not only `DB_PASSWORD` |
| `test_service_gate.py::test_demo_env_file_boots_settings_without_real_secrets` | 14 | `'ANTHROPIC_API_KEY' not in values` fails |
| `tests/ci/test_ci_workflow.py::test_trivy_scans_kong_image` | 8 | `docker build -t finadvisor-kong:scan kong` not found in job `trivy` |
| `::test_kong_jobs_run_the_checks` | 16 | `job kong-config not found` |
| `::test_every_job_is_present`, `::test_every_job_has_a_timeout` | 9 | `job kong-gate not found` |
| `::test_security_jobs_fail_on_a_finding_...` | 8 | `2 != 3` |
| `::test_triggers_...`, `::test_top_level_permissions_...`, `::test_concurrency_...` | 10 | no `ci-kong.yml` (file=3, empty text) |
| `test_workflow_rules.py::test_gate_needs_all_jobs`, `::test_no_workflow_path_filter`, `::test_workflow_basics`, `::test_changes_job_name` | 9, 10 | `the PR workflows are missing` |
| `test_branch_rules.py::test_payload_master`, `::test_payload_main_has_no_ticket_title` | 11 | payload has no `kong-gate` |

Totals: `tests/kong` 9 tests red; backend 5 failed, 114 passed; `tests/ci` 14 failures of 71.

### Green today, on purpose

- `test_settings.py::test_env_example_placeholder_rejected_for_every_secret` and `::test_cognito_keys_loaded`: they allow the new `.env.example` keys.
- `test_branch_rules.py::test_required_checks_are_job_ids` (criterion 12) and `test_workflow_rules.py::test_gate_results` (10).

### Proof that the tests can pass

Trial copy `context/.runtime/sde/tmp/E2-T5-try` (git-ignored): draft Kong files plus minimal B to E wiring. `test_render.py` 9/9, `check_kong.sh` (both modes) all ok, `check_compose.sh` all ok, the four backend files 119 passed. `tests/ci` 71/71 with a throwaway `ci-kong.yml`.

### Proof that they can fail (mutants of the trial copy)

| Mutant | Result |
|---|---|
| no `PROXY_SSL_VERIFY` | `case_tls 502 0: status 200` |
| no `CLIENT_MAX_BODY_SIZE` | `case_size_cap: status 200, not 413` |
| location error log at `notice` | `a query string is in the kong log` |
| no embeddings `Accept-Encoding:gzip` | `case_gzip`: `JSONDecodeError` (cut reply) |
| `response_buffering: true` | **`case_sse` still passes**; the script fails only on the missing `too large chunked body` log line |

### Limits of the checks

- `case_sse` cannot see `response_buffering`: with it on, nginx still passed the stub's chunks through at 0, 0.5, 1.0, 1.5 s. Only `test_render.py` proves the setting.
- `case_retries` cannot see `retries`: Kong does not resend a POST that got a 500. Only `test_render.py` proves `retries: 0`.

### Differences from plan.md (all stricter or safer)

- Backend boot tests (edits 2, 3) also remove `ANTHROPIC_API_KEY`; without that they pass today.
- Edit 4: the deleted assert became `"ANTHROPIC_API_KEY" not in values`. Edit 2 adds `set(keys) >= KONG_ONLY_KEYS`.
- `openai_only_kong` also fails when `kong` does not hold the key.
- `check_kong.sh` does not run `down -v` (it would delete the project's data volumes). It refuses a project that already has containers, removes `kong`, `openai-stub`, the network it made and its own TLS objects. It removes its temp logs with `rm` and `rmdir`.

### For the builder

- Keep the `rm -rf /var/lib/apt/lists/*` line of the plan's Dockerfile. A command guard blocks Bash calls that contain that text, so write the file with the Write tool.

## Attempt 1

sha: `037c40356f6295c173d5a9f2dd13f0cc8d119d22` (on `a80eea8`, tree clean, not pushed)

### Edits (plan.md 13 to 27)

- Backend: `ANTHROPIC_API_KEY` is optional (`config.py`); the client at startup is gone (`main.py`).
- Kong: `kong/Dockerfile` (probe file plus the `login`/`passwd` upgrade step), `kong/kong.yml.tmpl` and `kong/entrypoint.sh` (100755) copied unchanged from `research/probe/combined/`.
- Wiring: `docker-compose.yml`, `.env.example`, `.env.integration`, new `.github/workflows/ci-kong.yml`, `ci-compose.yml`, `ci-security.yml`, `branch_rules.py` (edited, not run).
- Docs: `docs/ci.md`, `docs/repo-layout.md`, `README.md`.
- No test file changed. No `.trivyignore` change. No new dependency.

### Commands (all exit 0)

| Command | Summary |
|---|---|
| `poetry install --with dev` | no dependencies to install or update |
| `pytest` on the four backend files | 119 passed |
| `ruff check`, `ruff format --check`, `mypy src/` | all passed, 118 files formatted, no issues in 33 files |
| `model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` | thresholds match `rerank-3-lite` |
| `scripts/check_no_litellm.sh` | exit 0 |
| `make test-unit` | 661 passed, 126 deselected |
| `make test-integration` (slot integration) | 126 passed, 661 deselected |
| `unittest discover -s tests/ci` | 71 tests OK |
| `unittest discover -s tests/kong` | 9 tests OK; also 9 OK in `python:3.12-slim` (dash, GNU sed) |
| `tests/kong/check_kong.sh` (slot compose) | `ok: check_kong.sh all`: both `config parse` variants, arm64 build, every HTTP case, untrusted 502 / trusted 200 / wrong name 502 |
| `tests/compose/check_compose.sh` (slot compose) | all ok: OpenAI key only in kong; postgres, kafka, valkey, kong, api healthy; `down -v` left nothing |
| `trivy fs` (0.77.0) | 0 findings at HIGH,CRITICAL, `kong/Dockerfile` clean |
| `trivy image finadvisor-kong:scan` | 0 vulnerabilities |

`fa-kong-check:local` was rebuilt: the `/opt/kong` files have the same SHA-256 as the committed ones, the `KONG_*` env is that of the Dockerfile, `login` and `passwd` are `4ubuntu3.4` (image `sha256:89312381...`). No `fa-kong*` or `sde-e2-t5*` container is left. The four YAML files parse.

### Findings fixed

None (first build). No test was found wrong against the ticket.

### Decisions and leftovers

- Plan followed with no change of design.
- Not proven here: `ci-kong.yml` on GitHub runners (arm64 label, path skip, gate), `gh pr checks`, real OpenAI (stub only).
- The limits of `case_sse` and `case_retries` (see "Limits of the checks") stay: only `test_render.py` proves `response_buffering: false` and `retries: 0`.
- An existing dev `.env` needs `OPENAI_API_KEY` and `KONG_LLM_API_KEY`, or every compose command fails.
- The repo's `CLAUDE.md` still says "Anthropic direct, no gateway"; not in the plan, not changed.
- For the executor: post "For the PR" of `plan.md` as a PR comment; the `kong-gate` owner step is in it.
