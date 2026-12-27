# D3: Q3 images and Q4 rollback (Worker C)

Read date for every fact: 2026-12-27. Method: AWS docs tools and WebFetch (the plan's fallback; Chrome was not used).
"npd" = no page date. "(inference)" = my own reasoning. Section C holds later findings and overrides A/B where they differ. Section D is the rollback table.

## A. Images (AWS)
- ECR lifecycle count types: `imageCountMoreThan`, `sinceImagePushed`, `sinceImagePulled`, `sinceImageTransitioned`; actions are expire or archive, applied "within 24 hours". https://docs.aws.amazon.com/AmazonECR/latest/userguide/LifecyclePolicies.html (npd)
- Count rule "images are sorted from youngest to oldest based on `pushed_at_time`". Same URL.
- In-use protection: the lifecycle page lists no exception for images used by running or older task definitions (whole page read). So do not assume protection (inference). Explicit confirm/refute statement: UNCONFIRMED. Same URL.
- AWS: "If you receive a CannotPullContainer error after you delete an older container image, then redeploy". https://repost.aws/knowledge-center/older-container-image-ecs (npd)
- "Keep 5" counts pushes, not deployments: five newer pushes (including undeployed builds) can expire the last good image (inference from the two facts above).
- ECS version consistency: "Amazon ECS resolves container image tags ... to container image digests" and uses them for later tasks; Service Connect proxy digests are not captured. https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-ecs.html (npd)
- Tag immutability: a second push returns `ImageTagAlreadyExistsException`; exclusion filters exist (`IMMUTABLE_WITH_EXCLUSION`). https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html (npd). The page also says "You cannot make some tags immutable while others aren't", which conflicts with its own exclusion filters.
- Replication: "supports both cross-Region and cross-account replication"; only the destination account needs a registry policy. https://docs.aws.amazon.com/AmazonECR/latest/userguide/replication.html (npd)
- ECR basic scan: OS packages only, "Manual and scan on push". Enhanced: Amazon Inspector, OS and language packages, scan on push or continuous. https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-scanning.html (npd)
- Enhanced re-scan window for accounts activated on or after 2026-10-15: 7 days since push / last in use. https://docs.aws.amazon.com/inspector/latest/user/scanning-ecr.html (npd)
- ECR managed signing (AWS Signer) is "automatic, recommended". https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-signing.html (npd)
- ECS signature enforcement: the documented way is a Lambda lifecycle hook ("validate container image signatures"), PRE_SCALE_UP, BLOCK_ON_FAILURE or audit mode. https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-signing-verification.html and https://aws.amazon.com/blogs/containers/streamline-container-image-signatures-with-amazon-ecr-managed-signing/ (npd)
- A native signature check by signing profile is documented for ECS "Nitro Sandbox" confidential policy only. https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ict-confidential-policy-configuration.html (npd). A native check for ordinary Fargate services: none found (UNCONFIRMED).
- EKS: "Gatekeeper and Ratify" or "Kyverno" with the AWS Signer plugin. https://docs.aws.amazon.com/eks/latest/userguide/image-verification.html (npd)
- ECS `readonlyRootFilesystem: true` gives a read-only root. https://docs.aws.amazon.com/securityhub/latest/userguide/ecs-controls.html (npd). It blocks ECS Exec: "You can't use the readonlyRootFilesystem task definition parameter". https://repost.aws/knowledge-center/ecs-error-execute-command (npd)
- Kubernetes: `readOnlyRootFilesystem` "Mounts the container's root filesystem as read-only"; `allowPrivilegeEscalation` "directly controls whether the no_new_privs flag gets set", default true. https://kubernetes.io/docs/tasks/configure-pod-container/security-context/ (npd)

## B. Rollback (AWS, Kubernetes)
- Circuit breaker rolls back to "the most recent deployment that is in a COMPLETED state"; with none, it "does not launch new tasks and the deployment is stalled" (first deploy). Threshold default `BOUNDED_PERCENT` 50 of desired count, clamped to min 3, max 200; counter resets on a healthy task by default. https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html (npd)
- Circuit breaker is for "Use this method when you want to stop a deployment when the tasks can't start"; alarms are for application metrics. https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-ecs.html (npd)
- Alarm rollback goes "to the last completed deployment"; a throttled `DescribeAlarms` can miss an alarm. Bake time is computed by ECS ("You can't set this value"). https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-alarm-failure.html (npd)
- Blue/green: "the blue revision is kept running until the bake time expires". https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-blue-green.html (npd)
- StopServiceDeployment ROLLBACK returns to "the previous service revision", also without the rollback option; only for an ongoing deployment. https://docs.aws.amazon.com/AmazonECS/latest/developerguide/stop-service-deployment.html (npd)
- Secrets: "Sensitive data is injected into your container when the container is initially started". https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html (npd). A reference to the plain ARN "will always pull down the latest secret"; a version stage or id pins it. https://aws.amazon.com/blogs/containers/latest-updates-to-aws-fargate-for-amazon-ecs/ (npd). So an old task definition gets the current value (inference). SSM `:version` selector for ECS: UNCONFIRMED.
- CloudFront: invalidation "takes several minutes"; AWS prefers versioned file names. https://docs.aws.amazon.com/whitepapers/latest/build-static-websites-aws/controlling-how-long-amazon-s3-content-is-cached-by-amazon-cloudfront.html (npd). An invalidation does not clear browser or corporate caches. https://aws.amazon.com/blogs/networking-and-content-delivery/cost-optimizing-your-aws-architectures-by-utilizing-amazon-cloudfront-features/ (npd)
- RDS PostgreSQL blue/green: after switchover the old primary "only allows read operations until you set ... default_transaction_read_only ... to 0 and reboot". The page describes no reverse switchover. https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/blue-green-deployments-switching.html (npd). "No automatic way back": UNCONFIRMED as an explicit statement (chunk truncated).
- Argo CD: "Rollback cannot be performed against an application with automated sync enabled." https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/ (npd)
- Argo Rollouts rollback window skips steps for revisions inside the window (since v1.4). https://argo-rollouts.readthedocs.io/en/stable/features/rollback/ (npd)
- `helm rollback` "rolls back a release to a previous revision"; `--history-max` default 10. https://helm.sh/docs/helm/helm_rollback/ (page generated 2026-10-15, v4.3.3)

## C. Later findings (images and rollback)
### Base images and the Kong image
- Docker: multi-stage builds; "pin the image version to a specific digest"; "use USER to change to a non-root user". https://docs.docker.com/build/building/best-practices/ (npd)
- Official Kong Ubuntu Dockerfile (master): `KONG_VERSION=3.9.5`, `USER kong`, `STOPSIGNAL SIGQUIT`. https://raw.githubusercontent.com/Kong/docker-kong/master/ubuntu/Dockerfile (npd)
- python slim: no vendor support/CVE statement read: UNCONFIRMED.
- Distroless `python3-debian13`: tags `latest`, `nonroot`, `debug`, `debug-nonroot`; amd64 and arm64; no Python-minor tags listed. https://raw.githubusercontent.com/GoogleContainerTools/distroless/main/README.md (npd)
- Chainguard free images "are limited to the latest build", tagged `latest` and `latest-dev`; version tags need a customer login. https://www.chainguard.dev/docs/chainguard/containers/concepts/container-categories (npd)
- Docker Hardened Images: Community tier free (Apache 2.0, SBOM, SLSA L3); Select from $5k/repo adds "Critical CVE fixes < 7 days" SLA and FIPS/STIG. https://www.docker.com/products/hardened-images/ (npd). Free launch announced 2025-12: https://www.docker.com/press-release/docker-makes-hardened-images-free-open-and-transparent-for-everyone/ (search result; page not opened). Pull needs a sign-in per https://jfrog.com/blog/scale-docker-hardened-images-with-jfrog/ (secondary, npd).
### Hardening on Fargate
- Fargate: `dockerSecurityOptions` is "not valid in Fargate tasks" (so no `no-new-privileges` option there, inference); `tmpfs` "not supported"; only `CAP_SYS_PTRACE` can be added; volumes are bind mounts only. https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-tasks-services.html (npd)
- Capability `Drop` (including `ALL`) is a valid task definition field; `capabilities` is supported on Fargate. https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-properties-ecs-taskdefinition-kernelcapabilities.html and https://docs.aws.amazon.com/sdk-for-python/v4/reference/clients/ecs/structures/LinuxParameters/ (npd)
- Kong read-only needs `database=off` and a config file at start. https://developer.konghq.com/gateway/install/docker/ (npd). Writable paths: "Kong Gateway needs writable volumes mounted at `/tmp`"; `KONG_PREFIX: /var/run/kong` "holds the PID file, Unix sockets, the LMDB cache, and the generated NGINX configuration"; config via `KONG_DECLARATIVE_CONFIG`. https://developer.konghq.com/gateway/install/docker-read-only/ (npd). On Fargate `tmpfs` is not supported, so these need bind-mount volumes (inference).
### Scan, SBOM, signing
- Trivy compromise: 2026-03-19 malicious v0.69.4 and 76 of 77 `trivy-action` tags force-pushed; 2026-03-22 images v0.69.5/6; "Images referenced by digest were not affected". Advice: "Pin GitHub Actions to full, immutable commit SHA hashes". https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23 (2026-03)
- GitHub: "Pin references to actions to a commit SHA". https://docs.github.com/en/actions/reference/security/secure-use (npd)
- Trivy runs where the workflow calls it (inference); it is free open source (no price page read).
- Inspector: $0.09 per image initial scan, $0.01 per rescan; scan-on-push repos have no rescan charge. https://aws.amazon.com/inspector/pricing/ (npd). ECR basic scan price: UNCONFIRMED (no price stated in docs read).
- `docker/build-push-action` adds provenance by default (`mode=min` private, `max` public); SBOM needs `sbom: true`. https://docs.docker.com/build/ci/github-actions/attestations/ (npd)
- GitHub artifact attestations: "SLSA v1.0 Build Level 2"; verify with GitHub CLI. https://docs.github.com/en/actions/concepts/security/artifact-attestations (npd). Plan needed for private repos: UNCONFIRMED.
- cosign/EKS: sigstore policy-controller admits an image only after all matching `ClusterImagePolicy` pass. https://docs.sigstore.dev/policy-controller/overview/ (npd)
### Promote and build
- Replication copies only content pushed after setup; keeps repository name; "majority ... in less than 30 minutes"; lifecycle policies, repo policies and tag immutability settings are not replicated by default. https://docs.aws.amazon.com/AmazonECR/latest/userguide/replication.html (npd)
- Explicit "digest is kept" statement: UNCONFIRMED. A digest is the content hash of the manifest, so an unchanged copy keeps it (inference). Copy-by-digest tooling: not researched, UNCONFIRMED.
- The destination keeps its own lifecycle: deletes are not replicated unless enabled (same URL).
- arm64: runners `ubuntu-24.04-arm` / `22.04-arm`; private repos draw on included minutes then per-minute. https://docs.github.com/en/actions/reference/runners/github-hosted-runners (npd). "Emulation with QEMU can be much slower than native builds." https://docs.docker.com/build/building/multi-platform/ (npd)
### Kubernetes rollback
- `revisionHistoryLimit` default 10; `progressDeadlineSeconds` default 600; "Kubernetes takes no action on a stalled Deployment other than to report a status condition"; a revision is created "if and only if" `.spec.template` changes (so ConfigMap data edits are not in rollback history, inference). https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ (npd)
- `kubectl rollout undo`, `--to-revision` "Default to 0 (last revision)". https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_undo/ (npd)
### Schema, models, vector index, SPA
- Expand / migrate / contract: https://martinfowler.com/bliki/ParallelChange.html (2014-05-13; old but the named source).
- Alembic: "It is always necessary to manually review and correct" autogenerate output; renames appear as drop plus add. https://alembic.sqlalchemy.org/en/latest/autogenerate.html (npd). A downgrade cannot bring back dropped data (inference); no Alembic sentence on downgrade safety read: UNCONFIRMED.
- RDS point-in-time restore creates "a new DB instance without modifying the source"; logs upload "every five minutes"; default parameter group unless given. https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html (npd). Restore duration: UNCONFIRMED.
- OpenAI: GA models get "At least 6 months" notice, specialized variants 3, preview as short as 2 weeks; a shut-down model "no longer accepts requests". Listed shutdowns include `gpt-5`, `gpt-5-mini` 2026-12-11 and `gpt-4o`, `gpt-4.1` family 2027-01-14; no 2026/2027 embedding shutdown listed. https://developers.openai.com/api/docs/deprecations (npd; dates as extracted by WebFetch, verify before a design relies on one)
- Postgres `CONCURRENTLY`: no write lock; failure leaves an "invalid" index to drop and retry; cannot run in a transaction block. https://www.postgresql.org/docs/current/sql-createindex.html (npd)
- pgvector: "create indexes concurrently"; mixed dimensions need expression/partial indexes per `model_id`. https://raw.githubusercontent.com/pgvector/pgvector/master/README.md (npd)
- Two generations or alias switch, and an old generation going stale: no official source read. Stale follows if ingestion writes only the new one (inference). Documented pattern: UNCONFIRMED.
- SPA: S3 versioning restore and hashed assets + no-cache `index.html` as one AWS recipe: not read, UNCONFIRMED (versioned file names are preferred by AWS, section B).

## D. Rollback table (8 rows)
"Time" is documented time only. URLs: CB = circuit breaker page, AL = alarms, BG = blue/green, SS = stop deployment, K8 = Deployment page (all in B and C).

### ECS
| object | trigger | mechanism | documented time | cannot roll back | URL |
|---|---|---|---|---|---|
| api | failed tasks/health, alarm, or operator | circuit breaker / alarms to last COMPLETED; blue/green shift back during bake; StopServiceDeployment; later: update service to old task definition | UNCONFIRMED (bake time is configured or computed) | DB writes, secret values, first deploy | CB, AL, BG, SS |
| worker | circuit breaker (tasks not starting), alarm, operator (no LB health; inference) | same rolling rollback; blue/green without a traffic shift for headless services | UNCONFIRMED | jobs already processed | CB, BG |
| Kong image | as api | old task definition by digest (inference) | UNCONFIRMED | config or secret changes made outside the image | CB |
| Kong config | bad config: tasks fail to start, or behaviour alarm | baked in image: same as image; loaded by `/config`: re-post the old file to every node (inference) | UNCONFIRMED | counters in memory (inference) | https://developer.konghq.com/gateway/db-less-mode/ |
| SPA | operator | repoint to old versioned folder or restore objects, then invalidate | "several minutes" for invalidation | browser-cached copies | CloudFront whitepaper (B) |
| schema | operator | roll forward, or expand/contract so old code still works; PITR to a new instance | UNCONFIRMED | dropped data via downgrade (inference); writes after the restore point | USER_PIT |
| prompts and model ids | evals or operator | revert the pinned version (inference) | UNCONFIRMED | a shut-down model | OpenAI deprecations |
| vector index | evals or operator | switch queries back to the old generation (inference) | UNCONFIRMED | documents ingested only into the new generation (inference) | pgvector README |

### EKS
| object | trigger | mechanism | documented time | cannot roll back | URL |
|---|---|---|---|---|---|
| api | operator; `ProgressDeadlineExceeded` only reports (600 s) | `kubectl rollout undo`; Argo Rollouts; `helm rollback` | UNCONFIRMED | DB writes, secret values, history beyond 10 | K8 |
| worker | as api | as api | UNCONFIRMED | jobs already processed | K8 |
| Kong image | as api | as api | UNCONFIRMED | changes outside the pod template | K8 |
| Kong config | operator | image-baked or versioned ConfigMap name in pod template: undo (inference); in-place ConfigMap edit is not in history | UNCONFIRMED | in-place ConfigMap edits | K8 |
| SPA | same as ECS (S3 + CloudFront) | same | "several minutes" | browser caches | whitepaper |
| schema | same as ECS | same; `helm rollback` does not undo a migration (inference; page says nothing) | UNCONFIRMED | dropped data | USER_PIT |
| prompts and model ids | same as ECS | same; Argo CD with auto-sync: revert in Git, rollback is refused | UNCONFIRMED | a shut-down model | Argo CD auto_sync |
| vector index | same as ECS | same | UNCONFIRMED | documents only in the new generation | pgvector README |

## E. UNCONFIRMED summary
Explicit ECR statement on in-use image protection; SSM version selector; native ECS signature check for Fargate; replication digest statement and copy-by-digest; python slim support; ECR basic scan price; attestation plan for private repos; RDS "no automatic way back" wording and restore duration; Alembic downgrade wording; all rollback times; SPA recipe; index generation pattern.
