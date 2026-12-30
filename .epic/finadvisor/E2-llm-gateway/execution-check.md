verdict: PASS

Paths: plan = `.epic/finadvisor/E2-llm-gateway/execution.md`; script = `/private/tmp/claude-501/s/498598513722/scratchpad/chk.py` (run with `python3 -I`).

| check | result | evidence (file:line or command) |
|---|---|---|
| json block parses, one json fence | ok | chk.py: `json fences 1` |
| T5-T9, T11-T17 once each in `order` and `tickets` | ok | chk.py: `order once True tickets True`, 12 keys |
| open = not done | ok | 12 `state.md` todo, T1-T4 and T10 done, ticket frontmatter agrees; `git log origin/master` #534-#538, head `b906a23` |
| no cycle; order respects edges | ok | chk.py: `no cycle`, `order violates dep []` |
| no edge lost or added (ticket files, epico, attempt-3) | ok | chk.py: no LOST, ADDED or changed line |
| `not_together_with` symmetric, equals the table | ok | chk.py: `asym []`, `table==json True 11 11` |
| pairs justified | ok | ticket texts of T8, T11-T17 name the files in the table (plus D6, D11/D13 for `test_v3_schema.py`, `transport.py`) |
| only merged tickets and their pairs leave | ok | entries T2, T4, T10; 8 pairs, each holds T4 or T10; no pair added |
| conflicts not missed | ok | only unordered, unexcluded pairs: T15 with T9, T14, T16, T17 (chk.py); shared files are separate blocks or small edits of `config.py`, compose, `.env.example`; none adds two revisions or edits the same workflow or module |
| spikes before what they change | ok | T1, T2 merged; T5, T6 name them, T8, T9, T12 are descendants |
| order | ok | longest chain T5..T11, T14, T16, T17 (9); T13, T12 alone at the end |
| migration head 0006; next is 0007 | ok | `git ls-tree origin/master backend/migrations/versions/` |
| E2-T2 changed the stub T5 copies | ok | `git diff --stat 71110ce b906a23 -- backend/scripts/spikes/s_k1/` |
| certificate values in `s_k1/up.sh` | ok | up.sh:63-65 |
| spike results as stated | ok | origin/master `docs/spikes/S-L1.md`, `S-E1.md`: every row FAIL (not measured), rate limit TBD; `S-K1.md`: x-ratelimit PASS, D4 row 6 of 6 |
| D11, D12 items for open tickets | ok | plan sections T5, T6, T8, T9, T15 against decision.md |
| D13, D14, D15 items | ok | plan T5, T8, "D14 holds for all 12", T9 cap 1000, "Outside the tickets" |
| E2-T2 entries in decision.md (open tickets) | ok | cert, apikey (T5), rerank cap (T9); the sample floor concerns the E9 live run |
| follow-ups E2-T1, E2-T2, E2-T10: items for open tickets | ok | arch-10-1 (T5, T15), chat-routes (T5, T6, T8, T15), apikey (T5), notes-for-T11-and-T14 (T11, T14); ADR addenda, docker, live run, check_image listed outside the tickets |
| arch 06 6.5 routes and plugins | ok | five routes kept; chat without `ai-proxy` is the recorded D11 departure |
| "every follow-up item has a ticket", read literally | not a claim of the plan; false as a fact | see Notes |

## Notes (not defects of this plan)

The plan does not say every follow-up has a ticket. Every item meant for an open E2 ticket is in it. These notes have no ticket that carries them (grep over `context/finadvisor/epic/*/tickets`):

- `E2-T10-check-image-red-on-master.md`: the plan says so itself.
- `E2-T3-ci-hardening.md`: `PROJECT_TOKEN` in `epic-flow.yml`, retargeted PR starts no CI, gate check accepts a pipe.
- `E2-T3-path-skip-pr2.md`: CI PR 2 (`changes` job), blocked by the branch-rules user step.
- `E2-T4-gate-test-hardening.md`: coverage gate tests, `epic_flow.py` board gaps.
- `E2-T4-epic-flow-on-main.md`: E8, no ticket text found for it.
- `E2-T10-elasticache-tls-unverified.md`, `E2-T10-valkey-url-query-string.md`: assigned to E8-T12, but `E8-T12-terraform-prod-data.md` does not mention `rediss`, `VALKEY_URL` or a query string.

## Fix

None.
