# E2-T2 Repo patterns, CI and guards for s_l1.py, s_e1.py and their tests

All paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T2/` unless absolute. Read 2026-12-30.

## Answer

- Script shape: `from __future__ import annotations`; a docstring with the run command from `backend/`; UPPER_CASE constants; an injected `transport` that defaults to None; errors end in `raise SystemExit(message)` carrying only the exception class or HTTP status.
- The existing spike scripts have NO argparse and NO async (`s_v1` uses sync `httpx.Client`; `s_c2` uses boto3). The argparse and exit-code precedent is `backend/scripts/fit_gate.py:148-180`. Async `httpx.AsyncClient` follows the repo rule "Async/await everywhere" (CLAUDE.md).
- The existing spikes write stdout with `print`. No lint forbids it, but the repo rule says no `print`, so use `sys.stdout.write(...)` in the new scripts (Decision 1).
- Tests: `tests.spikes` gives `IN_CHECKOUT` and `REPO_ROOT`; module-level skip, then `from scripts.spikes import ... # noqa: E402`.
- CI: ruff check and format cover the scripts and tests. mypy does NOT cover `scripts/` or `tests/`. The `backend-unit` job runs the new tests. There is no coverage gate and no shellcheck. No guard trips if nothing is added to `.env.example`.

## Evidence

### Existing script pattern (`backend/scripts/spikes/`)
- `s_v1_voyage.py:1-5` docstring: `"""Spike S-V1: ... Not product code.` / `Run from backend/: VOYAGE_API_KEY=... poetry run python scripts/spikes/s_v1_voyage.py`.
- Imports: `s_v1_voyage.py:7-17` (future, stdlib, blank, `import httpx`). Constants `:19-29`.
- Injected transport: `:60` `def measure(api_key: str, transport: httpx.BaseTransport | None = None) -> dict[str, Any]:`; `:64-68` `with httpx.Client(headers=..., timeout=TIMEOUT_S, transport=transport) as client:`. New async form: `transport: httpx.AsyncBaseTransport | None = None`.
- `s_c2_cognito.py:84` injects the client instead: `def run(idp: Any) -> dict[str, Any]:`.
- Missing key: `s_v1:61-62` `raise SystemExit("VOYAGE_API_KEY is not set; nothing was measured")`.
- Errors: `:39` `# Only the class name or status is reported: messages and bodies can echo the key.`; `:43` `failure = type(exc).__name__`; `:49-51` 401/403 abort; `:57` `raise SystemExit(f"Voyage request failed: {failure}")`. `s_c2:145-147` `raise SystemExit(...) from None`.
- Exit codes: `SystemExit(str)` exits 1; `fit_gate.py:148,153,174,180`: `def main(argv: list[str] | None = None) -> int`, `parser.parse_args(argv)`, `return 1`, `sys.exit(main())`.
- Env read only at the entry point: `s_v1:107-108` `print(json.dumps(measure(os.environ.get("VOYAGE_API_KEY", "")), indent=2))`.
- Result writing: neither spike writes a file; JSON goes to stdout and the note is written by hand. `--out` is new.
- stderr precedent: `s_c2:112-115` (`print(..., file=sys.stderr)`); `sys.stdout.write` has no precedent in `scripts/` or `src/` (grep `sys\.stdout` found none).
- Percentiles: `s_v1:92-98` `statistics.quantiles(latencies, n=100, method="inclusive")`, `[49]` and `[94]`.

### Test pattern (`backend/tests/spikes/`)
- `__init__.py:3-5`: `# The dev image and the api container hold tests but no scripts/ or repo-root docs/.` / `REPO_ROOT = Path(__file__).resolve().parents[3]` / `IN_CHECKOUT = (REPO_ROOT / "Makefile").is_file()`.
- `test_s_v1_script.py:9-14`: `from tests.spikes import IN_CHECKOUT` / `if not IN_CHECKOUT: pytest.skip("needs the repo checkout", allow_module_level=True)` / `from scripts.spikes import s_v1_voyage as spike  # noqa: E402`.
- `test_s_v1_script.py:36` `spike.measure(KEY, httpx.MockTransport(timed))`; `:29,33` fake clock via `monkeypatch.setattr(spike.time, "perf_counter", lambda: now[0])`; `:83-87` `pytest.raises(SystemExit)`, then `assert KEY not in str(raised.value)`.
- `test_spike_result_files.py:7-11`: `pytestmark = pytest.mark.skipif(not IN_CHECKOUT, ...)`, `SPIKES_DIR = REPO_ROOT / "docs" / "spikes"`. Each test reads one named file (`:19`, `:46`, `:138`). **No test globs `docs/spikes/*.md`.**
- No `__init__.py` in `backend/scripts/` or `scripts/spikes/`; the import works today (`tests/__init__.py` exists, and `test_fit_gate.py:16` does `from scripts import fit_gate`).
- `backend/tests/conftest.py:160-171`: the autouse `settings_env` deletes only Settings aliases. `KONG_LLM_*` and `OPENAI_API_KEY` are not aliases, so **an ambient value leaks into the tests**: `monkeypatch.delenv(..., raising=False)` for them.

### Checks by path

| Check | backend/scripts/spikes | backend/tests/spikes | docs/spikes | *.sh | E2-T2 trips it? |
|---|---|---|---|---|---|
| `ruff check .` and `ruff format --check .` (`.github/workflows/ci-backend.yml:60-64`, cwd backend) | yes | yes | no | no | only if the code is not clean |
| `mypy src/` (`ci-backend.yml:66-67`) | no | no | no | no | no |
| `pytest -m "not integration"` (`ci-backend.yml:119-121`; `Makefile:41-42`) | imported | run | read by result test | no | tests must pass offline |
| coverage | none: grep `--cov\|fail_under` over the worktree found nothing | | | | no |
| shellcheck | none in CI; the only hit is a comment at `s_k1/run.sh:803` | | | | no |
| `scripts/check_no_litellm.sh:28` (`git grep -il litellm -- .`) | yes | yes | yes | yes | only if the word is written |
| gitleaks over git history (`ci-security.yml:82-85`) | yes | yes | yes | yes | see below |
| trivy `fs --scanners vuln,misconfig` (`ci-security.yml:101-103`): no secret scanner | - | - | - | - | no |
| `backend/.dockerignore`, `Dockerfile:54` (dev copies `tests`), `:66-71` (runtime) | not copied | copied to dev | not copied | - | needs the IN_CHECKOUT skip; `s_l1_passages.json` is not in any image |
| `tests/ci/*` (`test_ci_workflow.py:111-144`) pin workflow text | - | - | - | - | no, no workflow edit |
| `tests/unit/test_import_rules.py:18`: `src/` only | - | - | - | - | no |
| `test_no_hardcoded_models.py:12-21`: `src/`, `claude-*` only | - | - | - | - | no |
| `tests/unit/test_retrieval_static.py:10`: `src/retrieval` only | - | - | - | - | no |
| `test_settings.py:252-260, 305-311`: `.env.example` keys must be read by Settings | - | - | - | - | only if a key is added there |
| `test_service_gate.py:220-227`: no literal of the old dev database password (`"local"+"dev"`) in any `tests/*.py` | - | yes | - | - | do not write it |
| `test_service_gate.py:56, 270-290`: integration count; collects the whole suite in a subprocess | - | yes | - | - | no, if new tests are unmarked and import cleanly |

Lint and pytest config:
- `backend/ruff.toml:1-13`: `line-length = 100`, `target-version = "py312"`, `select = ["E","F","I","N","UP","B","A","SIM"]`, `ignore = ["B008"]`, `known-first-party = ["src"]`; the only per-file ignore is `src/retrieval/interfaces.py` N818. So a custom exception class needs an `Error` suffix (N818), and `print` is not flagged (no T20). Locked ruff 0.15.13.
- `backend/pyproject.toml:64-71`: `asyncio_mode = "auto"`, `testpaths = ["tests"]`, markers `unit`, `integration`, `live` (`live` is deselected unless `LIVE_API_TESTS=1`, `conftest.py:114`; do not mark the new tests).

Gitleaks (v8.30.1, `ci-security.yml:28`; `.gitleaks.toml:5-6` `useDefault = true`; rules from https://raw.githubusercontent.com/gitleaks/gitleaks/v8.30.1/config/gitleaks.toml, accessed 2026-12-30):
- `openai-api-key` needs `T3BlbkFJ` inside an `sk-...` string: a short `sk-unit` placeholder does not match.
- `curl-auth-header` needs `curl` plus `-H`/`--header` with a literal of 8+ characters from `[\w=~@.+/-]`. A `$KONG_LLM_API_KEY` reference does not match (`$` is not in the class). Python `"Bearer " + x` has no `curl`.
- `generic-api-key`: a keyword (`key`, `api`, `token`, `secret`, `auth`, ...) assigned a value of 10+ characters, entropy 3.5. Its allowlist has `^[a-zA-Z_.-]+$`, so a fake key made only of letters, `.`, `_`, `-` (for example `KEY = "unit-kong-key"`, as `test_s_v1_script.py:16`) is never flagged. No digits in fake keys; no `apikey: <random>` examples in docs.

### Env names
- `KONG_LLM_BASE_URL`, `KONG_LLM_API_KEY`, `KONG_LLM_RATE_LIMIT_PER_MINUTE`, `OPENAI_API_KEY`: **none** is in `.env.example` or `backend/src/config.py` (grep `KONG|OPENAI` found nothing in either). `.env.example:51-58` still has `ANTHROPIC_*`.
- Reading `os.environ` in a spike script breaks no guard (the guards read `.env.example` and `src/`); `s_v1:108` already does it. Do not add the names to `.env.example`: `test_settings.py:259` would fail without a Settings field.

### Locked versions (`backend/poetry.lock`)
- httpx 0.28.1 (main; pinned `pyproject.toml:25`), httpcore 1.0.9, anyio 4.16.0, pytest 9.0.3 (dev), pytest-asyncio 1.3.0 (dev), ruff 0.15.13, mypy 2.1.0, respx 0.23.1 (dev; not needed, the ticket says MockTransport), pydantic 2.13.4 (main), pydantic-settings 2.16.4.
- `jsonschema` is not in the lock. For the schema-valid check use pydantic: `ConfigDict(extra="forbid", strict=True)` models and `model_validate_json`. The scripts need no new dependency.

### httpx facts (installed 0.28.1, venv `/Users/keshav/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-if0SgaXh-py3.12/lib/python3.12/site-packages/`)
- Async handler: `httpx/_transports/mock.py:33-43` `await request.aread()`; `response = self.handler(request)`; `if not isinstance(response, Response): response = await response`. A sync client with an async handler raises TypeError (`:25-26`).
- Streamed body: `httpx.Response(200, content=async_gen())` becomes `AsyncIteratorByteStream` (`_content.py:129-131`) and is not preloaded (`_models.py:552` loads only `ByteStream`). Read it with `async with client.stream("POST", url, json=body)` and `aiter_lines()` (`_models.py:1028`). The stream is consumed once, so build a new generator per request.
- Timeout classes: `_exceptions.py:123-161`: `ConnectTimeout`, `ReadTimeout`, `WriteTimeout`, `PoolTimeout` < `TimeoutException` < `TransportError`.
- No total per-request timeout. https://www.python-httpx.org/advanced/timeouts/ (2026-12-30): read "specifies the maximum duration to wait for a chunk of data to be received". httpcore applies `anyio.fail_after(timeout)` to each read (`httpcore/_backends/anyio.py:33`). Default is 5.0 s (`_config.py:246`), so set the client timeout for long answer calls.
- So the 1,500 ms hard timeout is `async with asyncio.timeout(1.5):` around the call. It raises the builtin `TimeoutError`, not an httpx class: count `(TimeoutError, httpx.TransportError)`, and count non-2xx by status code.
- MockTransport has no timeout handling (`mock.py`, whole file). A canned timeout is either a handler that raises `httpx.ReadTimeout("x", request=request)` or an async handler that sleeps past a small injected timeout.

## For the plan

### Files and names
- `backend/scripts/spikes/s_l1.py`, `s_e1.py`: `async def measure_...(..., transport: httpx.AsyncBaseTransport | None = None)` and `def main(argv: list[str] | None = None, transport: ... = None) -> int` using `asyncio.run`; `if __name__ == "__main__": sys.exit(main())`. Over budget: `raise SystemExit("...budget...")`.
- A test of `main()` must be a plain `def` (`asyncio.run` fails inside the loop that auto mode gives `async def` tests).
- Send `apikey` only when `KONG_LLM_API_KEY` is non-blank; base default `http://127.0.0.1:8100/llm`.
- Test names required by the ticket: `test_s_l1_script.py::test_request_body`, `::test_metrics`, `::test_over_budget_aborts`; `test_s_e1_script.py::test_request_body`, `::test_rerank_failure_rate`; `test_spike_result_files.py::test_s_l1_s_e1_notes`.

### Note shape the result test expects
Header as `S-V1.md:1-5` (`# Spike ...`, `Date: ... Ticket: E2-T2.`). One `## Row: <name>` section per thresholded row with the lines `Threshold:`, `Result:`, `Verdict:`, `Fallback:`; threshold above result. Record-only items go in `## Record only` with no verdict. Then `## Fallback`, the command and sample size, and last the addendum.

Stub state, per row: `Result: UNVERIFIED (stub, no OpenAI key)`, `Verdict: FAIL`, `Fallback: not started (not measured, D5)`.

### Proposed assertions
```python
UNMEASURED = "UNVERIFIED (stub, no OpenAI key)"
NOTES = {
    "S-L1": ("ADR-057", ["terra first content delta", "first sentence after first delta",
                         "terra output rate", "terra full answer", "rate tier",
                         "strict-schema streaming"]),
    "S-E1": ("ADR-056", ["embedding query", "rerank 15 latency", "rerank 30 latency",
                         "rerank 15 failures", "rerank 30 failures"]),
}


def _check_note(text: str, spike: str) -> None:
    adr, names = NOTES[spike]
    parts = re.split(r"^## (.+)$", text, flags=re.MULTILINE)
    sections = dict(zip(parts[1::2], parts[2::2], strict=True))
    assert [h.removeprefix("Row: ") for h in sections if h.startswith("Row: ")] == names
    assert "Fallback" in sections
    assert re.search(rf"^Addendum {spike} \(\d{{4}}-\d{{2}}-\d{{2}}\):", text, flags=re.MULTILINE)
    assert adr in text
    stub = UNMEASURED in text
    if stub:
        assert "Verdict: PASS" not in text
    for name in names:
        found = re.search(
            r"^Threshold: .+\n(?:\n)?Result: (.+)\n(?:\n)?Verdict: (PASS|FAIL)\n(?:\n)?Fallback: (.+)$",
            sections[f"Row: {name}"], flags=re.MULTILINE,
        )
        assert found, f"incomplete row: {name}"
        result, verdict, fallback = found.groups()
        if stub:
            assert result == UNMEASURED, name
        else:
            assert re.search(r"\d", result) and "UNVERIFIED" not in result, name
            assert fallback.startswith("none needed") == (verdict == "PASS"), name


def test_s_l1_s_e1_notes() -> None:
    texts = {s: (SPIKES_DIR / f"{s}.md").read_text(encoding="utf-8") for s in NOTES}
    for spike, text in texts.items():
        _check_note(text, spike)
    limit = re.findall(r"^KONG_LLM_RATE_LIMIT_PER_MINUTE: (TBD|\d+)$", texts["S-L1"], re.MULTILINE)
    assert len(limit) == 1 and (limit[0] == "TBD" or int(limit[0]) >= 600)
    # The check must be able to fail (as test_s_k1_has_every_row does).
    bad = texts["S-L1"].replace("Verdict: FAIL", "Verdict: PASS", 1)
    if UNMEASURED in bad:
        with pytest.raises(AssertionError):
            _check_note(bad, "S-L1")
```
In the stub state a `## Record only` line with a number would also break the ticket's "every number is UNVERIFIED": write `Result: UNVERIFIED (stub, no OpenAI key)` there too. The test above does not check that section; add one assert if wanted. A live state with one row left unmeasured would need a per-row `UNVERIFIED` branch; the ticket does not ask for that.

### Traps
- Keep every test offline: MockTransport for every client the script builds, including the hedge call.
- A shared fake clock (`perf_counter` monkeypatch) also reaches httpx's elapsed timer (`_client.py:157`); a lambda returning a value is safe.
- `--live` only labels the run: against `up.sh stub` it would record stub numbers as live. The planner may want a guard; the stub belongs to another part.
- `.gitignore:42` ignores `out/`; do not commit `--out` JSON unless the plan wants it.

## Decisions

1. New scripts use `sys.stdout.write`, not `print`: the repo rule wins over the two older spikes.
2. Schema check with pydantic; no `jsonschema`.
3. Stub rows say `Verdict: FAIL` with `Fallback: not started`: the ticket allows only PASS or FAIL, forbids PASS, and D5 (`.epic/finadvisor/E2-llm-gateway/decision.md:11`) says "not measured" starts no fallback. This departs from the sde:spike default ("the fallback applies").

## Unverified

- No command was run (no shell): ruff, pytest and gitleaks were not executed on anything here, including the proposed test (its long regex line must be split for E501).
- Gitleaks behaviour is read from its rule file, not from a scan.
