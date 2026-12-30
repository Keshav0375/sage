# E2-T10 What exists and what must change so valkey runs in compose, make test-integration and CI backend-integration

Tree: `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T10` (all paths below are relative to it unless absolute). `<IMG>` = `valkey/valkey:<tag>@sha256:<digest>` (tag and digest come from the image part; write the same string everywhere).

## Answer
- No valkey/redis service, env key or port exists. The only hit is the negative check `tests/compose/check_compose.sh:58`.
- Files to change: `docker-compose.yml`, `tests/compose/check_compose.sh`, `.github/workflows/ci-backend.yml`, `Makefile`, `.env.example`, `.env.integration`, `backend/tests/test_settings.py` (port set), `backend/tests/conftest.py` (service gate), README and 2 docs.
- No change: `ci-compose.yml`, `ci-security.yml`, override compose file, `check_no_skips.sh`, `check_pg_major.sh`, `.trivyignore`.
- Three traps: (1) `test_settings.py:310` has a fixed host-port set, so `VALKEY_HOST_PORT` turns it red; (2) `.env.integration` is not in the ticket but needs its own port; (3) the integration suite must gate on Valkey, or "miss" tests pass with Valkey down.
- No scan looks at the new image.

## Evidence and exact changes

### docker-compose.yml
Comparable service today:
```
71    image: pgvector/pgvector:0.8.5-pg17          (kafka, 91: image: apache/kafka:4.4.0)
77      - "127.0.0.1:${POSTGRES_HOST_PORT:-5432}:5432"
80    healthcheck:
81      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
82      interval: 5s
83      timeout: 5s
84      retries: 10
147    depends_on:                                  (api)
148      migrate:
149        condition: service_completed_successfully
123    command: ["jobs", "migrate"]                 (list-form command, house style)
```
No compose image is digest-pinned today. The digest style in the repo is `backend/Dockerfile:10` `FROM python:3.12-slim@sha256:d348...c14`.

Changes:
1. New service after `kafka` (before `migrate`, line 120):
```yaml
  valkey:
    image: <IMG>
    command: ["valkey-server", "--maxmemory", "128mb", "--maxmemory-policy", "volatile-lru", "--save", "", "--appendonly", "no"]
    ports:
      - "127.0.0.1:${VALKEY_HOST_PORT:-6379}:6379"
    healthcheck:
      test: ["CMD", "valkey-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 10
```
No volume, and no new entry under `volumes:` (161-163).
2. `x-backend-env`, in the "Fixed inside the compose network." block (6-9, `DB_HOST: postgres` / `DB_PORT: "5432"` / `PORT: "8000"`): add `VALKEY_URL: redis://valkey:6379/0`. Use a literal. Do not put it in the pass-through list (16-67), or the `localhost` URL that Make exports would reach the containers.
3. `api.depends_on` (147-149): add `valkey:` / `condition: service_started`. `migrate` gets no dependency.
4. Header line 1 `# Local stack: postgres, kafka, migrate (one-shot), api.` add valkey.
- Do not copy `--bind 127.0.0.1` from E7-T11 (line 36, ECS shared localhost): in compose `api` connects over the network.
- Image facts, read from https://raw.githubusercontent.com/valkey-io/valkey-container/mainline/8.1/alpine/Dockerfile (VALKEY_VERSION 8.1.13 there): protected mode is disabled ("disable Valkey protected mode [1] as it is unnecessary in context of Docker"), `ENTRYPOINT ["tini", "--", "docker-entrypoint.sh"]`, `CMD ["valkey-server"]`, `valkey-cli` is in the image, no `VOLUME`.

`docker-compose.override.yml`: no change, it only overrides `api` (lines 3-13).

Who gets VALKEY_URL: the anchor is used only by `migrate` (125-126 `<<: *backend-env`) and `api` (142-143). No `worker` service exists yet; a later one that merges the anchor inherits it. Arch allows this:
- `deep-dive/08-security-and-privacy.md:42` "ingress from the api, worker and job SGs only" (migrate is a job).
- `deep-dive/04-components-and-responsibilities.md:96` "only the api, worker and job security groups"; line 90 "Kong does not use it." So E2-T5's `kong` service must not get it.
- `08:197` `VALKEY_URL` is one secret with user and password, `redis://localhost` in demo. The compose URL has no password, so it is not a secret here.

### tests/compose/check_compose.sh
```
41      -e 's/^POSTGRES_HOST_PORT=.*/POSTGRES_HOST_PORT=35432/' \
42      -e 's/^KAFKA_HOST_PORT=.*/KAFKA_HOST_PORT=39092/' \
43      -e 's/^API_HOST_PORT=.*/API_HOST_PORT=38000/' \
55  images="$(compose config | grep -E 'image:')"
57  echo "$images" | grep -q 'apache/kafka:4.4.0' || fail "kafka pin missing"
58  if echo "$images" | grep -Eqi 'redis|langfuse|litellm|kong'; then fail "removed image present: $images"; fi
62  if compose config | grep -E 'host_ip:' | grep -v '127.0.0.1'; then
78  for svc in ("postgres", "kafka", "api"):
92  for port in 5432 8000 9092; do
102 echo "ok: stray listeners on 5432, 8000, 9092"
108 echo "ok: postgres, kafka, api healthy; migrate exited 0 (stack up beside stray listeners)"
114 [ "$version" = "0005" ] || fail "alembic_version is '$version'"
117 echo "ok: alembic 0005, /healthz and /readyz 200"
121     -e 's/^KAFKA_HOST_PORT=.*/KAFKA_HOST_PORT=49092/' \
```
Changes:
- After 43: `-e 's/^VALKEY_HOST_PORT=.*/VALKEY_HOST_PORT=36379/' \`. In the second project (120-122): `VALKEY_HOST_PORT=46379`. Without both, the two projects both publish 6379.
- After 57: `echo "$images" | grep -qF '<IMG>' || fail "valkey pin missing"`.
- Line 58: no change, because `valkey/valkey` does not match `redis`.
- Line 62: no change, it covers the new port.
- Line 78: add `"valkey"`. Lines 92/102: add 6379. Line 108 message: add valkey.
- Lines 114/117 (and the head number): set to the new alembic head (migration part).

### .github/workflows/ci-backend.yml, job backend-integration (123-233)
```
131      postgres:
132        image: pgvector/pgvector:0.8.5-pg17
137        ports:
138          - 5432:5432
139        options: >-
140          --health-cmd "pg_isready -U ci_test -d finadvisor_test"
141          --health-interval 10s
142          --health-timeout 5s
143          --health-retries 5
181      KAFKA_BOOTSTRAP: localhost:9092
183      REQUIRE_SERVICES: "1"
225      - name: Integration tests (Postgres, Kafka)
```
Service blocks have no `depends_on`; the job waits for health checks (`docs/ci.md:20`).
Changes:
- Add under `services:` (after kafka, line 166):
```yaml
      valkey:
        image: <IMG>
        ports:
          - 6379:6379
        options: >-
          --health-cmd "valkey-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
```
- Job `env` next to line 181: `VALKEY_URL: redis://localhost:6379/0`.
- Text only: comment 126-129, step name 225.
- The ticket asks for no server flags in CI.
- `backend-static` (29-38) and `backend-unit` (95-97): no change, the Settings default boots and nothing connects.

`ci-compose.yml`: no change. Line 33 runs `check_compose.sh`; teardown 38-49 uses `.env.example`, and the plan adds no required `${VAR:?}`. `ci-security.yml`: no change. `pr-ticket.yml`/`epic-flow.yml` start no services.

Arch: `deep-dive/14-delivery-workflows.md:33` `backend-integration` (PG17 with pgvector 0.8.1, **Valkey**, stub Kong; ...). Line 55: "Required checks: `ticket-title` and the gates only". No new job, so no branch-rule change.

### tests/ci/*
- `test_ci_workflow.py`: no edit needed to stay green. `test_every_job_is_present` (76-79) checks job names; 88-92 pins only `uses:`; 154-166 matches `POSTGRES_PASSWORD`/`DB_PASSWORD`/`DB_USER`; 129-144 needles include `"apache/kafka:4.4.0"`, `"--health-cmd"`.
- Image comparison across files exists only for pgvector: `test_ci_workflow.py:146-149` (`self.assertEqual(set(re.findall(pattern, ALL)), set(re.findall(pattern, compose)))`, `pattern = r"pgvector/pgvector:[A-Za-z0-9._-]+"`) and `scripts/check_pg_major.sh:33-47`. Nothing compares Valkey, so drift would be silent. Add one test (runs in `backend-static`):
```python
    def test_valkey_image_is_digest_pinned_and_matches_compose(self) -> None:
        pattern = r"image: (valkey/valkey:[\w.-]+@sha256:[0-9a-f]{64})"
        compose = re.findall(pattern, (ROOT / "docker-compose.yml").read_text())
        self.assertEqual(len(compose), 1)
        self.assertEqual(re.findall(pattern, job_block("backend-integration")), compose)
```
- `test_workflow_rules.py`, `test_branch_rules.py`: no change, they check gates, triggers, timeouts, SHA pins, job names; a service adds none of these.
- `test_check_pg_major.py`, `test_check_no_skips.py`, `test_epic_flow.py`: no change, they test their own scripts.

### Makefile
```
26  DEPS_UP = $(COMPOSE) up -d --wait --wait-timeout $(COMPOSE_WAIT_TIMEOUT_S) postgres kafka migrate
57  test-integration: export KAFKA_BOOTSTRAP = localhost:$(or $(call dotenv,KAFKA_HOST_PORT),9092)
61  	$(DEPS_UP) && (cd backend && REQUIRE_SERVICES=1 $(PYTEST) -m integration -q)
```
Changes:
- Line 26: append `valkey` **after** `migrate`. `backend/tests/test_service_gate.py:324` and `:345` assert the substring `... postgres kafka migrate`; inserting valkey in the middle turns them red. Tighten line 324 to `postgres kafka migrate valkey` so a later removal is caught.
- After 57: `test-integration: export VALKEY_URL = redis://localhost:$(or $(call dotenv,VALKEY_HOST_PORT),6379)/0`
- Comments: line 1 (`starts postgres, kafka and the migrate job`), line 13 (`Host ports (POSTGRES_HOST_PORT, KAFKA_HOST_PORT, DB_PORT)`).

### .env.example
```
40  # Docker Compose host ports, bound to 127.0.0.1. ...
43  POSTGRES_HOST_PORT=5432
44  KAFKA_HOST_PORT=9092
45  API_HOST_PORT=8000
127 # Tests only ... With REQUIRE_SERVICES=1 an unreachable Postgres or
129 # Kafka fails the tests; unset, they skip and name the missing service.
```
Changes:
- After 45: `VALKEY_HOST_PORT=6379`.
- New block: comment + `VALKEY_URL=redis://localhost:6379/0` (comment: keep the port equal to `VALKEY_HOST_PORT`).
- Lines 127-129: add Valkey.
Guards in `backend/tests/test_settings.py`:
- 252-259 and 305-311: every key must be a Settings `validation_alias` or a host port. So `VALKEY_URL` needs the config.py field in the same commit.
- **310** `ports = {"POSTGRES_HOST_PORT", "KAFKA_HOST_PORT", "API_HOST_PORT"}`: add `"VALKEY_HOST_PORT"`. (Line 259 accepts any `_HOST_PORT` suffix; line 310 does not.)
- 314-316 boot Settings with every example value, so the URL must pass the new validator.
- Do not add `VALKEY_URL` to `SECRET_KEYS` (line 25): line 75 would then require a placeholder value in `.env.example`.

### .env.integration
```
5   # Host ports differ from the dev defaults so a running dev stack does not collide; DB_PORT must
25  POSTGRES_HOST_PORT=15432
26  KAFKA_HOST_PORT=29092
27  API_HOST_PORT=18000
```
Change: add `VALKEY_HOST_PORT=16379` after 27. No `VALKEY_URL`, Make derives it. `test_service_gate.py:395-407` still passes (no `sk-`/`pa-`/`replace_me`).

### backend/tests/docker/check_image.sh
```
115 PG_IMAGE="${PG_IMAGE:-pgvector/pgvector:0.8.5-pg17}"
139 [ "$version" = "0005" ] || fail "alembic_version is '$version', expected 0005"
140 echo "ok: jobs migrate exits 0 on an empty database, twice, at revision 0005"
```
Valkey: no change, because it uses no compose file, `jobs migrate` (126-134) connects only to Postgres, and the URL has a default. Lines 139-140 change for the new head (migration part). Line 39-40 runs `pytest tests/` in the image with no services, so any test that needs a live Valkey must be behind the gate below (it then skips).

### Service gate (how a missing service is noticed)
- `backend/tests/conftest.py:47` `REQUIRE_SERVICES = os.environ.get("REQUIRE_SERVICES", "") == "1"`; `80-87` `require_service(name, reachable, detail)` fails when set, else skips.
- Postgres: `153-157` fixture `postgres_available`. Kafka: `50` `KAFKA_BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "")`, used in `integration/test_kafka_reachable.py:43-45`.
- CI sets `REQUIRE_SERVICES: "1"` (ci-backend.yml:183) then `scripts/check_no_skips.sh` (fails on skipped/failed/error). Make sets it at line 61. Script: no change.

**Valkey must join the gate.** Two reasons:
1. `conftest.py:165-168` deletes every Settings alias from the environment in each test. Once `VALKEY_URL` is a setting, a test sees the default `localhost:6379`, not the Make value (16379 or the ticket's port). Capture it at import like line 50: `VALKEY_URL = os.environ.get("VALKEY_URL", "")`.
2. The cache swallows client errors by design, so with Valkey down `get` returns None and the tenant-miss and not-cached tests would pass for the wrong reason.

So: a `valkey_available` fixture (ping `VALKEY_URL`, then `require_service("Valkey", ...)`), added to `integration/test_answer_cache.py:27` `pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`. Test counts in `test_service_gate.py` belong to the migration part.

### Scans on the new image: none
- No `.github/dependabot.yml` (`.github/` holds only 3 scripts and 5 workflows). Grep `dependabot|renovate|hadolint|actionlint|checkov|kics|docker scout|cosign|sbom` over the tree: one hit, `docs/ci.md:32` ("Out of scope here: ... SBOM").
- Trivy: `ci-security.yml:103` `trivy fs --scanners vuln,misconfig ... .` and `:108` image scan of `finadvisor-api:scan` only. Trivy misconfiguration does not support Compose files (https://github.com/aquasecurity/trivy/blob/main/docs/guide/coverage/iac/docker.md, table "Compose | -"). The new Python `valkey` library in `poetry.lock` is covered by trivy fs and pip-audit.
- `actionlint` arrives with `ci-infra.yml` (arch 14 line 36, E7).
- Arch pins: digest rules cover `fa-api`/`fa-kong` (`deep-dive/15:12-13`). The Valkey digest rule comes from the ticket; E7-T11 line 36 reuses "the image digest of the compose service". `16-everything-as-code.md:25` lists compose + Makefile under CI `compose`, owner E2-T10.

### Port collisions on 6379
- CI: each job has its own runner; the Ubuntu 24.04 runner image lists no Redis/Valkey (https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2404-Readme.md). No collision.
- `make test-integration`: 16379 from `.env.integration`, so a dev stack on 6379 does not collide.
- Factory worktrees: `/Users/keshav/Projects/sage/factory/sde/scripts/worktree.py:69-85` picks up any `*_HOST_PORT` and gives each ticket its own. For E2-T10: API 22100, KAFKA 22101, POSTGRES 22102, VALKEY 22103. Nothing to change in the factory.
- Compose check: 36379/46379 are unused by the other ports. With 6379 in the stray list, a local Redis/Valkey or dev stack on 6379 makes the check fail ("stray listener ... died"), as 5432 does today.
- Grep for `6379|redis:|valkey` in compose/env/Makefile files of Sentinel and Sentinel-deployment: no hit.

### Docs
| File:line | Today | Change |
|---|---|---|
| `README.md:14` | `docker compose up -d --wait     postgres (...), kafka, migrate (one-shot), api` | add valkey |
| `README.md:23` | `\| Events \| Kafka (compose service, used by later epics) \|` | add `\| Cache \| Valkey 8 \|` row |
| `README.md:34` | `# postgres, kafka, migrate, api` | add valkey |
| `README.md:40-41` | host port names and "(defaults 5432, 9092, 8000...)" | add `VALKEY_HOST_PORT`, 6379 |
| `README.md:86` | `# starts postgres, kafka, migrate; always tears down` | add valkey |
| `docs/ci.md:20` | "service containers `pgvector/...` and `apache/kafka:4.4.0`" | add the valkey image |
| `docs/repo-layout.md:19` | "Local stack: postgres, kafka, migrate, api." | add valkey |

`docs/testing.md`: no change required (no service list). There are no runbooks in `docs/`. Cosmetic: `backend/pyproject.toml:69` marker text "(Postgres, Kafka)", `CLAUDE.md` service lists.

## Commands for criteria 6 and 7 (from /Users/keshav/Projects/sage)
Criterion 6 (Docker daemon, network, python3, curl; compose slot):
```
python3 -I factory/sde/scripts/worktree.py run E2-T10 --slot compose -- env COMPOSE_FILE=docker-compose.yml tests/compose/check_compose.sh
```
Free ports needed: 5432, 6379, 8000, 9092, 35432, 36379, 38000, 39092, 45432, 46379, 48000, 49092. `COMPOSE_FILE` matches CI (no dev override). `RUNTIME=0` runs only the static pin and 127.0.0.1 checks.

Criterion 7 (Docker, integration slot, ports 22100-22103, PG17 `psql`/`pg_dump` on the host):
```
python3 -I factory/sde/scripts/worktree.py run E2-T10 --slot integration -- bash -c 'set -o pipefail; make test-integration | tee /tmp/e2t10-int.log && bash scripts/check_no_skips.sh /tmp/e2t10-int.log'
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- python3 -m unittest discover -s tests/ci -p 'test_*.py'
```
(Put the log in the session scratchpad.) The CI half ("job passes with the valkey service") is proven only by the PR run.

## For the plan
- Order inside one commit: config.py field, `.env.example`, `test_settings.py:310` together.
- Same `<IMG>` in 3 places: compose, ci-backend.yml, check_compose.sh. E7-T11 reuses it.
- E2-T5 edits `check_compose.sh`, compose and `test_settings.py` port sets later (execution.md: never together with T10).
- The worktree has E2-T3 PR 1 only (`test_move_has_no_path_skip`, test_ci_workflow.py:204). A later `changes` job does not touch the service block.

## Decisions
- `valkey` goes last in `DEPS_UP` (no edit needed to the existing asserts).
- `.env.integration` gets `VALKEY_HOST_PORT=16379` (ticket silent; follows the file's header rule).
- Compose check ports 36379/46379, and 6379 joins the stray listeners (keeps line 90's rule "default host ports"; ticket silent).
- Literal pin grep in check_compose.sh (same as the two existing pins), plus one drift test in tests/ci.
- Valkey joins the REQUIRE_SERVICES gate.

## Unverified
- Nothing was run (no shell in this part): no test, compose or CI result here.
- Image facts come from the `mainline/8.1/alpine` Dockerfile, not from the digest that will be chosen; a Debian variant was not read.
- Whether something on this Mac holds 6379 now: `lsof -nP -iTCP:6379 -sTCP:LISTEN`.
- A `tag@sha256` reference in a GitHub service `image:` was not looked up; the PR run proves it.
