# E2-T3 Exact rule list for backend/tests/unit/test_import_rules.py

## Answer
Tree read: `context/.runtime/sde/worktrees/E2-T3/backend`. Paths below are relative to `backend/`.

The rules pass on today's code with no allowlist and no exception. Scan `src/**/*.py` only (not tests, scripts or migrations).

| Id | Rule text | Verdict today |
|---|---|---|
| R1 | A file other than `src/main.py` or one under `src/api/` must not import `src.api` or anything below it. | PASS. The only importer is `src/main.py:117`. |
| R2 | A file under `src/llm_gateway/` must not import `src.chat_pipeline` (or below), and may import from `src.retrieval` only the modules `src.retrieval.interfaces` and `src.retrieval.types` (or names from them). | PASS, vacuous: `src/llm_gateway/` does not exist. |
| R3 | A file under `src/retrieval/` must not import `src.chat_pipeline` (or below), and may import from `src.llm_gateway` only `src.llm_gateway.interfaces` and `src.llm_gateway.types` (or names from them). | PASS. `retrieval` imports neither package. |

`src/chat_pipeline/` does not exist either. `src/api/` and `src/retrieval/` exist. The arch puts no other limit on `chat_pipeline`, so none is added.

### How the scanner resolves an import (this makes the rules exact)
1. `ast.walk` over the whole tree, so imports inside functions and under `if TYPE_CHECKING:` count, with no exemption.
2. Targets: `import a.b` gives `a.b`. `from M import n` gives `M.n` for every alias (`*` too). So `from src import api` gives `src.api`, and `from src.retrieval import x` gives `src.retrieval.x`.
3. Relative imports (`level > 0`): `pkg = path.relative_to(root).with_suffix("").parts[:-1]` (right for `__init__.py` too), `base = pkg[: len(pkg) - (level - 1)]`, `M = ".".join([*base, module] if module else base)`.
4. "t is in P" means `t == P or t.startswith(P + ".")`.
5. R2/R3 violation: t is in `src.<other>` and not in `src.<other>.interfaces` and not in `src.<other>.types`. A re-export through `__init__` (`from src.retrieval import Passage`), `import src.retrieval` and `from src import retrieval` all fail.
6. The file exemption in R1 is the path `src/main.py` exactly (not any `main.py`) or prefix `src/api/`. api to api stays legal, absolute or relative.

Imports by string are not checked. The only one in `src` is `uvicorn.run("src.main:app", ...)` at `src/entrypoint.py:70`, which targets `main`, not one of the four packages. There is no `importlib`, `__import__` or `import_module` in `src`. A one-line `shortcut:` comment in the test should say so.

### Run in CI
- `backend-unit` runs it with no change: `poetry run pytest -m "not integration" -v --tb=short` (`.github/workflows/ci.yml:126`). `testpaths = ["tests"]`, and an unmarked test is marked `unit`.
- `backend-static` can run it too. The step to add (job working directory is already `backend`, dependencies already installed by `poetry install --with dev`): `poetry run pytest tests/unit/test_import_rules.py -q`.
  - No service and no new env. `tests/conftest.py` only imports `Settings` at module level (line 18); its autouse fixture (lines 160-171) sets every required key per test from `TEST_ENV`; `TEST_DATABASE_URL` (line 73) is only built, never connected.
- The split in this ticket moves both jobs to `ci-backend.yml`. `tests/ci/test_ci_workflow.py:85-96` lists the commands `backend-static` must hold; add `tests/unit/test_import_rules.py` to that tuple.

## Evidence

### Every import to or from the four packages (in `src`)
| Line | Import | Kind |
|---|---|---|
| `src/main.py:117` | `from src.api.probes import router as probes_router` | into api, inside `create_app()` |
| `src/api/probes.py:13` | `from src.config import Settings` | out of api |
| `src/api/probes.py:14` | `from src.db.rls import UnsafeRoleError, assert_role_safe` | out of api |
| `src/api/probes.py:15` | `from src.model_lifecycle import check_models` | out of api |
| `src/retrieval/embeddings.py:21` | `from src.config import Settings` | out of retrieval |
| `src/retrieval/embeddings.py:22` | `from src.retrieval.interfaces import EmbedUnavailable, InputType` | internal |
| `src/retrieval/gate.py:17` | `from src.config import Settings` | out |
| `src/retrieval/gate.py:18` | `from src.retrieval.interfaces import Passage` | internal |
| `src/retrieval/generations.py:23` | `from src.db.rls import PUBLIC_TENANT_ID` | out |
| `src/retrieval/rerank.py:11` | `from src.config import Settings` | out |
| `src/retrieval/rerank.py:12` | `from src.retrieval.embeddings import RerankUnavailable, VoyageClient` | internal |
| `src/retrieval/rerank.py:13` | `from src.retrieval.interfaces import Passage` | internal |
| `src/retrieval/retriever.py:18` | `from src.auth.principal import Principal` | out |
| `src/retrieval/retriever.py:19` | `from src.config import Settings` | out |
| `src/retrieval/retriever.py:20` | `from src.retrieval.interfaces import Embedder, EmbedUnavailable, Passage, RetrievalResult` | internal |

No file in `src` outside `retrieval` imports `src.retrieval`. There are no relative imports and no TYPE_CHECKING blocks. `src/api/__init__.py` and `src/retrieval/__init__.py` re-export nothing. Third-party and stdlib imports of these files are not listed.

Outside `src` (not scanned, for information): `scripts/check_gate_committed.py:17`, `scripts/fit_gate.py:23-24` and several tests import `src.retrieval.*` internals or `src.api` (`tests/test_probes.py:15-16`). Scanning them would fail the rules, which is why the scope is `src` only.

### Greps used
- Over `src`, `*.py`: `\b(api|llm_gateway|retrieval|chat_pipeline)\b`
- Over `src`, `*.py`: `importlib|__import__|import_module|TYPE_CHECKING|^\s*from \.|uvicorn|src\.main|pkgutil|run_path|run_module` (only hits: `entrypoint.py:10,35,70`)
- Over `{src,scripts,migrations}/**/*.py`: `^\s*(from\s+(src\b|\.)|import\s+src\b)|^\s*(if .*TYPE_CHECKING|.*import_module|.*__import__)|["']src\.`
- Over `{api,retrieval}/*.py` in `src`: `import`
- Over the worktree, `*.{py,yml,yaml,toml,sh,ini,json,Dockerfile}`: `(from|import)\s+(src\.)?(api|llm_gateway|retrieval|chat_pipeline)\b|from src import|src\.(api|llm_gateway|retrieval|chat_pipeline)`
- Glob `src/{llm_gateway,chat_pipeline}*/**`: no files.

### Arch and ticket text
- `deep-dive/17-frontend.md:57` (17.2): "Backend borders: the api has no import check today. A pytest with the Python `ast` module (no new package) checks: nothing imports `src/api` except `main.py`; `llm_gateway` and `retrieval` import neither `chat_pipeline` nor each other's internals (only `interfaces.py` or `types.py`). ASSUMPTION for the exact list; E2-T3 adds it in job `backend-static` and fixes the list from the code."
- Ticket E2-T3:43 repeats it. Ticket E2-T3:75: "`::test_import_rules` passes on the code and `::test_bad_import_fails` fails a bad sample; job `backend-static` runs the file."
- `deep-dive/12-ai-system.md` 12.1 table: "Embed and rerank clients | ... both send through the `llm_gateway` transport".

### Style to copy: `tests/unit/test_retrieval_static.py`
- Module docstring naming the arch rule; `from __future__ import annotations`; stdlib only (`ast`, `pathlib`).
- Root from `Path(__file__).parents[2]` (= `backend/`).
- One helper `_scan(root)` that walks `sorted(root.rglob("*.py"))` and returns bad places as `file:line`.
- The test asserts on the real tree, guards against a vacuous pass (`assert reads >= 3`), then plants bad and good files in `tmp_path` and compares the exact list. No fixtures of its own, no markers.

## For the plan
- New file `tests/unit/test_import_rules.py` with `_scan(root: Path) -> list[str]` (scans `root / "src"`, returns relative `path:line`), `test_import_rules()` and `test_bad_import_fails(tmp_path)`.
- Guard against a scanner that sees nothing: in `test_import_rules`, assert that it finds target `src.api.probes.router` in `src/main.py`.
- Add the `backend-static` step and the string in `tests/ci/test_ci_workflow.py`.

### Bad samples for `test_bad_import_fails` (one per rule, planted under `tmp_path`)
| Rule | File | Text |
|---|---|---|
| R1 | `src/chat_pipeline/pipeline.py` | `from src import api` |
| R2 (chat_pipeline) | `src/llm_gateway/gateway.py` | `from typing import TYPE_CHECKING`, then `if TYPE_CHECKING:`, then `    from ..chat_pipeline import sse` |
| R2 (internals) | `src/llm_gateway/parser.py` | `from src.retrieval.gate import gate` |
| R3 (chat_pipeline) | `src/retrieval/gate.py` | `def f() -> None:`, then `    import src.chat_pipeline.pipeline` |
| R3 (internals) | `src/retrieval/rerank.py` | `from src.llm_gateway.transport import KongTransport` |

Good samples that must not be reported:
- `src/main.py`: `from src.api.probes import router`
- `src/api/chat.py`: `from . import probes`
- `src/retrieval/embeddings.py`: `from src.llm_gateway.types import GatewayRequest`
- `src/llm_gateway/types.py`: `from src.retrieval import interfaces`

### What later tickets add
| Ticket | Adds | Rule effect |
|---|---|---|
| E2-T6 (line 22) | `src/llm_gateway/{__init__,types,transport,openai_adapter,parser,gateway}.py` | R2 becomes live. Its own types (`GatewayPassage`) need nothing from retrieval. It also adds a separate `tests/test_import_boundary.py`, a different check. |
| E2-T8 (line 20) | `retrieval/embeddings.py` `EmbedClient(settings, transport, cache)` sending through `KongTransport.post_json` | See the trap below. |
| E2-T9 (lines 23-26) | `retrieval/rerank.py` `LunaRerankClient(transport, settings)`, same transport | Same trap. |
| E2-T11 (line 24) | `src/chat_pipeline/{__init__,pipeline,sse,sse_schema,turn_stream}.py`, `llm_gateway/budget.py`, `api/chat.py`; `main.py` includes the router and builds `KongTransport`, `LLMGateway`, `EmbedClient`, `LunaRerankClient` | Allowed: `main` to `api`; `api` and `chat_pipeline` to `llm_gateway` and `retrieval`. Forbidden: anything but `main`/`api` importing `src.api`; `llm_gateway` or `retrieval` importing `chat_pipeline`. |

### Trap for E2-T8 and E2-T9
A plain `from src.llm_gateway.transport import KongTransport` in `retrieval`, for a type annotation (even under TYPE_CHECKING), breaks R3. The smallest fix that keeps the arch rule: a `Protocol` for `post_json(role, body, timeout_s) -> dict` in `src/llm_gateway/types.py` (added by E2-T6 or E2-T8), which `retrieval` imports; `main.py` passes the real `KongTransport`. Put the Protocol in `types.py`, next to the role type, so the `role` parameter type matches under mypy strict.

## Decisions
- Keep the arch rule strict: no allowlist entry for `llm_gateway.transport`. Today's code passes, and the Protocol satisfies 12.1 ("send through the llm_gateway transport") at run time.
- Scope is `src` only.
- No exemption for TYPE_CHECKING or function-local imports.
- Do not check string imports (none target the four packages today).

## Unverified
- Nothing was run (no shell). "Passes today" and "runs in `backend-static` with no env" come from reading the files.
- The Protocol under mypy strict is not tried; it belongs to E2-T8.
