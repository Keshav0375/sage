# E2-T5 notes for later tickets

- type: story, epic: E2, human only: no (the live run needs a real OpenAI key). From E2-T5/review.md and research.md.

- E2-T6: a 413 can arrive before the body is sent; httpx was not tested for that (E2-T8 too). Update the gateway and SDK
  rows of the repo's `CLAUDE.md`, which still says Kong returns in E2.
- E2-T8: changing the compose `EMBED_MODEL` line also changes `tests/kong/test_render.py::test_compose_model_env`.
- E4-T2: the 1 MB cap fits a 64 x 512-token English batch (182,078 bytes measured); "under 32 bytes per token" is an
  ASSUMPTION until the chunker exists.
- E7-T8: refuse `KONG_NGINX_*`, `KONG_ADMIN_*` and `OPENAI_UPSTREAM_URL` in the task env (load test excepted); the image
  does not start with a read-only root unless `KONG_PREFIX` is writable; scan the arm64 image (CI scans amd64 only).
- E9: real OpenAI through Kong is UNVERIFIED (certificate chain, gzip, SSE, auth). Change the three 600 defaults in the
  same PR as the S-L1 value.
- `kong/Dockerfile`: drop the `login`/`passwd` upgrade when a rebuilt 3.9.5 base has the fix (CVE-2026-150246).
- `tests/compose/check_compose.sh:30-31` runs `down -v` on a caller's project name with no guard; copy the one in
  `tests/kong/check_kong.sh:95-96`.
