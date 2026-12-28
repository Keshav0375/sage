> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 15. Images and rollback (v3.3, AWS)

Sources: [decision-v3.3](../../library/research/r6/decision-v3.3.md) sections 5 (R9; K3, K6), 6 (R10; K4) and 12. Tags such as R9, P3, DF and PF point to that file's sources. ADRs: [ADR-073](../decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed) (images), [ADR-074](../decision-logs.md#adr-074-rollback-per-object-and-deploy-order) (rollback). Paths and ownership are in [16](16-everything-as-code.md). This is a design, not built, unless a line says "exists".

### 15.1 Images

Source: R9, P3 section 5, DF section 3.

| Image | Used by | Base and rules |
|---|---|---|
| `fa-api` (arm64) | `api`, `worker`, `run-task` jobs | multi-stage `python:3.12-slim` pinned by digest, non-root, read-only root (then ECS Exec does not work). `backend/Dockerfile` exists with pinned base and user 10001; the build context is the repository root, because `prompts/`, `warehouse/dbt/` and `eval/judge-status.json` go into the image |
| `fa-kong` (arm64) | `kong` service, job sidecars | official Kong 3.9.5 Ubuntu pinned by digest, `USER kong`, writable `/tmp` and `/var/run/kong` volumes, `langfuse-tracer` plugin and `kong.yml` template. New |
| SPA | not an image in AWS | one zip per git sha, built once for all environments ([ADR-078](../decision-logs.md#adr-078-frontend-and-backend-are-two-separate-systems)); environment values come from `config.json` ([17.10](17-frontend.md#1710-configjson-build-once-cache-rules)); prod keeps the zip in its persist bucket. The frontend container image is for local use and CI only and never goes to ECR ([17.13](17-frontend.md#1713-local-container-and-compose)) |

### 15.2 Build and checks

- **Build once.** arm64 runner, actions pinned by SHA, tags immutable (`sha-<git>`), deploy by `repo@sha256`.
- **Checks in CI:** Trivy and pip-audit. Both jobs exist in `.github/workflows/ci.yml` and move to `ci-security.yml` (E2-T2). Trivy scans only the api image today, so E2-T3 adds a `kong/` build and a `trivy image` scan of `fa-kong`.
- **Gate input.** The release gate report holds the image digests and the git sha. `deploy-prod` takes the run id of a green report ([14.8](14-delivery-workflows.md#148-release-and-rollback)); the certified sha for the SPA comes from the same report, or is a later commit that changes only `frontend/` ([17.11](17-frontend.md#1711-deploy-and-rollback-of-each-side-alone)).
- ECR **basic** scan on push. SBOM and provenance (`sbom: true`). The design does not use the enhanced (Inspector) scan.

### 15.3 Promotion and signing

- At `deploy-prod`, copy the digests named in the green gate report from demo ECR to prod ECR. Skip a digest that prod already has. Fail if the digest in prod differs.
- Then the prod registry signs it (ECR managed signing) and the deploy job verifies the signature. Tool and trust policy file for the check: E8-T17 decides (UNCONFIRMED).
- The frontend zip is copied from the demo to prod by sha and its SHA-256 is compared. There is no build in prod.
- No replication rule.
- Copy by digest keeping the same digest is UNCONFIRMED (DF section 3), so the check fails closed.
- The `prod-<sha>` tag keeps the image in the retention set.
- The deploy job checks the signature. ECS does not. A task definition registered by hand is not checked. No manual registration is allowed (K6). A lifecycle hook is a later step.
- The deploy job needs read access to the demo repositories from the prod account (ASSUMPTION: an ECR repository policy, in Terraform).

### 15.4 Retention and weekly check

ECR has no protection for images in use (DF section 3). A short count limit can delete an image that a rollback or a scale-out needs.

| Registry | Rule |
|---|---|
| prod | keep the last 30 `prod-*` images |
| demo | keep 30 |
| both | untagged images expire after 14 days |

- Check the rules with a lifecycle preview.
- **Weekly job:** workflow `weekly-digest`, scheduled, role `plan-ro` plus `ecr:StartImageScan` (ASSUMPTION). It scans the deployed digests again. It fails on a new HIGH or CRITICAL finding that has a fix, or if a digest of the last 3 task definition revisions is missing. It reports; it blocks nothing.
- Price: ECR storage $0.10 per GB-month (PF unit prices). Basic scan price is UNCONFIRMED (DF section 3). The cost estimate in decision section 9 includes neither.

### 15.5 Rollback per object

The rolling deploy (100% / 200%) with circuit breaker and alarm rollback stays ([ADR-066](../decision-logs.md#adr-066-production-delivery-alarms-and-load-tests)). By hand, "apply a manifest" means `_deploy` with a version id ([14.8](14-delivery-workflows.md#148-release-and-rollback)). Times are ESTIMATE. Documented times are UNCONFIRMED (DF section 4). "Manifest" means the release manifest of [16.3](16-everything-as-code.md#163-who-owns-the-image-digest).

| Object | Trigger | Steps | Time | Cannot undo |
|---|---|---|---|---|
| `api` | circuit breaker (at least 3 failures) or 5xx or TTFT alarm | automatic to the last COMPLETED deployment; else apply an older manifest | 5-10 min | database writes |
| `worker` | circuit breaker or outbox-age alarm (no load balancer health) | as `api` | 5-10 min | jobs already done |
| Kong image or config | circuit breaker or `/llm` error alarm (internal ALB `HTTPCode_Target_5XX_Count` of the kong target group, and `HTTPCode_ELB_5XX`) | automatic; by hand: apply an older manifest | 5-10 min, drain up to 2 min more | `local` counters |
| SPA | smoke check or manual | `deploy-frontend` with an older manifest version writes the old `index.html` and `config.json` again; hashed files are still there | 5 min | open browser tabs |
| Database schema | migration or data bug | expand-only migrations: roll back the image, keep the schema. Data damage: point-in-time restore to a new instance, erasure replay, switch (E8-T22 defines the switch as code: import, apply) | 0 / 2 h | writes after the restore point (RPO about 5 min) |
| Prompts, model ids | release gate or quality alarm | git revert, new image, same pipeline | 30 min | a model that OpenAI shut down |
| Index generation | reindex drill or recall drop | point the active pointer back (generation 1 is deleted only after verify) | 1 min | documents only in the new generation |
| Secrets | auth errors | revert the parameter name in git and apply (R7) | 5-10 min | a revoked key |
| Terraform | plan or apply fault | revert the commit, apply | 10-30 min | deleted data |

### 15.6 Deploy order and limits

- **Order** (`deploy-prod` or `deploy-demo`, scope `all`): the backend (`jobs`, migrate, schema-check, `kong` + smoke check, `api` + smoke check, `worker`), then the frontend. Each side can run alone. The job writes the schema image after `migrate` passes ([16.3](16-everything-as-code.md#163-who-owns-the-image-digest)).
- **Rollback order** (backend): `worker`, `api`, `kong`, then `jobs` (ASSUMPTION: last). A failed step rolls back every service that the run changed, and the `jobs` definitions. The migration stays (expand-only); `migrate` and `schema-check` stay on the image of the last migration. A failed frontend deploy rolls back the frontend only, and a failed backend deploy stops before the frontend.
- The workflow changes one service per apply, because one apply cannot keep an order.
- **Smoke check** (prod and `_deploy` in the demo). In the demo it uses the seeded demo firm user of `_smoke.yml`; the tenant `smoke` is prod only (ASSUMPTION). Prod: tenant `smoke` with a $5 monthly budget (ASSUMPTION), one Cognito user, the login method of `_smoke.yml`, password in SSM. E8-T18 names the login method and the grant that `prod-deploy` needs. It asks one fixed question through CloudFront. The question holds the run id, so the answer cache cannot serve it (E7 proves that the cache key changes). It needs a `citation` and `done`, not `degraded`, and a new ledger row. The job checks the row with the read-only `smoke-ledger-check` run-task from `jobs`, by `turn_id`, as `fa_app`, with the tenant context of the smoke user's tenant (ASSUMPTION). Host: the CloudFront default domain until the cutover, then `app.`. A failure fails the job. With no manifest (first deploy), the first `app` apply makes all three services, and the smoke check runs once, after it (ASSUMPTION).
- **First prod deploy** has nothing to return to. The baseline passes the smoke check before DNS points at prod (R10). Steps: [14.4.1](14-delivery-workflows.md#1441-prod-environment-d42-adr-059).
- The circuit breaker covers ECS deployments only. It does not cover the SPA, the schema or the index (DF section 5).
- **Launch gate:** a rollback drill is part of the prod launch gate. E9-T11 decides the objects and the pass rule.
- Retention (15.4) keeps every image that these steps need.

Related decisions that stay: restore and erasure replay ([ADR-065](../decision-logs.md#adr-065-recovery-backups-and-erasure-replay)), release gate (ADR-050), answer contract rolled back with the image (ADR-057, ADR-044).
