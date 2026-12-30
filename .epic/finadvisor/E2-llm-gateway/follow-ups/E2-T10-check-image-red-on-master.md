# check_image.sh is red on master (its dev-image pytest step)

- Type: bug. Epic: E2 (test tooling). Human only: no.
- Why: `backend/tests/docker/check_image.sh` exits 1 on base 122d042, before E2-T10: 10 failed, 31 errors. E2-T10 gives the same failure names. CI does not run the script, so nothing reports it.
- Causes: the dev image has no `make`, Makefile or `.env.integration` (9 tests of `test_service_gate.py`); the `new_database` fixture in `backend/tests/test_migrations.py` asserts a database instead of calling `require_service`.
- What to do: use `require_service` in `new_database`, and either leave the make tests out of the in-image run or run them only where `make` exists. Then decide if CI runs the script.
- Evidence: `E2-T10/history/attempt-2/execution.md`.
