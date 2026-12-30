PASS
verdict: PASS
sha: 6ec3af414df7c32c040329527408c15b525f5c08

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | .github/workflows/ci-backend.yml:167-175 | The CI `valkey` service runs on server defaults, not the compose command (no 128mb, not volatile-lru, default persistence). A service block takes no command, and the ticket asks only for image and health check. | A behaviour that depends on eviction or memory limit would not show in CI. No current test depends on it. | None for this ticket. |
| note | backend/tests/docker/check_image.sh (pytest step) | Red on base 122d042 and on 6ec3af4 with the same 41 names (follow-up confirmed). | The script stops there, so its later checks, including the edited line 139 (0006), are not reached. CI does not run it. | Existing follow-up E2-T10-check-image-red-on-master.md. |

## Checked and fine

- Compose check, full run through `worktree.py run E2-T10 --slot compose -- env COMPOSE_FILE=docker-compose.yml tests/compose/check_compose.sh`: exit 0. Lines:
  - `ok: missing DB_PASSWORD fails with a message`
  - `ok: images pinned, no redis/langfuse/litellm/kong`
  - `ok: host ports bound to 127.0.0.1`
  - `ok: stray listeners on 5432, 6379, 8000, 9092`
  - `ok: postgres, kafka, valkey, api healthy; migrate exited 0 (stack up beside stray listeners)`
  - `ok: stray listeners untouched`
  - `ok: alembic 0006, /healthz and /readyz 200`
  - `ok: second project ran side by side`
  - `ok: down -v left no containers or volumes`
- Port check attacked on a scratch copy (`RUNTIME=0`):
  - unchanged file: exit 0
  - port without host IP: exit 1, `valkey:36379 has no 127.0.0.1 host IP`
  - `0.0.0.0`: exit 1, same message
  - no valkey `ports`: exit 1, `valkey publishes no port`
- Running container `sde-e2-t10-valkey-1`, against arch 04 4.13:
  - `maxmemory 134217728` (128mb), `maxmemory-policy volatile-lru`, `save ""`, `appendonly no`
  - `Mounts=[]`, image `Config.Volumes=null`, so no anonymous volume; `/data` empty
  - `PortBindings` HostIp `127.0.0.1`
- Image pin: `docker buildx imagetools inspect` shows an OCI image index with linux/amd64, linux/arm64, arm/v7 and ppc64le. The tag `8.1.13-alpine` resolves to the same digest `sha256:082126f4...d6b1`. The same string is in docker-compose.yml, ci-backend.yml and check_compose.sh (3 hits). E7-T11 can reuse it.
- `tests/ci`: 67 tests OK. `actionlint .github/workflows/*.yml`: exit 0. `docker compose --env-file .env.integration -f docker-compose.yml config -q`: exit 0.
- backend-integration cannot pass with the cache tests skipped. `test_answer_cache.py` run locally with `REQUIRE_SERVICES=1` against a real Postgres:
  - `VALKEY_URL` unset: 6 failed, 7 passed, pytest exit 1, `Valkey not reachable: VALKEY_URL is not set`
  - dead port 1: 6 failed, 7 passed, pytest exit 1, `Valkey not reachable: ConnectionError`
  - `scripts/check_no_skips.sh` on both logs: exit 1
  - the 7 that pass are database-only tests
- Gate: `backend-integration` is in `backend-gate.needs`; no job renamed (only a step name); no `continue-on-error` or `|| true` added. `test_service_gate.py` pins 13 tests in the file.
- check_image follow-up, run here on `git archive` exports, dev image, `pytest tests/`:
  - 122d042: 10 failed, 543 passed, 103 skipped, 31 errors
  - 6ec3af4: 10 failed, 548 passed, 102 skipped, 31 errors
  - FAILED/ERROR names: diff empty
  - 9 `test_service_gate.py` failures come from the missing `make` or `/.env.integration`; the other 32 (31 errors, 1 failure) are `assert ... None` with no database configured
  - the branch changes only the revision number in the script, after the pytest step
- Makefile: `DEPS_UP` starts `valkey`, and `test-integration` exports `VALKEY_URL` from `VALKEY_HOST_PORT`. compose: `x-backend-env` has `VALKEY_URL`, `api` depends on `valkey` with `service_started`. `.env.example` has both keys. README and docs match.

## Not checked

- The CI job on GitHub: not run, nothing pushed. Criterion 7 "the job passes" is UNVERIFIED until the PR runs.
- `make test-integration` and the whole integration suite: not run here, only `test_answer_cache.py`.
- The other checks of check_image.sh (after the pytest step): not re-run. The builder's attempt-2 record says they pass on a copy without that step.
- Leftovers: my `e2t10-review-pg` container and the two `fa-review-*` images are removed, and the compose check removed its containers and volumes; images it built and build cache remain. Containers `sde-e2-t10-it-*`, `e2t10-dbrev-pg`, `e2t10-secprobe` and their volumes appeared during this review from other runs; I did not start or touch them.
- No terraform apply, no AWS write.
