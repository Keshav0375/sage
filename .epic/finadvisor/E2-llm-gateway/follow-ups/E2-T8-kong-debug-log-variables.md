# Two more Kong variables can switch on the debug log, which holds the OpenAI key

- type: bug, epic: E2 for E2-T15, else E7-T8. Human only: no
- from: E2-T8/review.md N2, N3, N4; both log cases reproduced with a marker key. They need write access to kong's own env and were open before E2-T8.

1. `kong/entrypoint.sh:55` checks `KONG_LOG_LEVEL` only. `KONG_LOG_LEVEL_FILE` pointing at a file that holds `debug` passes.
2. `KONG_NGINX_PROXY_ERROR_LOG="/dev/stderr debug"` passes. Refuse `KONG_LOG_LEVEL_FILE` and any `KONG_NGINX_*ERROR_LOG`.
3. `OPENAI_UPSTREAM_URL` accepts any host, plain http too, and Kong then sends the key there. It is a test-stub setting: decide in E7-T8 to refuse it in the AWS task env.
Add a test for each in `tests/kong/test_render.py`.
