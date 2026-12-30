# Harden the langfuse-tracer tests

- type: story, epic: E8 (next edit of the plugin, E8-T5). Human only: no
- from: E2-T15/review.md M1 to M5 and the two reviews in history/. None is a defect that a call can show today.

- `handler.lua:87`: leave out a negative or fractional token count.
- `check_langfuse_tracer.sh`: add a case whose `usage` is split over two chunks; print the Kong log when a case fails in CI.
- Add a test that the prices in `kong.yml.tmpl` equal `backend/src/llm_gateway/prices.py`.
- `transport.py:63`: send no tenant hash for an empty `tenant_id`.
- No committed test runs the rerank client through real Kong, times a stream after its first chunk, or covers the `queue_full` line.
