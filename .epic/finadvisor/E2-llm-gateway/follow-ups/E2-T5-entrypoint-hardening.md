# Close two ways a wrong Kong env value can expose the OpenAI key

- type: bug, epic: E2, for E2-T15; do it before E2-T8 makes `EMBED_MODEL` a shared variable. Human only: no
- from: E2-T5/review.md, both reproduced with marker keys. They need write access to kong's own env.

1. `kong/entrypoint.sh:53` refuses exactly `debug`; `KONG_LOG_LEVEL="debug "` passes and logs the key. Accept only
   `info`, `notice`, `warn`, `error`, `crit`, `alert`, `emerg`.
2. `EMBED_MODEL` and `OPENAI_UPSTREAM_URL` may hold `__OPENAI_API_KEY__`, which is then expanded into the config and
   shows in error bodies. Refuse `__` in both.
Add a test for each in `tests/kong/test_render.py`. In the same ticket anchor the command checks in
`tests/ci/test_ci_workflow.py:227-229`: today a commented-out kong command stays green.
