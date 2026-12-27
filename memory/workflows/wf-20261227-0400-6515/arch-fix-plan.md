# Arch fix: work split and shared facts (scope boss:designer, 2026-12-27)

Read in this order: `rules.md` (THIRD set at the end wins), `arch-check.md` (fix texts), this file. All in this folder.
Arch = `/Users/keshav/Projects/sage/context/finadvisor/arch/`. `NN` = `deep-dive/NN-*.md`.
A line number in arch-check.md is from before the edits; find the quoted text.

## Method
Edit in place. Simple English, active voice, no text that repeats another file (link). Max 250 lines per deep-dive file. Keep headings; report a changed one.
Do not touch superseded v2 (GCP) blocks, `history/`, `00-as-built-baseline.md`, epic files, GitHub, FinAdvisor repo, AWS.
Decide nothing. A contradiction: smallest change that fits the rule, then name it in your rows file.
After the edits, grep your files for old statements: `bootstrap, core, app, edge` lists; "core ... task definitions"; app before edge; listener rules or app client order;
"no in-place deploy"; manifest content; `/readyz` or `/llm` "through the public ALB"; WAF rate rule without "prod only"; "applies app".
Every group writes its rows to `arch-fix-<a|b|c|d>.md` here: `| id | files changed | FIXED or OPEN + reason |`, one row per finding it touched, then changed anchors, then open points.

## Shared facts (same words in all files)
1. Stacks: `bootstrap` -> (`dns-prod`, prod only) -> `core` -> `edge` -> `jobs` -> `app`. State keys `envs/<env_id>/{core,edge,jobs,app}.tfstate`.
   `core` also holds the ALBs, listeners, target groups, listener rules, alias records `origin.` and internal Kong name (prod), and it makes the secret header value; `edge` reads it.
2. Image variables: `app` has one each for `kong`, `api`, `worker`; `jobs` takes the `fa-api` digest and the `fa-kong` digest (sidecars), and the schema image (fact 4).
3. Manifest: digests of `kong`, `api`, `worker` and the SPA sha. Written only after a deploy passes. `env-up` writes the first demo manifest after a green `80-smoke`.
   Before the first prod manifest, `_deploy` takes the digests from the gate report, and the drift plan covers no `jobs` and `app` yet.
4. Schema image (M29 with B5): `migrate` and `schema-check` stay on the image of the last migration, also in a rollback. After `migrate` passes, the job writes that digest to `releases/<env>-schema.json`
   beside the manifest (ASSUMPTION); `jobs` reads it. All other job definitions go back with the services.
5. `_deploy`: inputs `env`, `manifest` (`new` | `current` | version id), `scope` (`all` | `data` | one service | `spa`). `new` takes the run id of a green gate report and reads the image digests and the git sha from its artifact.
   The gate check is for prod; in `deploy-demo`, the rollback test needs a bad image that no gate passed, so there `new` takes the run id of an image build (ASSUMPTION).
   Order for `all`: `jobs`, migrate, schema-check, `kong` + smoke check, `api` + smoke check, `worker` (or the order that 15.6 has now), SPA. Rollback order: as 15 has now.
6. First prod deploy: `infra-prod` -> `deploy-prod` scope `data` -> `ops-prod` `tenant-create`, `user-create`, `ingest` -> `deploy-prod` scope `all` with smoke check = baseline manifest -> cutover.
   The tenants include the smoke tenant and its user. The WAF, with its prod rate rule, is on from the first `edge` apply; it is NOT part of the cutover (this replaces the B4 text).
7. Destroy (demo): services to 0; then `app`, `jobs` and `edge`; `core` last. `edge` may go in parallel with `app` and `jobs`, because `edge` uses nothing from them (ASSUMPTION, measure): a strict sequence would pass the 25 min cap.
   `env-down` also deregisters the task definition revisions of the env by family name.
8. `prod-deploy` role list: `dns-prod`, `core`, `edge`, `jobs`, `app` (B7 text plus `jobs`).
9. CloudFront fallback (demo only): the HTTPS listener with the self-signed certificate is in `core`; source range = variable `demo_allowed_cidrs`, empty by default, port 443, no secret-header rule.
10. Tickets: job definitions, ALBs and listeners of the demo stay with the ticket that has them today (E7-T5, E7-T8, E7-T9); `_deploy` and `deploy-prod` E8-T9; `deploy-demo` E7-T16;
    "new ticket: prod tenants, users and first corpus" for `ops-prod`; `restore` E7-T24; `index-flip` "the reindex ticket" with the number that 16 or the epic files give.

## Split (one writer per file)
- **a**: 14, 15, 16. Findings B1 (14), B2, B3, B4, B5, B6, B9, B10, M2, M4, M9 (14), M10 (14), M12 (14, 15), M13, M14, M16, M17, M18 (16), M19 (16), M25, M26, M27, M28, M29, M31.
- **b**: 06, 08, 09, 10. Findings B1 (08, 06, 09, 10), B3 (public ALB port rows in 08), B7, B8, B12, M1 (08, 06), M7, M9 (08), M10 (08), M18 (09), M19 (08), M20, M21 (06, 08), M22, M23 (08), M24 (09), M30, M32 (06, 08, 09).
- **c**: 01, 02, 03, 04, 04-1, 05, 07, 11, 12, 12-1, 13, deep-dive/README.md, decision-logs.md, architecture.md, state.md, decision-v3.3.md section 12. Findings B1 (12), B9 (DL), B11, M1 (DL), M3, M5, M6, M11, M12 (13), M15, M21 (12), M23 (04), M32 (04, 12), M10 (fuse keys, any file here), M24 (ADR if it lists the alarm); the ADR changes of the third set (074: stacks, manifest, `_deploy`; 077: `jobs` stack, `ops-prod`; or the ADR that fits); old stack lists anywhere in these files.
- **d** (after a): diagrams, architecture-diagram.md. M8 and every diagram with stacks, order, deploy flow or `/v1/admin`; three main-05 labels.
