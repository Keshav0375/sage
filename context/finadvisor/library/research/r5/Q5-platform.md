EVIDENCE — Q5 platform weight (workflow wf-20261213-1421-3a8e, step research, attempt 1, W-platform)
Read 2026-12-13. Ticket counts: files under context/finadvisor/epic/ (excluding _superseded and epic.md) that name each piece's component or ADR ids (grep -il). One ticket can match several pieces, so the shares overlap. Union of all pieces = 181 of 315 (57%).

## Summary table

| piece | today | cost/month (demo) | tickets (share of 315) | lighter variant | saving | binding? | source |
|---|---|---|---|---|---|---|---|
| Kong (ADR-011) | Kong 3.9 OSS on Cloud Run in front of the API | ~$0 idle with min-instances=0. ~$5-15 if kept warm (ESTIMATE: the Cloud Run price page did not render) | 45 (14%); E2 holds 20 | DB-less single container, declarative kong.yml, no Konnect/DB, plugins limited to auth+rate-limit+request-id | ~$0; ~10-15 tickets (ESTIMATE) | YES: Kong itself is binding. DB-less keeps it, so this is only a trim | cloud.google.com/run/pricing (did not render) |
| Kafka: Confluent Basic + SR + outbox (ADR-012) | Confluent Cloud Basic, Schema Registry, transactional outbox | $0 base. "First eCKU free, then $0.14" per eCKU-hour. $0.05/GB in/out. $0.08/GB-month storage. "Clusters scale to zero". SR Essentials free up to 100 schemas | 87 (28%); E5 14, E10 15, E12 8 | (a) Keep Confluent Basic + outbox but drop SR, using JSON schemas in the repo. (b) Redpanda Serverless (not read). (c) Pub/Sub. (d) Postgres outbox only | (a) $0, ~10 tickets. (c)/(d) $0, ~40-50 tickets | (a) no. (b)-(d) YES, because Kafka is a learning goal: scope question | confluent.io/confluent-cloud/pricing; r4/pages/confluent-sr.md |
| ETL: BigQuery + Dagster + dbt bronze/silver/gold | BQ datasets per layer, Dagster orchestration, dbt models | BQ: "first 1 TiB of query data processed per month is free"; "first 10 GiB is free each month". So ~$0. Dagster OSS on Cloud Run (webserver+daemon) ~$5-20 if always-on (ESTIMATE) | 87 (28%); E6 11, E12 11, E10 9, E1 7 | dbt-core + BigQuery only, run by Cloud Scheduler → Cloud Run job, no Dagster. Or dbt + DuckDB locally | ~$5-20/month; ~15-20 tickets (Dagster deploy, sensors, assets UI) | YES: ETL is a learning goal. Dropping Dagster keeps dbt and the medallion layers, so it is a scope question | cloud.google.com/bigquery/pricing |
| Regional cells (ADR-031/033) | Cell directory, cell-scoped keys, multiple logins, tenant-move runbook; second cell local only | $0 built (local compose). A real second cell is unpriced: Cloud SQL instance + storage would dominate (r4 P-simplicity) | 92 by loose grep (cell_id appears widely); E13 15 is the hard core | One region, cell-ready keys (cell_id column + directory stub), no E13 multi-cell runtime or tenant-move | $0; ~12-15 tickets (most of E13) | Not named binding → recommendation | r4/P-simplicity.md |
| Model Armor | Ingest + chat screening | "no cost ... up to 2 million tokens per month ... beyond ... $0.10 per million tokens". About $0.40 per full ingest pass | 15 (5%); E4 8 | Keep chat screening only, drop ingest screening | <$1; ~3-4 tickets | Guardrails are a learning goal, and chat screening keeps it: trim, not a removal | r4/pages/D-model-armor.md |
| Blue/green embedding generations (ADR-035) | Two vector columns, cutover | $0-1 per re-embed; +80 MB transient | 9 (3%) | Re-embed in place in a maintenance window | $0; ~4 tickets | no | r4/P-simplicity.md |
| Deletion ledger + proof of deletion (ADR-029/030) | Ledger, erasure across PG/BQ/Kafka/Langfuse, proof record | ~$1-3 (backups); eraser $0 | 26 (8%); E12 6, E10 6 | Ledger + PG/BQ erasure + simple proof row, no cross-system attestation report | $0; ~8 tickets | no (unless Keshav counts it in the compliance learning) | r4/P-simplicity.md |
| Data contracts / quarantine (ADR-034) | Contracts at ingest, quarantine table and UI | $0 | 25 (8%); E11 9 | dbt tests as contracts + one quarantine table, no UI (E8) | $0; ~6 tickets | Part of the ETL learning goal; light | — |

## Detail
- Cost: the heavy pieces add roughly $5-35/month on top of the E10 baseline of $110-160 (r4). Dagster always-on and a warm Kong are the only real idle costs. Confluent Basic, BigQuery and Model Armor all idle at $0 per their own pricing pages.
- Most of the weight is in tickets, not dollars: Kafka (87), ETL (87) and cells (92 loose / ~15 core) drive about 57% of the plan between them.
- Biggest savings by tickets:
  1. Kafka down to a Postgres outbox only or Pub/Sub: ~40-50 tickets. Touches a binding choice.
  2. ETL without Dagster: ~15-20 tickets and ~$5-20/month. Touches a binding choice, though dbt and the medallion layers stay.
  3. Cells down to one region with cell-ready keys: ~12-15 tickets. Not binding.
  Non-binding runners-up: deletion proof trim (~8), contracts without UI (~6).

Improvements: set min-instances=0 on Kong and Dagster. Use SR Essentials (free ≤100 schemas). Defer E13 runtime to an optional epic.
Gaps: Cloud Run pricing page did not render, so the Kong/Dagster runtime cost is an ESTIMATE. Redpanda Serverless and Pub/Sub prices were not read. Ticket saving counts are estimates from grep, not per-ticket review. ADR text was not re-read (time budget); r4 synthesis was used.
