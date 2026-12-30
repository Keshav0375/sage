---
name: code-infra
description: Rules for FinAdvisor Terraform, GitHub workflows, Docker images and the Kong image.
---

# Infrastructure and delivery code

Everything is code; no console or hand change
(`context/finadvisor/arch/deep-dive/16-everything-as-code.md#161-rule-and-legend`, ADR-077).
Factory agents write code and run local checks. They never run `terraform apply` or `destroy`
or AWS writes. Commands: `sde:review-infra`.

## Terraform (built by E7-T3 and later, in `terraform/`)

- Stacks in apply order: `bootstrap`, `dns-prod` (prod), `core`, `edge`, `jobs`, `app`
  (`context/finadvisor/arch/deep-dive/14-delivery-workflows.md#144-environments-and-iac`). State
  in S3 with `use_lockfile`, no DynamoDB. Tags `project=finadvisor`, `env`, `stack`.
- Demo pays nothing beyond the AWS free plan: no NAT, no Secrets Manager, no RDS Proxy, no
  interface endpoints (`context/finadvisor/arch/deep-dive/11-tech-stack.md#115-compute-network-iac-delivery`).
  Prod is a separate account that destroy tools refuse (ADR-059).
- Secrets: SSM SecureString through ECS `secrets`; the OpenAI key only in Kong containers; a
  rotated key gets a new parameter name
  (`context/finadvisor/arch/deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23`).
- Network chain: CloudFront -> public ALB (prefix list and secret header) -> api -> internal ALB
  -> Kong. No user route to Kong
  (`context/finadvisor/arch/deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22`).
- Terraform owns task definition and service; the workflow gives the digest; no
  `ignore_changes` (`context/finadvisor/arch/deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest`).

## Workflows
(source: `context/finadvisor/arch/deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079`,
`docs/ci.md`, ADR-079)

- One workflow for one job. PR workflows have no `paths` filter; each ends in a gate job with
  `if: always()`; required checks are `ticket-title` and the gates.
- Actions pinned to a full commit SHA with the tag in a comment; downloaded binaries checked by
  SHA-256; `permissions` read-only; `timeout-minutes` and concurrency on every job.
- PR jobs read no repository secret and call no paid service. AWS by OIDC only, no long-lived
  key. Deploy never calls indexing or evaluation, and they never deploy.
- A new gate is added to the branch rules (manual until E7-T4:
  `context/finadvisor/arch/deep-dive/16-everything-as-code.md#164-manual-steps`).
- A security exception has a reason and an expiry date (`.trivyignore`, pip-audit ids).

## Images and Kong

- Images: multi-stage, base pinned by digest, non-root, read-only root, arm64, built once per
  sha, deployed by digest
  (`context/finadvisor/arch/deep-dive/15-images-and-rollback.md#151-images`).
- `fa-kong` (built by E2-T5 in `kong/`): Kong 3.9.5 OSS, DB-less, admin API off, five `/llm/*`
  routes only, `key-auth` with `hide_credentials`, retries 0, `response_buffering=false`,
  status on 8100; config is a template in git baked into the image
  (`context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054`;
  `ai-proxy` behaviour on 3.9.5 is UNCONFIRMED, S-K1). No Enterprise plugin.
- Local compose: ports bound to 127.0.0.1 and overridable; required secrets have no default
  (source: `docker-compose.yml`).
