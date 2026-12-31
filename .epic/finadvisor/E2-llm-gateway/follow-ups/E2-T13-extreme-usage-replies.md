# Bound prompt and completion tokens of a reply

- type: bug, epic: E9 (after E9-T1), human only: no
- from: E2-T13 review round 2 (E2-T13/review.md)

Why: `_counts` (`backend/src/llm_gateway/transport.py`) bounds the cached and written tokens, but `prompt_tokens` and `completion_tokens` only by int32. 32 (sol) or 64 (terra) replies near 2^31 tokens, on turns of one tenant that are open together, overflow `used_usd`; every later reserve is refused and the second export and `mtd` exit 1. It fails closed and needs a faulty provider.
Do: when E9-T1 proves that a token is at least one byte, refuse `prompt_tokens` above the request bytes and `completion_tokens` above `max_completion_tokens` (then the byte bound is used).
