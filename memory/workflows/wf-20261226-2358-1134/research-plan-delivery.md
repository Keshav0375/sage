# Research plan: delivery (step `delivery`)

Budget: 3 usd / 60 min for everything. 1 coordinator, 4 workers in total (A, B, C, D), 1 skeptic.
Stop rule: stop when every item below has a sourced answer or is marked UNCONFIRMED. If the budget is nearly spent, mark the rest UNCONFIRMED.
Evidence folder (EV): `/Users/keshav/Projects/sage/context/finadvisor/library/research/r6/`

## Rules for every worker
- Each fact: short quote or exact value, URL, page date (or "no page date"), read date. No source means UNCONFIRMED. Mark your own reasoning "(inference)".
- Official docs first, then named engineering sources. Today is 2026-12-27; prefer 2026 sources.
- Pages: load the `researcher:browser` skill, use Claude in Chrome in a tab YOU created. Never navigate or close another tab. If Chrome fails 2 times, use AWS docs tools, WebFetch or WebSearch and say so in the file.
- Do not put the project name or personal details in any query, URL or request.
- Do not research again what `memory/workflows/wf-20261226-2358-1134/platform-facts.md` and EV P2, P3, P4 already say. Cite those files.
- No design recommendation beyond "best owner" in Q1. No ECS/EKS price comparison. No arch, ticket, code, GitHub or AWS change.
- Each worker writes only its own file. Do not start subagents.

## Worker A: Q1, edge without Kong -> EV `D1-edge.md`
Path: user -> CloudFront + WAF -> ALB -> api (FastAPI) -> internal Kong -> OpenAI.
Jobs that Kong does today for user traffic (from deep-dive 06 section 6.5 and 08 section 8.6; the list is complete, do not drop a row):
1. Path allowlist: 404 for a path that is not listed.
2. Strip client identity headers (`X-User-Id`, `X-Tenant-Id`, `X-Forwarded-User`).
3. Strip inbound `X-FA-*` headers.
4. Request size limit 16 KB on `/v1/*`.
5. Rate fuse per task: chat 600/min, resume 600/min, rest 1,200/min -> 429. (WAF per-IP 2,000 per 5 min and api per-user/per-tenant limits already exist.)
6. Correlation id `X-Request-Id`, set and returned.
7. SSE: no request or response buffering on chat routes.
8. Access log with a field whitelist (no Authorization, bodies, query strings) to CloudWatch and S3.
9. Health routes `/healthz` and `/readyz` proxied to the api.
10. Isolation of `/llm/*` from the internet (ALB rules, ip-restriction, key-auth). ip-restriction to loopback stops working when Kong is a separate service.
Find the documented facts:
- WAF: body inspection limit on CloudFront and on ALB (default, maximum, oversize handling, price effect); size constraint rules; rate-based rules (minimum limit, evaluation windows, aggregation keys, delay and accuracy caveats, response code); WAF inserting headers and whether it can remove one; custom 429 response; log field redaction.
- CloudFront: origin request policies and header removal; CloudFront Functions limits for header removal and URL checks (body access or not); header size limits; SSE, compression and buffering; origin response (read) timeout and origin keep-alive, default, maximum, and whether it counts between packets; maximum response timeout or completion timeout; VPC origins with an internal ALB; standard log fields.
- ALB: header modification and routing rules (can it remove or rewrite a request header?); `routing.http.drop_invalid_header_fields`; X-Forwarded-For modes and spoofing; header and request-line size limits; body limit for instance/IP targets; idle timeout default and maximum; whether it buffers responses; `X-Amzn-Trace-Id`; fixed-response rules; JWT verification or Cognito auth at the ALB; access logs.
- api: Starlette/FastAPI/uvicorn options for a body limit, disconnect handling, concurrency limit (`--limit-concurrency` returns 503), `forwarded-allow-ips`.
- What is lost without an API gateway for users; what AWS says API Gateway adds. Give the counter-argument too.
Write one table: job | today | best new owner | second layer | documented limit | evidence URL | what is lost.

## Worker B: Q2, internal Kong -> EV `D2-internal-gateway.md`
- Who runs an internal AI or egress gateway and how (Kong docs, Envoy AI Gateway, LiteLLM production docs, Cloudflare, or named companies' engineering posts): central service or sidecar, replicas, reasons. At least 3 named sources, or UNCONFIRMED.
- Reach it from the api: ECS Service Connect, ECS service discovery (Cloud Map DNS), internal ALB, Kubernetes ClusterIP Service. For each: load balancing, retries and outlier detection, timeouts for streams (Service Connect `idleTimeoutSeconds` and `perRequestTimeoutSeconds`, exact defaults for HTTP), TLS, deregistration, uneven load with long keep-alive connections (Kubernetes documents this).
- Kong for SSE of about 30 s to 60 s: service `connect_timeout`, `read_timeout`, `write_timeout`, `retries`, what each default is and whether read_timeout is between reads; `response_buffering`; upstream keepalive.
- Kong health: status API `/status` and `/status/ready` and what ready means in DB-less mode; graceful stop (`kong quit`, SIGQUIT against SIGTERM, wait time) and the container stop signal.
- DB-less config: baked in the image, mounted file or `POST /config`; what `/config` does to running workers and memory; validation (`kong config parse`, deck file validate/lint); how to roll out and roll back; config size limit.
- Provider key: Kong vaults (`env`, and `aws`: is it OSS or licensed, at 3.9?), TTL and rotation without a restart; ECS secret injection needs a new task (P3); two-key overlap for an OpenAI key; per-project keys.
- Protection now that Kong is a network service: security group, key-auth, ip-restriction, mTLS, `trusted_ips`, admin API off.
- Failure: what callers see when Kong is down or restarts mid-stream; retry only before the first token; circuit breaker in the caller; is a direct-to-provider bypass used by anyone. Known incidents, if any.
- Upgrade and rollback of the Kong version in DB-less mode.

## Worker C: Q3 images and Q4 rollback -> EV `D3-images-rollback.md`
Images (`api`, also used by worker and migration job; `kong` = official 3.9.5 plus one Lua plugin plus config; `spa` is static files in S3):
- Multi-stage build, base image choice for Python (slim, distroless, Chainguard, Docker Hardened Images: free or paid now), digest pin of the base, non-root user, and what the official Kong image runs as.
- Read-only root file system on ECS Fargate and Kubernetes, and what Kong needs to write (prefix and temp folders); drop capabilities, no-new-privileges.
- Scan: ECR basic, ECR enhanced (Inspector), Trivy. When each runs, and the price if stated. Report any 2026 security incident with a scan action and the advice to pin actions by commit SHA.
- SBOM and provenance: BuildKit attestations, GitHub artifact attestations, cosign, AWS Signer, ECR managed signing. Enforcement: what ECS documents for signature verification at deploy time (is there a native way, or lifecycle hooks only?), and EKS (Kyverno, Ratify/Gatekeeper, policy-controller).
- ECR tag immutability (and exclusion filters), deploy by digest, ECS software version consistency (tag resolved to a digest).
- Build once, promote across accounts: ECR cross-account or cross-region replication, repository policy, or copy by digest; keep the same digest.
- ECR lifecycle: rule types (count, days since push, days since last pull, archive if it exists), that an image used by a running or older task definition is NOT protected (confirm or refute), and what this means for "keep 5" as rollback retention.
- arm64 build: native GitHub arm64 runners against QEMU.
Rollback. For ECS and for EKS, one table: object | trigger | mechanism | documented time (else UNCONFIRMED) | what cannot be rolled back | URL. Rows: api; worker; Kong image; Kong config; SPA; schema; prompts and model ids; vector index.
- ECS: circuit breaker (threshold numbers), alarm rollback, blue/green bake time, StopServiceDeployment rollback, manual update to the old task definition; which revision it returns to and what happens on a first deploy. Kubernetes: `kubectl rollout undo`, `revisionHistoryLimit` default, `progressDeadlineSeconds` default and that it does not roll back alone; Argo Rollouts, Argo CD and Helm rollback limits.
- Changed secrets or parameters: an old task definition reads the current SSM or Secrets Manager value unless a version is given (confirm).
- SPA: S3 versioned folders or S3 versioning plus CloudFront invalidation time; hashed assets, no-cache `index.html`, keep old assets.
- Schema: expand and contract (named sources), Alembic downgrade caveats, data loss; RDS point-in-time restore makes a new instance; RDS blue/green switchover has no automatic way back (confirm).
- Prompts and models: version pin, OpenAI model snapshots and deprecation notice; a retired model cannot be restored.
- Vector index: pgvector `CREATE INDEX CONCURRENTLY`, two generations or alias switch; an old generation goes stale.

## Worker D: writer -> EV `delivery-facts.md`
Reads D1, D2, D3 and writes one file of at most 220 lines, in simple English: short sentences, no new facts.
Sections: 0 Short answers (3 to 5 lines for each question), 1 Edge job table (all 10 jobs) and what is lost, 2 Internal Kong, 3 Images, 4 Rollback (ECS and EKS table), 5 Conflicts with the current design text (cite deep-dive file and section; facts only, no decision), 6 UNCONFIRMED, 7 Skeptic verdicts and corrections.
Every fact keeps its URL, page date or "no page date", and read date. After the skeptic, the same worker applies the corrections.

## Skeptic
Checks `delivery-facts.md` against the live sources: the 12 to 15 claims that would change a design (WAF body limits; rate-rule limits; header removal owner; CloudFront and ALB stream timeouts; Service Connect timeouts and whether they cut a stream; Kong timeout defaults, `/status/ready`, vault licence; ECS signature enforcement; ECR lifecycle against running tasks; circuit breaker behaviour; Kubernetes has no automatic rollback; secret value on rollback), and that the edge table has all 10 jobs. Writes EV `D5-skeptic.md`.
