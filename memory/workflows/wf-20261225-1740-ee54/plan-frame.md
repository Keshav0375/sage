# Plan frame: tickets for architecture v3.1

Binding for every coordinator and writer of this step, after `ticket-rulings.md`. If a ticket and `context/finadvisor/arch/` differ, arch/ wins.

## Order and first slice
Epic order: E2, E3, E4, E5, E6, E7, E8. First build slice = the whole of E2, runnable in docker compose:
T9, T10, T1, T2, T3, T11, T12, T8, T7, T4, T5, T6.

## New files (E2)
- `E2-T9-spike-s-k1-kong-model-egress.md`
- `E2-T10-kong-model-egress-service.md`
- `E2-T11-openai-embeddings-through-kong.md`
- `E2-T12-luna-rerank-through-kong.md`

## File rules
- Format: skill `boss:layout`, section "Ticket file". Frontmatter keys keep their order. `key`, `issue`, `branch`, `pr`, `status` and the file name of an existing ticket never change. New tickets: `issue: null`, `branch: null`, `pr: null`, `status: "todo"`.
- `updated: "2026-12-25"` only in files that change. A file that needs no change stays byte-identical.
- `depends_on` for E2 tickets = exactly the rulings table. `[]` where the table says "-".
- `arch_refs` anchors: arch files have headings AND explicit `<a id="...">` anchors. Each anchor must resolve to one of them. Prefer the current heading slug (GitHub rules) in changed tickets.
- Old issue titles that name a removed product are retitled. Old vendor names appear in a ticket only where the ticket removes or replaces them, or as a file name that must stay.
- Keep UNCONFIRMED, ESTIMATE, ASSUMPTION and TBD from arch. No invented numbers. A TBD in arch stays TBD, or the ticket says who sets it and when.
- Every acceptance criterion can fail and names a test path or a command.
- Simple, clear English. No history lessons in ticket bodies: state what to build now.

## Decisions for the points the rulings leave open
P1. **Runner spend (E5-T11 owns; E5-T3, E8-T6 follow).** The runner's gateway writes one row per call to a JSONL file in the row format of the E2-T6 export. The workflow uploads it to the persist bucket at `ledger/runner/<YYYY-MM>/<run_id>.jsonl`, also when the run aborts or fails.
   - `eval-run` (an env is up): the last step runs an `ecs run-task` of the api image with `python -m src.llm_gateway.ledger_export import --key <that key>`. The rows land in `llm_ledger`, idempotent on row id, so the $25 stop sees them.
   - `golden-gen` (no env): upload only. E8-T6 makes the env-up import and the preflight total read `ledger/<YYYY-MM>.jsonl` and `ledger/runner/<YYYY-MM>/*.jsonl`, each row id counted once.
   - Limit to state: until the import runs, the live stop does not see runner spend; `budget_usd` caps each run.
P2. **`/llm/*` exposure test (E7-T6 and E7-T11).** Static, in `tests/infra/test_app_plan.py` (E7-T6): the ALB listener rules forward only the public paths, never `/llm/*`, and the ALB SG source is only the CloudFront prefix list. Runtime, in `80-smoke` (E7-T11): `POST /llm/answer` through CloudFront, also with a forged `X-Forwarded-For: 127.0.0.1`; it must not return a 2xx model answer and must carry no Kong response header. The local direct-to-Kong check (403 from an address outside the allow list, 401 without the key) belongs to E2-T10.
P3. **`/readyz` in `80-smoke` (E7-T11).** No new CloudFront behaviour. The smoke reads the ALB target health with the AWS API (health check path stays `/healthz`) and calls one `/v1/*` route through CloudFront. `/readyz` is read inside the env by the ECS container health check of `api` (E7-T6), so an unready api makes the task unhealthy. Any ticket text that calls `/healthz` or `/readyz` through CloudFront changes to this.
P4. **Consumer key header.** Kong `key-auth` default header `apikey` (ASSUMPTION; arch says TBD), `hide_credentials: true`. E2-T10 fixes it, E2-T2 uses it.
P5. **Master stays green after each ticket.** A ticket that removes a compose or `.env.example` key also removes or relaxes the setting that fails boot without it, or states which later ticket does and why nothing breaks between them. E2-T10 removes `ANTHROPIC_*` from compose, E2-T2 removes the package and settings, E2-T11 and E2-T12 remove Voyage.
P6. **Client.** Prefer the existing `httpx`; no `openai` SDK unless E2-T2 has a stated reason.
P7. **No forward dependency added.** Dependencies of E3-E8 tickets change only where rulings section 2 says so.

## Coordinators (no file overlap)
- C1: `E2-llm-gateway/**`
- C2: `E4-data-platform/**`, `E5-evaluation-llmops/**`, `E1-rag-core/tickets/E1-T8-*.md`
- C3: `E3-spa/**`, `E6-safety/**`, `E8-observability/**`
- C4: `E7-infra-and-delivery/**`
- C5, after C1-C4: `plan.md`, `README.md`, `publish-diff.md`
- Final checker: `Plan`, writes `plan-check.md`
