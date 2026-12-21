# Re-plan brief (workflow wf-20261220-1535-af99, step replan)

Goal: every E1..E8 ticket can be built by Keshav by hand from the master that Fin-E0T16 produces.
Fin-E0T16 deletes all v2 application code and keeps only the E0 foundation.

Source of truth for what exists after the cleanup:
/Users/keshav/Projects/sage/context/finadvisor/epic/E0-foundation/tickets/E0-T16-remove-v2-application-code-keep-the-e0-foundation.md
Treat its KEEP table as the only code that exists. Everything in DELETE is gone (frontend/**, tools/stub-chat-api,
terraform/**, tests/terraform, scripts/check_no_nat.sh, backend/src/{agent,retrieval,auth,lifecycle}/**,
backend/src/api/{chat,schemas,health,router}.py, backend/src/{cli,dependencies}.py, backend/src/db/{models,rls}.py,
backend/scripts/**, data/**, spikes/**, docs/adr/**, the v2 tests, E0-T10's frontend dev image and vitest).
Config keys removed: VOYAGE_API_KEY, JWT_SECRET, CONNECTOR_RATE_RPS_ECFR, CONNECTOR_RATE_RPS_EURLEX,
FCA_API_RATE_LIMIT_RPS, BQ_BIN, BQ_TIMEOUT_S, GCP_PROJECT_ID, LLM_MAX_ITERATIONS, FRONTEND_HOST_PORT, VITE_DEV_PROXY_TARGET.
CI jobs removed: frontend, stub-chat-api, terraform-edge. Required checks left: backend-static, backend-unit,
backend-integration, compose, pip-audit, gitleaks, trivy (trivy scans the backend image only).
main.py mounts only /healthz and /readyz.

Read-only reference: /Users/keshav/Projects/FinAdvisor (dirty clone; never write; `git show origin/master:<path>`).
Arch (binding): /Users/keshav/Projects/sage/context/finadvisor/arch/  Rules: /Users/keshav/Projects/sage/context/finadvisor/epic/README.md

## What to do in each of your tickets
1. Find text that treats DELETE code as existing: "Existing: ...", "replace X", "modify/extend v2 Y", v2 file
   paths, "never edit <deleted file>", ACs that run deleted tests/scripts/fixtures, or deps on E0-T10.
2. Rewrite so the ticket builds from scratch on the KEEP set. Name the new files to create. Keep the key, title,
   scope, arch_refs and ACs, except ACs that depended on deleted code (rewrite those so they still fail first and
   are runnable). Do not invent new features. Keep the existing ticket format (frontmatter + Summary,
   Description, Acceptance criteria). Never touch the `issue:` frontmatter. Set `updated: "2026-12-20"`.
3. Put back what the cleanup removed, in the ticket that first needs it:
   - E1-T4: Cognito settings (user pool id, app client id, region, JWKS URL) in Settings and .env.example; JWT_SECRET does not return.
   - E1-T5: VOYAGE_API_KEY in Settings and .env.example.
   - E3-T6: becomes "Scaffold Vite + React 19 + TS frontend" from scratch (frontend/ dir, vitest, a frontend dev
     image or compose service if the arch asks), plus the `frontend` CI job and the trivy frontend image scan; its
     ACs must add `frontend` back to master's required checks. Set its status to "todo" (the old done work is deleted).
     Rename the title to start "Scaffold" (keep key E3-T6; the file name may stay).
   - E7 (first terraform ticket, E7-T4): recreate terraform/ for AWS plus a terraform CI job (fmt/validate/tflint or
     what the arch says) added to required checks. Any network-policy guard (former check_no_nat.sh) comes back here only if the arch asks.
   - The stub chat API: only if an E2 ticket needs a fake LLM, put a local fake there (cassettes in
     backend/tests/fixtures/cassettes are KEPT and can serve).
4. depends_on: any dep on E0-T10 becomes E3-T6. Keep deps valid keys only. Do not create cycles.
5. Size stays S or M. If a ticket grows because it now builds from scratch, keep it M (split only if truly
   larger, and tell me) and add a line to that epic's epic.md under a heading "## Re-plan 2026-12-20 (pruned master)"
   listing each changed ticket and, for growth, why. Add that heading to every epic.md you own even if just "no ticket grew".
6. Tickets with no reference to deleted code: leave them byte-identical.

## Return (short, under 15 lines)
Per epic: changed ticket keys; size changes; dep changes; anything you could not resolve.
