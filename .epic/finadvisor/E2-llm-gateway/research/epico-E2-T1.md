# E2 spike tickets E2-T1 and E2-T2 against origin/master
## (1) Is origin/master dbd52461f27f30e34845a77a9848889a71ddc35f?
answer: Yes. `git -C /Users/keshav/Projects/FinAdvisor rev-parse origin/master` printed `dbd52461f27f30e34845a77a9848889a71ddc35f`.
evidence: command output "dbd52461f27f30e34845a77a9848889a71ddc35f"
## (2) Files under backend/scripts/spikes, backend/tests/spikes, docs/spikes on origin/master; do any "new" files already exist?
answer: origin/master holds 8 files there. No file that either ticket marks "new" exists. The spike folder `s_k1` does not exist. The existing `backend/tests/spikes/test_spike_result_files.py` is the file E2-T1 and E2-T2 extend (a change, not new).
evidence: `git ls-tree -r --name-only origin/master backend/scripts/spikes backend/tests/spikes docs/spikes`:
  backend/scripts/spikes/s_c2_cognito.py
  backend/scripts/spikes/s_v1_voyage.py
  backend/tests/spikes/__init__.py
  backend/tests/spikes/test_s_c2_script.py
  backend/tests/spikes/test_s_v1_script.py
  backend/tests/spikes/test_spike_result_files.py
  docs/spikes/S-C2.md
  docs/spikes/S-V1.md
E2-T1 "Create" paths absent: backend/scripts/spikes/s_k1/stub_openai.py, s_k1/kong.yml, s_k1/plugins/kong/plugins/s-k1-hello/handler.lua, schema.lua, s_k1/run.sh, docs/spikes/S-K1.md.
E2-T2 "Create" paths absent: backend/scripts/spikes/s_l1.py, s_e1.py, s_l1_passages.json, s_k1/kong-live.yml, s_k1/up.sh, backend/tests/spikes/test_s_l1_script.py, test_s_e1_script.py, docs/spikes/S-L1.md, S-E1.md. E2-T2 "Change" target s_k1/stub_openai.py is also absent (it comes from E2-T1).
## (3) Test names and how test_spike_result_files.py finds the notes
answer: The file has two tests, `test_s_v1_has_numbers_and_verdict` and `test_s_c2_has_claim_names_and_verdict`. It has no test for S-K1, S-L1 or S-E1. It finds notes by a fixed folder and file name, not by search. The whole module is skipped outside a repo checkout. The file is 68 lines long.
evidence: backend/tests/spikes/test_spike_result_files.py:9 "pytestmark = pytest.mark.skipif(not IN_CHECKOUT, reason=\"needs the repo checkout\")"
evidence: backend/tests/spikes/test_spike_result_files.py:11 "SPIKES_DIR = REPO_ROOT / \"docs\" / \"spikes\""
evidence: backend/tests/spikes/test_spike_result_files.py:18 "def test_s_v1_has_numbers_and_verdict() -> None:" and :19 "text = (SPIKES_DIR / \"S-V1.md\").read_text(encoding=\"utf-8\")"
evidence: backend/tests/spikes/test_spike_result_files.py:45 "def test_s_c2_has_claim_names_and_verdict() -> None:" and :46 "text = (SPIKES_DIR / \"S-C2.md\").read_text(encoding=\"utf-8\")"
evidence: backend/tests/spikes/__init__.py:4 "REPO_ROOT = Path(__file__).resolve().parents[3]"; :5 "IN_CHECKOUT = (REPO_ROOT / \"Makefile\").is_file()"
## (4) httpx in backend/pyproject.toml; ruff and mypy settings for scripts/
answer: httpx is a runtime dependency, pinned to 0.28.1. It is in `[tool.poetry.dependencies]`, not in the dev group. Neither ruff nor mypy excludes scripts/. Ruff runs on `.` (no exclude). Mypy runs on `src/` in the finadvisor-map command, so scripts/ is outside that command, not excluded by config.
evidence: backend/pyproject.toml:25 "httpx = \"0.28.1\"" (the section starts at :7 `[tool.poetry.dependencies]`; the dev group starts at :30)
evidence: backend/ruff.toml:1-6 "line-length = 100 / target-version = \"py312\" / [lint] select = [\"E\", \"F\", \"I\", \"N\", \"UP\", \"B\", \"A\", \"SIM\"] / ignore = [\"B008\"]" (no `exclude` key; `git grep -n -E "exclude|scripts" origin/master -- backend/pyproject.toml backend/ruff.toml` returned nothing)
evidence: backend/pyproject.toml:44 "[tool.mypy]" and :46 "strict = true" (no `exclude` key in the section)
## (5) Does any workflow or test run backend/tests/spikes?
answer: No workflow, Makefile or CI script names `spikes`. Pytest uses `testpaths = ["tests"]`, so a plain `pytest` run from backend/ collects tests/spikes. The spike tests have no marker, so conftest makes them `unit`.
evidence: `git grep -n -E "spikes" origin/master -- .github Makefile backend/Makefile backend/pyproject.toml tests/ci backend/tests/conftest.py` returned no lines.
evidence: backend/pyproject.toml:66 "testpaths = [\"tests\"]"; backend/tests/conftest.py:117-118 "if item.get_closest_marker(\"integration\") is None: item.add_marker(pytest.mark.unit)"
## (6) Local and remote branches matching spike/E2-*, feat/E2-*, chore/E2-*
answer: There are no `spike/E2-*` branches. Six local branches match `chore/E2-*` or `feat/E2-*`. No remote-tracking ref matches E2-*. The names do not match the current E2-T1 title ("Spike S-K1: Kong 3.9.5 model egress without a licence") or the E2-T2 title ("Spikes S-L1 and S-E1: answer, embed and rerank through Kong"). They read as older ticket names, not as the current ticket set. Not judged further.
evidence: `git branch -a --list 'spike/E2-*' 'feat/E2-*' 'chore/E2-*'` output (last commit date from `git log -1 --format=%ci`):
  chore/E2-T1-spike-x-rl-key-keying-and-valkey-keys 2026-11-22 03:37:03 -0500
  chore/E2-T10-spike-cloud-armor-cost-from-the-billing 2026-11-23 00:35:15 -0500
  chore/E2-T2-spike-ai-proxy-preserve-egress-to-api 2026-11-23 00:44:19 -0500
  feat/E2-T3-stub-chat-api-service-for-gateway-tests 2026-11-21 19:47:52 -0500
  feat/E2-T4-terraform-gateway-network-pga-run-app 2026-11-22 03:12:29 -0500
  feat/E2-T5-fa-gateway-cloud-run-service-with-kong 2026-12-20 19:29:21 -0500
evidence: `git for-each-ref --format='%(refname)' refs/remotes | grep E2-` returned nothing (7 remote refs in total, none E2-*).
## (7) Existing kong text or folder on origin/master?
answer: Two files hold Kong text, and no Kong folder exists. CLAUDE.md says the gateway is "None (Anthropic direct); Kong returns in E2". The compose check fails if a kong image is present.
evidence: `git grep -il kong origin/master` lists `origin/master:CLAUDE.md` and `origin/master:tests/compose/check_compose.sh`.
evidence: CLAUDE.md:28 "| LLM Gateway | None (Anthropic direct); Kong returns in E2 | n/a |"
evidence: tests/compose/check_compose.sh:58 "if echo \"$images\" | grep -Eqi 'redis|langfuse|litellm|kong'; then fail \"removed image present: $images\"; fi"
evidence: `git ls-tree -d --name-only origin/master | grep -i kong` returned nothing.
## (8) Can the tools be used here: docker server line, kong image
answer: Docker works: the server is Docker Engine 29.4.0. A local image `kong:3.9.4` exists. The ticket needs `kong:3.9.5`, which is not local. It was not pulled.
evidence: `docker version` output: "Server: Docker Engine - Community" and " Engine:" with "Version: 29.4.0"
evidence: `docker image ls kong` output: "kong:3.9.4   0bf9f0968cbe   552MB   124MB   U"
## Files changed per ticket
E2-T1 (spike S-K1):
- backend/scripts/spikes/s_k1/stub_openai.py: new, does NOT exist on origin/master
- backend/scripts/spikes/s_k1/kong.yml: new, does NOT exist
- backend/scripts/spikes/s_k1/plugins/kong/plugins/s-k1-hello/handler.lua: new, does NOT exist
- backend/scripts/spikes/s_k1/plugins/kong/plugins/s-k1-hello/schema.lua: new, does NOT exist
- backend/scripts/spikes/s_k1/run.sh: new, does NOT exist
- docs/spikes/S-K1.md: new, does NOT exist
- backend/tests/spikes/test_spike_result_files.py: existing, EXISTS on origin/master; ticket adds test_s_k1_has_every_row
E2-T2 (spikes S-L1 and S-E1):
- backend/scripts/spikes/s_l1.py: new, does NOT exist
- backend/scripts/spikes/s_e1.py: new, does NOT exist
- backend/scripts/spikes/s_l1_passages.json: new, does NOT exist
- backend/scripts/spikes/s_k1/kong-live.yml: new, does NOT exist
- backend/scripts/spikes/s_k1/up.sh: new, does NOT exist
- backend/tests/spikes/test_s_l1_script.py: new, does NOT exist
- backend/tests/spikes/test_s_e1_script.py: new, does NOT exist
- docs/spikes/S-L1.md: new, does NOT exist
- docs/spikes/S-E1.md: new, does NOT exist
- backend/scripts/spikes/s_k1/stub_openai.py: change, does NOT exist (created by E2-T1)
- backend/tests/spikes/test_spike_result_files.py: change (ticket adds test_s_l1_s_e1_notes), EXISTS on origin/master
## Not found
- Any `spike/E2-*` branch: none in `git branch -a` or `git for-each-ref refs/remotes`.
- Any workflow or Makefile reference to tests/spikes or spikes: searched .github, Makefile, backend/Makefile, backend/pyproject.toml, tests/ci, backend/tests/conftest.py.
- Any `exclude` key for scripts/ in ruff or mypy config: searched backend/ruff.toml and backend/pyproject.toml.
- A kong:3.9.5 image locally: not present (only kong:3.9.4). Not pulled.
- Any Kong folder (kong/) on origin/master: none.
