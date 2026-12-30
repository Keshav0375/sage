# E2-T9 notes for later tickets

- type: story, epic: E2, human only: no (the E9 item needs a real OpenAI key). Evidence: E2-T9/review.md, E2-T9/research.md.

- E2-T11: build `LunaRerankClient(transport, settings)` with the `KongTransport` that main.py makes; call `rerank_passages`. `degraded=True` with every `rerank_score` None is the "no score" case of ADR-061; `gate.py` still answers it with DEGRADED.
- E2-T11: `RERANK_CANDIDATES` accepts 1 to 5, and with 1 the gate refuses every reranked question. Use `ge=6` (review N1).
- Next edit of `tests/test_settings.py`: add one accept test for an https `COGNITO_JWKS_URL`; the old provider's URL tests were the only accept cases (review N2).
- E2-T13: a rerank cancelled at 1,500 ms leaves no ledger row but may be billed.
- E9-T1: UNVERIFIED on live OpenAI: reply shape, latency against 1,500 ms, score stability, and that 1000 completion tokens is enough for 15 scores. The cassette `openai_rerank.json` is hand-made.
