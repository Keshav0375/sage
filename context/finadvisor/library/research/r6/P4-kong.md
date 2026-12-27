EVIDENCE P4: Kong OSS and placement. All pages read 2026-12-27 ("Chrome" = Claude in Chrome; others WebFetch/WebSearch small-model extraction; browser_batch refused to this role, single calls worked).

## Versions, support, licence
- Latest OSS release is 3.9.5 - "3.9.5 Latest" - https://github.com/Kong/kong/releases (Chrome). No 3.10+ entry on page 1.
- Official image stops at 3.9.5 - tags "latest", "3.9.5", "3.9"; newest "Last pushed 11 days" ago; no 3.10+ in the part read - https://hub.docker.com/_/kong/tags (Chrome)
- Enterprise supported: "3.17, 3.16, 3.15, 3.14 LTS, 3.10 LTS"; 3.9 is not listed; 3.17 released 2026-12-21 - https://developer.konghq.com/gateway/version-support-policy/ (Chrome). Policy line: "Every minor version is supported for a period of 1 year".
- 3.9 Enterprise EOL: "As of January 2026, Kong Gateway Enterprise 3.9 will enter its End Of Life (EOL) phase"; "The sunset support period will end in January 2027" (blog, 2026-01-20) - https://www.konghq.com/blog/product-releases/kong-gateway-enterprise-3-9-eol . A search summary says Kong's older-versions table gives 2025-12-12 / sunset 2026-12-12 instead: conflict, table NOT verified.
- OSS 3.9 support or EOL statement: UNCONFIRMED (the blog and policy speak of Enterprise only).
- OSS 3.10+: no official Kong statement found. Community thread, question unanswered by maintainers - "When the docker image release is expected in dockerhub for Kong OSS version 3.10.0?" ; user comment "It seems they no longer release the open source version" (2025) - https://github.com/Kong/kong/discussions/14405 (Chrome)
- 3.10+ licence: "Free mode is deprecated and will be removed in a future 3.x version of Kong Gateway Enterprise" (3.10.0.0); without it, running unlicensed behaves like an expired licence - https://developer.konghq.com/gateway/breaking-changes/ . Expired: "All entity configurations become read-only"; in DB-less and KIC restarts break and new nodes cannot start - https://developer.konghq.com/gateway/entities/license/ . So autoscaling unlicensed Enterprise 3.10+ in DB-less is at risk (inference).
- ai-proxy without licence: plugin source (handler.lua, schema.lua) is in the OSS repo at tag 3.9.1 - https://github.com/Kong/kong/tree/3.9.1/kong/plugins/ai-proxy ; docs page states no tier or licence, min 3.6, DB-less listed - https://developer.konghq.com/plugins/ai-proxy/ . No explicit "no licence needed" sentence: UNCONFIRMED in docs, strongly implied by source. Native llm_format is "v3.10+", so not in OSS.
- Repo licence text (Apache-2.0): UNCONFIRMED (not read this pass).

## DB-less, rate limiting, SSE
- Admin API: "the endpoints for CRUD operations on entities are effectively read-only"; config via /config, "doesn't affect other Kong Gateway nodes" - https://developer.konghq.com/gateway/db-less-mode/ (undated)
- "Any plugin that stores information in the database, like rate limiting (cluster mode), doesn't fully function." - https://developer.konghq.com/gateway/deployment-topologies/
- rate-limiting policies: local "Counters are stored in-memory on the node"; cluster (database); redis (shared). Local "diverges when scaling the number of nodes" without consistent hashing - https://developer.konghq.com/plugins/rate-limiting/ . So DB-less + N nodes: local or redis (inference).
- SSE: "Kong buffers responses by default because Nginx `proxy_buffering` is on"; "disable response body buffering on the specific route by setting `response_buffering` to `false`" - https://developer.konghq.com/support/how-can-i-enable-streaming-of-responses-with-text-event-stream-content-types-instead-of-having-the-responses-buffered-and-sent-in-one-large-payload/ (undated)
- ai-proxy config.response_streaming default "allow": see r5b gap-fill. Raise service read_timeout for long streams (search summary of Kong support articles).

## What Kong recommends about topology
- Deployment topologies page covers hybrid / traditional / DB-less only: "Each mode has benefits and limitations, so it is important to consider them carefully when deciding which mode to use" - https://developer.konghq.com/gateway/deployment-topologies/
- Sidecar vs separate service, and separate ingress vs model-egress gateways: no Kong recommendation found: UNCONFIRMED.

## Kubernetes: KIC, Operator, Gateway API
- KIC: newest listed "3.5.x" released "2025-07-04", end of support "2027-12-18"; 3.4.x same end date; supports Gateway "2.8 LTS, 3.x"; K8s up to 1.36 recommended 3.5 LTS; "The above applies to Kong standard software builds only." - https://developer.konghq.com/kubernetes-ingress-controller/support/
- KIC 3.x: Gateway 3.4-3.16 supported, KIC 3.5 supports Gateway API 1.0-1.3 (search summary) - https://developer.konghq.com/kubernetes-ingress-controller/version-compatibility/ . Page internally conflicts on 2.8. OSS-specific support: UNCONFIRMED.
- Kong Operator (formerly Gateway Operator): versions 1.0-2.4; "Kong Operator 2.0.0+ includes Kong Ingress Controller"; 2.4.x supports Gateway API 1.0-1.5 and 1.7 - https://developer.konghq.com/operator/reference/version-compatibility/ . Gateway versions it supports and OSS stance: not stated: UNCONFIRMED.

## Topologies compared (facts where found; rest is engineering inference, marked I)
| topology | independent scaling | provider key isolation | extra hop / latency |
|---|---|---|---|
| sidecar in app task/pod | no, scales with app (I) | weak: same task/pod; separate container env only (I) | localhost, none over network (I) |
| separate Kong service behind LB (ECS or K8s) | yes (I) | key held only by Kong's role (I) | one network hop, figure UNCONFIRMED |
| KIC (Kubernetes) | Kong pods scale apart from app (I) | K8s secret/RBAC (I) | ingress hop; app-to-model egress is a second route (I) |
| Gateway API via Operator | as KIC (I) | as KIC (I) | as KIC (I) |
| separate edge and egress gateways | yes, per gateway (I) | strongest (I) | two Kong passes (I); cost doubles (I) |

- ECS: a separate Kong service on ECS is possible: supported platforms include "AWS ECS", "AWS ECS Fargate" (and EKS, EKS Fargate) - version-support-policy page above (Enterprise list; Kong on ECS needs no Kubernetes).
- Kong Mesh (Envoy sidecars, not Kong Gateway) also runs on ECS Fargate and EC2 - https://docs.konghq.com/mesh/latest/installation/ecs/ (search summary, old page).

## Benchmarks (Kong's own, version 3.17, c5.4xlarge 16 vCPU, HTTPS; page undated) - https://developer.konghq.com/gateway/performance/benchmarks/
- proxy only: 142,846.9 RPS, P99 4.26 ms, P95 2.75 ms. Rate limiting: 123,587.6 RPS, P99 6.33. Rate limit + key auth (100 routes/consumers): 99,791.3 RPS, P99 8.49.
- These are under max load, not an added-hop figure; 3.9 OSS, Fargate ARM and ai-proxy numbers: UNCONFIRMED. At 1-50 QPS Kong throughput is far above need (I).

## Gaps
- Official OSS 3.9 end-of-life and any 3.10+ OSS plan; unlicensed ai-proxy sentence; Kong sidecar/egress guidance; per-hop latency; Apache-2.0 text; older-versions EOL table.
