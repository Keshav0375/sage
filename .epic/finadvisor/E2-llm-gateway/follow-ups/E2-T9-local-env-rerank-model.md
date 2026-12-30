# E2-T9: update your local .env

Since E2-T9, boot fails unless `RERANK_MODEL` equals `AUX_MODEL`. A `.env` copied from the old
`.env.example` has `RERANK_MODEL=rerank-3-lite` and `RERANK_TIMEOUT_MS=700`.

Owner step: set `RERANK_MODEL=gpt-6-luna` and `RERANK_TIMEOUT_MS=1500` (or delete both lines), and
delete `VOYAGE_API_KEY` and `VOYAGE_BASE_URL`, which nothing reads now.
