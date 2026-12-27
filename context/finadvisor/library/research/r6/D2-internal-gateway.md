EVIDENCE D2 (Q2: internal Kong). All pages read 2026-12-27.
Method: Chrome not used (refused). AWS docs tools, WebFetch and Exa used. WebFetch text is a small-model extraction, so quotes from it need a live check before they decide a design. "No page date" unless a date is given.
Cite, not repeated: EV P2, P3, P4 and workflow platform-facts.md.
URL short forms: KONG = https://developer.konghq.com ; ECS = https://docs.aws.amazon.com/AmazonECS/latest

## 1. Who runs an internal AI or egress gateway
- Cloudflare (2026-04-20), own staff tooling: "every LLM request routes through AI Gateway. This gives us a single place to manage provider keys, cost tracking, and data retention policies." A central managed service. Replica count not given. https://blog.cloudflare.com/internal-ai-engineering-stack/
- WRITER (2025-12-11): replaced hard-coded routing with a central "LLM Gateway"; "highly available by default with multiple replicas". https://writer.com/engineering/rebuilding-ai-infrastructure-scale-llm-gateway/
- Midas (2026-02-03): all internal services, workers and jobs call a LiteLLM proxy deployment behind a load balancer; one isolated stack per environment. https://engineering.getmidas.com/scaling-llm-usage-with-litellm-monitoring-quotas-and-spend-management-04b7d818a782
- Exowatt (2026-10-08): "one gateway between every caller and every provider ... the only thing on the network that holds a model credential". One small container (not replicated, inference from the text). https://whitepapers.exowatt.com/papers/one-key-every-model-the-llm-gateway-behind-our-agents/
- LiteLLM docs: "Run at least two serving replicas on separate nodes and spread them across zones." https://docs.litellm.ai/docs/proxy/deploy/ha/overview ; "Run Redis (7.0 or newer) as soon as you run more than one proxy instance." https://docs.litellm.ai/docs/proxy/prod
- All five use a central service. No named source found that runs the model gateway as a per-app sidecar. A Kong recommendation: UNCONFIRMED (P4). Envoy AI Gateway (now "Agent Router") documents control plane and data plane only, no replica or placement advice: https://aigateway.envoyproxy.io/docs/concepts/architecture/

## 2. How the api reaches Kong
| | ECS Service Connect | ECS service discovery (Cloud Map DNS) | internal ALB | K8s ClusterIP |
|---|---|---|---|---|
| balancing | proxy sidecar, round robin [a] | DNS A records [b] | round robin default; least outstanding requests option [c] | iptables mode picks a backend "at random" per connection [d] |
| retries / outliers | 2 retries; 5+ failed connections in 30 s ejects host 30-300 s [a] | none; app "must implement extra logic to have retries" [b] | health checks; anomaly mitigation with weighted random [c] | none in Service (inference) |
| stream timeouts | per request 15 s, idle 5 min [a][e] | none in the path (inference) | idle 60 s, 1-4000 s [f] | none in Service (inference) |
| TLS | TLS 1.3 with AWS Private CA (P3) | app's own | listener TLS | app's own / mesh |
| deregistration | new connections balanced to new tasks [a] | DNS TTL lag [b] | delay 300 s default [c] | see P2 |
- [a] ECS/developerguide/service-connect-concepts-deploy.html
  - "The default timeout value is 15 seconds, but it can be updated." and "perRequestTimeout - The amount of time waiting for the upstream to respond with a complete response per request. A value of 0 turns off perRequestTimeout ... The default is 15 seconds." Set only when appProtocol is HTTP/HTTP2/GRPC.
  - "The idleTimeout default for HTTP/HTTP2/GRPC is 5 minutes." TCP: 1 hour.
  - "round-robin strategy"; "Number of retries: 2"; "5 or more of the connections failed in the last 30 seconds, then the proxy avoids that MySQL task for 30 to 300 seconds."
  - "add 256 CPU units and at least 64 MiB" per task for the proxy.
  - LOAD-BEARING: a 30-60 s SSE answer is cut at 15 s with HTTP appProtocol unless perRequestTimeoutSeconds is raised or set to 0 (inference from "complete response").
- [b] ECS/developerguide/interconnecting-services.html : "This approach ... provides low latency. There are no extra components"; "you must implement extra logic to have retries"; DNS may point at a container "that's no longer there". AWS "recommend[s] Service Connect" (same page).
- [c] https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-target-group-attributes.html : "The round robin routing algorithm is used by default"; "waits 300 seconds before completing the deregistration process".
- [e] ECS/APIReference/API_TimeoutConfiguration.html : same defaults for idle; "If idleTimeout is set to a time that is less than perRequestTimeout, the connection will close when the idleTimeout is reached". The API page states no perRequest default; the developer guide states 15 s.
- [f] https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-load-balancer-attributes.html : "By default ... 60 seconds"; "send at least 1 byte of data before each idle timeout period elapses". It also recommends an application idle timeout larger than the ALB one.
- [d] https://kubernetes.io/docs/reference/networking/virtual-ips/ : "select a backend Pod at random".
- Uneven load with long connections: Kubernetes blog (2018-11-07, old): for HTTP/2 "Once the connection is established, there's no more balancing to be done"; for HTTP/1.1 connection-level balancing is "good enough". https://kubernetes.io/blog/2018/11/07/grpc-load-balancing-on-kubernetes-without-tears/ . So the api-to-Kong risk is low on HTTP/1.1 and real on HTTP/2; long keep-alive pools still delay new pods getting traffic (inference). A statement in the current K8s reference docs about this: UNCONFIRMED (page read was cut).

## 3. Kong for SSE of 30-60 s
- KONG/gateway/entities/service/ : connect_timeout, read_timeout, write_timeout default 60000 ms; retries 5. read_timeout is "The timeout in milliseconds between two successive read operations", so it is an idle gap, not total stream time. A 60 s silent wait before the first token would hit it (inference).
- response_buffering: see P4 (set false on the streaming route).
- KONG/gateway/configuration/ : upstream_keepalive_pool_size 512, upstream_keepalive_max_requests 10000, upstream_keepalive_idle_timeout 60.
- Whether retries=5 can re-send a model POST already sent upstream: UNCONFIRMED. Cautious value for a paid call is retries=0 or 1 (inference).

## 4. Health and graceful stop
- KONG/gateway/traffic-control/health-check-probes/ : /status gives 200 "if Kong Gateway is running"; /status/ready gives 200 "if Kong Gateway has a valid config and is ready to serve", else 503. In DB-less, a node with no loaded config is not ready.
- status_listen default in 3.9.1 is 127.0.0.1:8007 ("read-only endpoint"); a probe from outside the container needs another address. https://raw.githubusercontent.com/Kong/kong/3.9.1/kong.conf.default
- KONG/gateway/cli/reference/ : kong quit sends SIGQUIT, "all requests will finish processing before shutting down"; -t timeout default 10 s then SIGTERM; -w wait default 0. kong stop sends SIGTERM (no drain).
- Official image: "STOPSIGNAL SIGQUIT", "USER kong". https://raw.githubusercontent.com/Kong/docker-kong/master/ubuntu/Dockerfile (master, KONG_VERSION 3.9.5)
- A stream up to 60 s needs a container stop timeout above the stream length; Fargate max 120 s, default 30 s (P2/platform-facts) (inference). worker_shutdown_timeout default: UNCONFIRMED. Whether ECS honours the image STOPSIGNAL on Fargate: UNCONFIRMED.

## 5. DB-less config
- KONG/gateway/db-less-mode/ : loaded at startup (declarative_config or declarative_config_string) or by POST /config; it "replaces the entire configuration"; /config "doesn't affect other Kong Gateway nodes", so each node is loaded on its own; entity CRUD returns 405. Entities live in LMDB.
- Size: lmdb_map_size default 2048m (KONG/gateway/configuration/). The db-less page also says the entities must fit in the cache (mem_cache_size default 128m).
- /config memory and worker effects: not in the docs read. GitHub reports (not docs): memory growth after config pushes on 3.5-3.7, one user says fine on 3.8, a 2026-08-10 comment reports a slow leak on 3.9.1, issue still open. https://github.com/Kong/kong/issues/13553 . Cause not confirmed.
- Validation: "kong config parse <file>": "check its syntax ... but do not load it" (KONG/gateway/cli/reference/). "deck file validate" also checks broken references, offline (KONG/deck/file/validate/). "deck file lint": UNCONFIRMED (not on that page).
- Roll out / roll back: Kong documents no DB-less procedure in pages read: UNCONFIRMED. Baked or mounted file = new task deployment, rollback = previous image or task definition; POST /config = push old file to every node (inference).

## 6. Provider key
- Vaults bundled in OSS 3.9.1: only "env". https://raw.githubusercontent.com/Kong/kong/3.9.1/kong/constants.lua
- AWS Secrets Manager vault: "This tutorial requires Kong Gateway Enterprise." min 3.4. KONG/how-to/configure-aws-secrets-manager-as-a-vault-backend-with-vault-entity/ . So "aws" vault is licensed, not OSS (matches the bundled list).
- 3.9.1 code has a secret rotation timer (KONG_VAULT_ROTATION_INTERVAL, default 60 s) and TTLs. https://raw.githubusercontent.com/Kong/kong/3.9.1/kong/pdk/vault.lua . An env var of a running container does not change, so with vault "env" rotation still needs a new task (inference; ECS injection rule in P3).
- OpenAI: create a replacement key, update apps, revoke the old one "once you've verified that the replacement works"; use separate projects for staging and production, and "a project service account" for an app. https://developers.openai.com/api/docs/guides/production-best-practices . Two-key overlap is implied by these steps, not named.

## 7. Protection of Kong as a network service
- Admin API default listens on 127.0.0.1 only; "highly recommended to avoid exposing the Admin API"; admin_listen=off disables it. KONG/gateway/configuration/ . (/config needs the admin API, so admin off means config only at start: inference.)
- trusted_ips default none: "trusted IP address blocks that are known to send correct X-Forwarded-* headers". Same page.
- ip-restriction uses the client IP (X-Real-IP by default, real_ip_header); behind a proxy set trusted_ips. KONG/plugins/ip-restriction/ . No tier named. Loopback-only rules stop working for a remote caller (inference).
- mtls-auth plugin: "tier: enterprise". KONG/plugins/mtls-auth/ . Encrypt and authenticate the hop by Service Connect TLS or ALB instead in OSS (inference; Service Connect TLS in P3).
- Security group per service: P3 / platform-facts. key-auth is an OSS bundled plugin (constants.lua list; docs tier statement not read).

## 8. Failure behaviour
- Kong down or restarting: no doc states what the caller sees: UNCONFIRMED. Expected: connect error or 503 before first byte; a broken stream after first byte that cannot be resumed (inference).
- Retry only before the first token: INFRO vendor blog (2026-11-04): failover works on "upstream failures before the first token". https://infro.io/blog/gateway-down-should-ai-traffic-fail-open-or-fail-closed
- Direct-to-provider bypass: advised by some writers, no named company found that states it uses one: UNCONFIRMED. For: "A break-glass bypass path ... calls the provider directly" (Tian Pan, personal blog, 2026-05-14) https://tianpan.co/blog/2026/05/14/ai-gateway-spof-blast-radius . Against: INFRO says it loses budget, policy, audit; recommends fail closed for spend-bearing or regulated work (URL above). Both are weak sources.
- Caller circuit breaker: no official Kong or AWS statement read: UNCONFIRMED. One secondary source warns a breaker "in front of the only exit converts partial failure into total failure" (LiteLLM default, unchecked) https://praveentn.live/architecture/digs/when-the-model-provider-goes-down
- Incidents: OpenRouter (a hosted gateway, not Kong) failed twice in Feb 2026 from its key-lookup cache, seen as 401s; quoted via a secondary page https://cuihuan.github.io/awesome-ai-gateway/docs/failover-reliability.md (original postmortem not opened). A Kong-specific outage postmortem: UNCONFIRMED (memory issue #13553 above).

## 9. Upgrade and rollback of Kong (DB-less)
- KONG/gateway/upgrade/ : DB-less "Recommended strategy: Rolling upgrade"; "Back up your Kong Gateway configuration before upgrading". No rollback procedure for DB-less on that page: UNCONFIRMED.
- Rollback by redeploying the previous image digest plus its matching config (inference; ECS/K8s mechanics belong to D3).
- Version and support status of OSS 3.9: see P4.

## Gaps (UNCONFIRMED)
Kong topology advice; current K8s doc on long connections; POST /config worker/memory behaviour; DB-less rollout and rollback doc; deck lint; worker_shutdown_timeout; ECS STOPSIGNAL handling; retry of non-idempotent POST; caller behaviour when Kong is down; named user of a bypass; Kong incident postmortem.

## Improvements (suggested by docs; no decision)
Set perRequestTimeoutSeconds explicitly if Service Connect is used; at least two Kong tasks; container stop timeout above the longest stream; readiness on /status/ready with status_listen opened to the prober; validate config in CI.
