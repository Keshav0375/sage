---
name: test-integration
description: How to write and run FinAdvisor integration tests against real Postgres, Kafka and compose services.
---

# Integration tests

## Run

The stack is shared through the factory slot (at most 2 tickets at once):

```
python3 -I factory/sde/scripts/worktree.py run <KEY> --slot integration -- make test-integration
```

Give every test and ship call `timeout: 600000` on the Bash tool. `worktree.py run` and `ship.py` return
within 9 minutes: exit 3 with `PENDING: run the same command again` means not finished, so call the
same command again, as often as needed. Never end your turn to wait; never run them in the background.

`make test-integration` starts postgres, kafka and the migrate job, runs `pytest -m integration`
with `REQUIRE_SERVICES=1`, and tears the stack down (source: `Makefile`). It names its own
compose project (`INTEGRATION_PROJECT`, default `fa-integration`) and takes ports from
`ENV_FILE` (default `.env.integration`). If another stack holds them, pass
`INTEGRATION_PROJECT=<name> ENV_FILE=<copy with other ports>` to make; never commit the copy.

| Also | When |
|---|---|
| `bash tests/compose/check_compose.sh` | compose, image, env or probe change |
| `bash backend/tests/docker/check_image.sh` | `backend/Dockerfile` or entrypoint change |
| `bash tests/kong/check_kong.sh` (built by E2-T5) | Kong image or config change |

Run the `check_*.sh` files through the same wrapper with `--slot compose` (fixed ports, one at a
time). Docker not running is a FAIL (slug `env-docker`), not a skip.

## Write (source: `docs/testing.md`, `backend/tests/integration/conftest.py`)

- Folder `backend/tests/integration/`; mark with
  `pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`.
- The schema comes from the real migrate job (`integration_schema` fixture), not from hand DDL.
- RLS behaviour: log in as the real role with `tests/integration/rls_support.py` (`login`,
  `principal`) and the `world` fixture of `tests/integration/conftest.py`; never `SET ROLE`, never test as superuser and call it isolation.
- Changing the number of integration tests: update the counts in
  `backend/tests/test_service_gate.py` in the same commit.
- Races (publish, erase, budget): `run_interleavings` from `tests.helpers.race_harness`, one
  transaction per step; report the failing seed.
- Kafka off: the `kafka_stopped` fixture, mark `compose_only` (deselected in CI, not skipped).
- Valkey and Kong tests use real containers with a stub OpenAI, built by E2-T10 and E2-T5
  (`context/finadvisor/epic/plan.md`, section 1).
- A skip fails CI (`scripts/check_no_skips.sh`): a missing service must fail.
- No AWS: S3 is moto, Athena a stubbed client. No paid provider call.

## Minimum cases by change

| Change | Prove |
|---|---|
| table, policy, grant | the role reads and writes only what `sde:code-database` allows |
| publish or ingest | a second identical run writes nothing |
| budget or idempotency | parallel calls never pass the limit; a repeat is harmless |
| new dependency on a service | the behaviour with that service down, as the arch states it |

## Report

Exit code, the pytest summary line, failed test ids with the last lines of each, and any leftover
container (`docker compose ls`). The CI job uses service containers, not compose: a test that
passes only with compose needs the `compose_only` mark and a reason.
