# Moves, part E2 (E2-T1 to E2-T15)

Joined from moves-e2-w1.md (1 row), moves-e2-w2.md (0) and moves-e2-w3.md (0). No E2 criterion needed AWS; the one row is a real OpenAI step (content rule 11).

| id | old key now (new number) | criterion (full text) | E9 ticket | test in its place (path::name) |
|---|---|---|---|---|
| M-w1-01 | E2-T5 (E2-T6) | Cassettes: record the seven `openai_*` cassettes (`openai_answer_cited`, `_insufficient`, `_truncated`, `_429_then_200`, `_500_twice`, `_interrupted`, `openai_degrade_cited`) with `REPLAY_RECORD=1` against a local Kong with a real OpenAI key if there is one; otherwise hand-write them and mark UNVERIFIED in `docs/testing.md`. The loader refuses files with `authorization` or `api-key`. | E9-T1 | `backend/tests/llm_gateway/test_cassettes.py::test_all_replay_offline` |
