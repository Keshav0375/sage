# E2-T8 notes for later tickets

- type: story, epic: E2, human only: no, except the two owner items at the end. Evidence: E2-T8/review.md, E2-T8/research-check.md.

- E2-T9: delete `voyage_post` with rerank. If E2-T9 slips, first add the one test in `E2-T8/research/review-code.md`: the Bearer header, `DecodingError`, and class name only in the error text have no test now.
- E2-T11: keep the retrieval transaction short and end it before the model stream (a query waited 1.7 s behind a waiting owner step). Refuse lone surrogates in the question. Log the cause of `EmbedUnavailable` (401, 400 and an outage look the same today).
- E2-T11, E2-T16: keep the 16 KB question cap. The OR-word search fails with `stack depth limit exceeded` from about 14,600 words.
- E2-T13: a query embedding that is cancelled at 350 ms leaves no ledger row but may be billed.
- Next edit of `config.py`: allow only 1024 for `EMBED_DIM`; the column is `halfvec(1024)`. Next edit of `tests/ci`: `if: false` under a kong command stays green.
- E4: before ingest writes chunks, compare `EMBED_MODEL` with the model of the generation it writes to; the guard covers reads only. Measure the OR-word search as `fa_app` on a real corpus against `RETRIEVAL_TIMEOUT_MS`; that timeout is not caught on the full-text path.
- E9-T1: real OpenAI embeddings are UNVERIFIED (reply shape, gzip, latency against 350 ms, quality).
- Factory: parallel review parts of one ticket share the compose project `sde-e2-t8-it` and stop each other's run.

Owner:
- A local `.env` with `EMBED_MODEL=voyage-4` gives full-text results only. Set `EMBED_MODEL=text-embedding-3-small`.
- Before you roll the api image back across migration 0008, run `alembic downgrade 0007` from the new image.
