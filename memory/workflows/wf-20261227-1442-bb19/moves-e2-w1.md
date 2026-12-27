# Moves, part w1 (E2-T1, E2-T3..T9)

No criterion in these tickets needed AWS. One real OpenAI step moved (content rule 11).

| id | old key now (new number) | criterion (full text) | E9 ticket | test in its place (path::name) |
|---|---|---|---|---|
| M-w1-01 | E2-T5 (E2-T6) | Cassettes: record the seven `openai_*` cassettes (`openai_answer_cited`, `_insufficient`, `_truncated`, `_429_then_200`, `_500_twice`, `_interrupted`, `openai_degrade_cited`) with `REPLAY_RECORD=1` against a local Kong with a real OpenAI key if there is one; otherwise hand-write them and mark UNVERIFIED in `docs/testing.md`. The loader refuses files with `authorization` or `api-key`. | E9-T1 | `backend/tests/llm_gateway/test_cassettes.py::test_all_replay_offline` |
