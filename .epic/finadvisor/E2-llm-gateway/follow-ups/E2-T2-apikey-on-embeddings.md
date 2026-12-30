# Every /llm route must drop `apikey` before OpenAI, embeddings too

- Type: bug, for E2-T5. Needs a human: no.
- Why: reproduced in the E2-T2 review: the `ai-proxy` `preserve` route forwarded the caller's `apikey` header upstream, against arch 08 line 48. The spike config now removes it with `request-transformer`.
- Do: use `hide_credentials` or the same removal on all five routes and prove it with the stub in `check_kong.sh`. Also turn on upstream certificate verification (off by default; values in `s_k1/up.sh`).
