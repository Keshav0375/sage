# E4 and E5 tickets checked against arch v3.3 (2026-12-27)

| key | changed or "read, no change" | what changed |
|---|---|---|
| E4 epic.md | changed | Out of scope: the Glue database and Athena workgroup are in E4-T9, not E7; history section removed |
| E4-T1 | read, no change | |
| E4-T2 | changed | job task definition is in the `jobs` stack (E7-T8); sidecar `KONG_LLM_BASE_URL=http://localhost:8000/llm`, limit 600; ref 04 4.7; corpus path is `backend/corpus/`, copied by the Dockerfile, with an image criterion |
| E4-T3 | read, no change | |
| E4-T4 | read, no change | |
| E4-T5 | read, no change | |
| E4-T6 | read, no change | |
| E4-T7 | changed | worker is its own service in prod, shared task in the demo (stale 05 5.6 quote replaced); relay makes no model call |
| E4-T8 | changed | open question replaced by the INSERT grant migration for `fa_worker`, with a criterion |
| E4-T9 | changed | builds `terraform/core/warehouse.tf` (Glue, workgroup, 1 GB cap; ASSUMPTION) with a criterion; uses the E4-T8 grant; ref 16.2; depends_on; all criteria run without AWS (DuckDB `test` target, botocore Stubber); dbt project in the image, with a criterion |
| E4-T10 | changed | seed command under `backend/src/`, `seed` run-task (not `migrate`); firm documents go in by the `ingest` job (ASSUMPTION); `fa_owner` policy migration; seed report; two criteria; refs; `ingest run --source firms` (ASSUMPTION) with a criterion; `backend/corpus/synthetic/` |
| E4-T11 | read, no change | |
| E5 epic.md | changed | ADR-076 work (C1, C3, C4, C5) in scope, ADRs, exit criteria, arch_refs; history section removed |
| E5-T1 | changed | 40 replay fixtures (13.1), in title, summary, description and criteria |
| E5-T2 | changed | report-only `unsupported_quote` class; `image_digests` field (13.7); two criteria; refs |
| E5-T3 | changed | criterion for `eval/golden/schema.json`; dead 12.3 anchor fixed; golden validator step in `eval-smoke`, with a criterion |
| E5-T4 | read, no change | |
| E5-T5 | changed | builds the mirror command for `eval/golden/`, tested on a stubbed S3 (bucket is E7-T3) |
| E5-T6 | read, no change | |
| E5-T7 | changed | adds the judge labels to the mirror command, tested on a stubbed S3 |
| E5-T8 | read, no change | |
| E5-T9 | read, no change | |
| E5-T10 | changed | C1 per-tenant exact-scan check with a 30% superseded fixture, C3 run, C4 and C5 arms; five criteria; refs. Now larger than M |
| E5-T11 | changed | "localhost Kong" is now `KONG_LLM_BASE_URL`; `eval.sample.v1.json` schema; `eval/judge-status.json` in the image; two criteria; ref 05 5.6 |
| E5-T12 | changed | `prompts/` ships in the `fa-api` image, with a criterion; ref 16.2; CI hash-name check criterion |

## frontmatter changes
- E4-T9 `depends_on`: added E4-T8 (it inserts `quarantine_items` with the grant E4-T8 adds). `epic/plan.md` section 3 still lists E4-T1, E4-T3.
- `arch_refs` added: E4-T2, E4-T9, E4-T10, E5 epic, E5-T2, E5-T10, E5-T12. E5-T3: one anchor fixed.
- E5-T10 `depends_on` already had E4-T10. No size or title changed.
- E5-T1 title: 10 items is now 40 items (`epic/plan.md` section 3 not updated).
- E5-T10 size: stays M in the file, but the work is larger than M. Not split.

## arch gaps
1. Athena workgroup and Glue: 16.2 gives them to E4-T9 in `terraform/core/`; the E7-T6 ticket (item 6) also builds them. E7-T6 needs to drop or reuse them.
2. Seed: 05 5.4 says `seed` (as `fa_owner`) includes firm documents; 04 4.3 and 4.7 give `seed` no Kong sidecar, so it cannot embed. E4-T10 sends the documents through `ingest`. E7-T11 `env-up` must then run that ingest for the firm sources.
3. Quarantine: 08 8.6 says an operator `release` or `reject` is recorded; 05 5.3 has no column for it, E4-T8 puts release out of scope, and E6-T5 says E4-T8 provides the record.
4. C1: the arch gives no recall or p95 number that counts as a "miss".
5. C4: it names EN, DE and FR text search configs; the corpus is planned as English (E4-T4 ASSUMPTION).
6. `fa-api` build context is `backend/`; `prompts/` and `warehouse/dbt/` (run after ingest) must be in the image, and the arch does not say how.
7. 13.7 report holds image digests; the arch does not say how the harness gets them (E5-T2 takes them from the caller).
8. E7-T11 names the commands `migrate-seed` and `ingest-index` as owned by E1 and E4; no E4 ticket defines a command with those names (the arch names none).
9. E7-T6 duplicates the Glue database and Athena workgroup of E4-T9 and must use them.
10. E7-T11 must run `python -m ingest run --source firms` in `env-up`.
11. Quarantine release has no column in 05 5.3, while E6-T5 expects E4-T8 to provide it.
12. 13 gives no number for a C1 miss; C4 compares DE/FR search configs on an English corpus.
13. `warehouse/dbt/`, `eval/judge-status.json` and `prompts/` need a build change (context is `backend/`); E7-T11 `20-build-images` must build the same way. E4-T3 to T6 write `corpus/...`, which means `backend/corpus/...`.
