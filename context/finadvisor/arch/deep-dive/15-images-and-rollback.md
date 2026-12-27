> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 15. Images and rollback (v3.3, AWS)

Sources: [decision-v3.3](../../library/research/r6/decision-v3.3.md) sections 5 (R9; K3, K6), 6 (R10; K4) and 12. Tags such as R9, P3, DF and PF point to that file's sources. ADRs: [ADR-073](../decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed) (images), [ADR-074](../decision-logs.md#adr-074-rollback-per-object-and-deploy-order) (rollback). Paths and ownership are in [16](16-everything-as-code.md). This is a design, not built, unless a line says "exists".

### 15.1 Images

Source: R9, P3 section 5, DF section 3.

| Image | Used by | Base and rules |
|---|---|---|
| `fa-api` (arm64) | `api`, `worker`, `run-task` jobs | multi-stage `python:3.12-slim` pinned by digest, non-root, read-only root (then ECS Exec does not work). `backend/Dockerfile` exists with pinned base and user 10001 |
| `fa-kong` (arm64) | `kong` service, job sidecars | official Kong 3.9.5 Ubuntu pinned by digest, `USER kong`, writable `/tmp` and `/var/run/kong` volumes, `langfuse-tracer` plugin and `kong.yml` template. New |
| SPA | not an image | zip by git sha in S3, copied to the CloudFront bucket. Cognito settings are build-time (`VITE_*`), so it is built per environment from the certified sha. Prod keeps `releases/spa/<sha>.zip` in its persist bucket |

### 15.2 Build and checks

- **Build once.** arm64 runner, actions pinned by SHA, tags immutable (`sha-<git>`), deploy by `repo@sha256`.
- **Checks in CI:** Trivy and pip-audit. Both jobs exist in `.github/workflows/ci.yml`. Trivy scans only the api image today, so E2-T2 adds a `kong/` build and a `trivy image` scan of `fa-kong`.
- ECR **basic** scan on push. SBOM and provenance (`sbom: true`). The design does not use the enhanced (Inspector) scan.

### 15.3 Promotion and signing

- At `deploy-prod`, copy the digest that passed the demo release gate from demo ECR to prod ECR. Fail if the digest in prod differs.
- Then the prod registry signs it (ECR managed signing) and the deploy job verifies the signature.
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
- **Weekly job:** scan the deployed digests again. Fail if a digest of the last 3 task definition revisions is missing.
- Price: ECR storage $0.10 per GB-month (PF unit prices). Basic scan price is UNCONFIRMED (DF section 3). The cost estimate in decision section 9 includes neither.

### 15.5 Rollback per object

The rolling deploy (100% / 200%) with circuit breaker and alarm rollback stays ([ADR-066](../decision-logs.md#adr-066-production-delivery-alarms-and-load-tests)). Times are ESTIMATE. Documented times are UNCONFIRMED (DF section 4). "Manifest" means the release manifest of [16.3](16-everything-as-code.md#163-who-owns-the-image-digest).

| Object | Trigger | Steps | Time | Cannot undo |
|---|---|---|---|---|
| `api` | circuit breaker (at least 3 failures) or 5xx or TTFT alarm | automatic to the last COMPLETED deployment; else apply an older manifest | 5-10 min | database writes |
| `worker` | circuit breaker or outbox-age alarm (no load balancer health) | as `api` | 5-10 min | jobs already done |
| Kong image or config | circuit breaker or `/llm` error alarm (internal ALB `HTTPCode_Target_5XX_Count`, kong target group) | automatic; by hand: apply an older manifest | 5-10 min, drain up to 2 min more | `local` counters |
| SPA | smoke test or manual | copy the previous sha zip, invalidate `index.html` | 5 min | browser caches |
| Database schema | migration or data bug | expand-only migrations: roll back the image, keep the schema. Data damage: point-in-time restore to a new instance, erasure replay, switch | 0 / 2 h | writes after the restore point (RPO about 5 min) |
| Prompts, model ids | release gate or quality alarm | git revert, new image, same pipeline | 30 min | a model that OpenAI shut down |
| Index generation | reindex drill or recall drop | point the active pointer back (generation 1 is deleted only after verify) | 1 min | documents only in the new generation |
| Secrets | auth errors | revert the parameter name in git and apply (R7) | 5-10 min | a revoked key |
| Terraform | plan or apply fault | revert the commit, apply | 10-30 min | deleted data |

### 15.6 Deploy order and limits

- **Order:** migration, `kong`, `api`, `worker`, SPA.
- **Rollback order:** SPA, `worker`, `api`, `kong`. The migration stays (expand-only).
- The workflow changes one service per apply, because one apply cannot keep an order.
- **First prod deploy** has nothing to return to. Deploy a baseline, pass `/readyz` and a smoke test, and only then point DNS at prod (R10).
- The circuit breaker covers ECS deployments only. It does not cover the SPA, the schema or the index (DF section 5).
- **Launch gate:** a rollback drill is part of the prod launch gate.
- Retention (15.4) keeps every image that these steps need.

Related decisions that stay: restore and erasure replay ([ADR-065](../decision-logs.md#adr-065-recovery-backups-and-erasure-replay)), release gate (ADR-050), answer contract rolled back with the image (ADR-057, ADR-044).
