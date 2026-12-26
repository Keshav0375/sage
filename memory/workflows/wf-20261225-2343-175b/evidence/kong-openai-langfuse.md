# EVIDENCE: Kong 3.9 rate-limiting, OpenAI, Langfuse Cloud. All read 2026-12-25.
"src:" = verbatim from the raw file/page. Lines marked (extract) were read through a page-summarising fetch: re-check wording before quoting.
Key: K = https://github.com/Kong/kong/blob/release/3.9.x/kong | OD = https://developers.openai.com/api/docs

## Confirms: Kong 3.9 OSS rate-limiting
- policy values DB-less: `local`, `redis` (default local) — src: `one_of = { "local", "redis", }` under `if is_dbless()` — K/plugins/rate-limiting/schema.lua
- policy values with DB: `local`, `cluster`, `redis` — src: same file, `else` branch.
- redis is in the OSS repo plugin and allowed DB-less; no licence check appears in schema.lua/handler.lua/policies (absence of code, not a licence statement) — same files.
- redis.* fields: host, port (default 6379), timeout (default 2000 ms), username, password, database (default 0), ssl (false), ssl_verify (false), server_name — src: `local DEFAULT_TIMEOUT = 2000` — K/tools/redis/schema.lua
- redis policy requires host, port, timeout — src: `if_field = "config.policy", if_match = { eq = "redis" }` — schema.lua
- No key-prefix field. Key is fixed: src: `fmt("ratelimit:%s:%s:%s:%s:%s", route_id, service_id, identifier, period_date, period)` — K/plugins/rate-limiting/policies/init.lua
- username: src: "This requires Redis v6.0.0+." — K/tools/redis/schema.lua
- No Redis Cluster/Sentinel in this plugin; only in Advanced, which "includes Redis Sentinel and Redis Cluster support." (extract) — https://developer.konghq.com/plugins/rate-limiting/
- sync_rate: default -1 = synchronous; redis only; else >= 0.02 s — src: "A value of -1 results in synchronous behavior." / "sync_rate must be greater than 0.02, or -1 to disable" — schema.lua
- With sync_rate != -1 usage is served from node-local tables and synced to Redis later, so limits are approximate across nodes — src: "use local cache to reduce the number of redis calls" — policies/init.lua
- fault_tolerant default true = fail OPEN — src: "If `true`, requests will be proxied anyway, effectively disabling the rate-limiting function until the data store is working again. If `false`, then the clients will see `500` errors." — schema.lua
- limit_by: consumer (default), credential, ip, service, header, path — src: `one_of = { "consumer", "credential", "ip", "service", "header", "path" }` — schema.lua
- header: counter identifier is the raw header value; if absent, falls back to client IP — src: `identifier = kong.request.get_header(conf.header_name)` / `return identifier or kong.client.get_forwarded_ip()` — handler.lua. A client-controlled header therefore gives a client-chosen bucket (inference).
- Key also includes route_id and service_id (see key format), so counters are per route/service.
- Fixed calendar window (inference from code): period_date is the start of the calendar second/minute/hour/day/month/year — src: `timetable.sec = 0  stamps.minute = timetable:timestamp() * 1000` — K/tools/timestamp.lua
- Redis increment/expiry is one Lua eval (INCR + EXPIRE) — src: `local result_incr = redis.call("incr", cache_key)` — policies/init.lua
- hide_client_headers: default false; "Optionally hide informative response headers." (also suppresses Retry-After: handler.lua `if not conf.hide_client_headers then`) — schema.lua
- error_code default 429, error_message "API rate limit exceeded" — schema.lua
- Old flat redis_* fields deprecated: src: `removal_in_version = "4.0"` — schema.lua
- Valkey: current support page lists "Valkey: 8" for 3.10 LTS and later; 3.9 is not listed (extract) — https://developer.konghq.com/gateway/third-party-support/

## Kong real client IP behind CDN + load balancer (kong.conf.default, release/3.9.x)
- trusted_ips: src: "Defines trusted IP address blocks that are known to send correct `X-Forwarded-*` headers." sets nginx `set_real_ip_from`; CIDR list — https://github.com/Kong/kong/blob/release/3.9.x/kong.conf.default
- real_ip_header: default `X-Real-IP`; `proxy_protocol` also accepted — same file.
- real_ip_recursive: default `off`; maps to ngx_http_realip_module — same file.
- kong.client.get_forwarded_ip (used by limit_by ip fallback) depends on trusted_ips, real_ip_header, real_ip_recursive — src: "will consider forwarded addresses in cases when a load balancer is in front of Kong" — K/pdk/client.lua
- Plugin page: "configure the trusted_ips Nginx property to include the load balancer IP address." (extract) — https://developer.konghq.com/plugins/rate-limiting/
- Vendor CDN+LB recipe (exact header/recursive values for a two-hop chain): NOT FOUND.

## Limits: OpenAI
- Tiers: Free ($100/month usage limit, allowed geography), Build ($5 total credit purchases, $500/mo), Launch ($100, $5,000/mo), Grow ($500, $200,000/mo); upgrade is automatic on total credit purchases — OD/guides/rate-limits.md
| Tier (RPM / TPM / batch queue) | gpt-6.1-terra | gpt-6-luna | text-embedding-3-small |
|---|---|---|---|
| Free | Not supported | Not supported | 100 RPM, 2,000 RPD, 40,000 TPM, batch - |
| Build | 5,000 / 1,000,000 / 3,000,000 | 5,000 / 2,000,000 / 20,000,000 | 5,000 / 1,000,000 / 20,000,000 |
| Launch | 10,000 / 4,000,000 / 200,000,000 | 10,000 / 10,000,000 / 1,000,000,000 | 10,000 / 5,000,000 / 500,000,000 |
| Grow | 15,000 / 40,000,000 / 15,000,000,000 | 30,000 / 180,000,000 / 15,000,000,000 | 10,000 / 10,000,000 / 4,000,000,000 |
- Table source: OD/models/gpt-6.1-terra.md, gpt-6-luna.md, text-embedding-3-small.md (Terra/Luna RPM+TPM also match the rate-limits page table).
- Cached input counts toward TPM: "Yes. Cached input tokens still count toward tokens-per-minute limits." (extract) — OD/guides/prompt-caching
- Output cap affects limits: "An output limit that's too high can cause rate limit errors." — OD/guides/rate-limits.md. Exact formula for how max_completion_tokens/max_output_tokens is counted: NOT FOUND.
- Scope: "Model rate limits apply to organizations and projects." — OD/guides/rate-limits.md
- Project limits settable per model: "Managing project rate limits requires administrative permissions." (extract) — https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform
- Some model families share a limit: "Some model families have shared rate limits." — rate-limits.md
- Failed requests count: "Unsuccessful requests contribute to per-minute limits." (extract) — https://help.openai.com/en/articles/6891753
- Ramp limit: "once your traffic reaches 1 million input tokens per minute (TPM)... increase it by no more than 50% every 15 minutes" (429 `slow_down`) — rate-limits.md
- Headers: x-ratelimit-{limit,remaining,reset}-{requests,tokens}; x-ratelimit-{limit,remaining,reset}-project-tokens (when a project token limit applies); also retry-after-ms, Retry-After, x-should-retry — rate-limits.md
- SDK retries: Python default 2; "disable SDK retries so the two layers don't multiply attempts" — rate-limits.md

## OpenAI models and prices (USD per 1M tokens) — OD/pricing.md and model pages
- terra standard: input 1.00, cached 0.05, cache write 1.25 (30m) / 2.50 (12h), output 5.00.
- luna standard: input 0.10, cached 0.01, cache write 0.125 / 0.25, output 0.50.
- text-embedding-3-small: 0.02. Its batch price: NOT FOUND ("-" / not listed; model page says Batch supported).
- Batch = Flex = 50%: terra 0.50 / 0.025 / 0.625 / 2.50; luna 0.05 / 0.005 / 0.0625 / 0.25 (input/cached/write/output).
- Fast mode (was Priority, renamed July 30, 2026) = 2x: terra 2.00 / 0.10 / 2.50 / 10.00; luna 0.20 / 0.02 / 0.25 / 1.00.
- Long context: "Prompts with more than 272K input tokens are priced at 2x input and cache rates and 1.5x output for the full request." — model pages
- Data residency: "Regional processing adds a 10% premium where available." — model pages
- Context 1,050,000; max input 922,000; max output 128,000 (both); reasoning.effort default `medium` — model pages
- terra: "Tool calling requires the Responses API." — OD/models/gpt-6.1-terra.md
- luna: "Chat Completions supports function calling only with `reasoning_effort` set to `none`." — OD/models/gpt-6-luna.md

## OpenAI caching, spend, data, SLA, latency
- Min cacheable prefix 1,024 tokens (GPT-5.6 and later) — OD/guides/prompt-caching.md
- Retention: `"30m"` default minimum (write 1.25x) or `"12h"` in Responses API (2.5x); not a deletion deadline; hit not guaranteed — prompt-caching.md
- Budgets: spend alerts are soft ("API traffic continues"); hard limit is opt-in at org, project, API key and returns 429 — "Enforcement is not instantaneous, so recorded spend can slightly exceed the configured amount." — OD/guides/spend-limits.md
- Training: "data sent to the OpenAI API is not used to train or improve OpenAI models (unless you explicitly opt in...)" — OD/guides/your-data.md
- Default retention: abuse monitoring logs "retained for up to 30 days, unless longer retention is required by law..." — your-data.md
- /v1/responses: "30 day Application State retention period by default, or when the `store` parameter is set to `true`" (set store=false to avoid) — your-data.md
- ZDR / Modified Abuse Monitoring: "subject to prior approval by OpenAI and acceptance of additional requirements" — your-data.md. chat/completions, responses, embeddings are ZDR eligible; files, batches are not.
- Residency: chosen at project creation by eligible orgs; regional hosts (eu./us./au./in./jp.api.openai.com); terra supports US and EU only; luna also lists AU/IN/JP for chat completions; embeddings supports EU — your-data.md
- SLA: Scale Tier "offers a 99.9% uptime SLA" but Enterprise only and models "released before GPT-5.6" (extract) — https://openai.com/api-scale-tier/ . Pay-as-you-go Standard uptime SLA for these models: NOT FOUND.
- Status page: APIs "99.92% uptime" Sep-Dec 2026 (measured, not contractual) (extract) — https://status.openai.com/
- Latency advice: stream and measure TTFT and p95; fewer output tokens; lower reasoning effort; stable prefix first; parallelize; fewer requests — OD/guides/latency-optimization.md
- Published tokens/sec for terra/luna: NOT FOUND.

## Langfuse Cloud — https://langfuse.com/pricing (extract)
- Hobby free: 50k units/mo, 30 days data access, no overage.
- Core $29/mo: 100k units, 90 days access. Pro $199/mo: 100k units, 3 years. Enterprise $2,499/mo: 100k units, 3 years. Teams add-on $300/mo on Pro (SSO, fine-grained RBAC).
- Overage per 100k units, graduated (Core/Pro/Enterprise): 100k-1M $8.00; 1M-10M $7.00; 10M-50M $6.50; 50M+ $6.00.
- Unit: "Units = Traces + Observations + Scores + Facet results" — https://langfuse.com/docs/administration/billable-units
- SOC2/ISO 27001: listed for Pro and Enterprise, not Hobby/Core; "SOC 2 Type II report is available upon request for customers on the Pro, Team, or Enterprise plans." — https://langfuse.com/security/soc2
- DPA (GDPR): listed on all plans including Hobby — pricing page.
- API limits per organization, fixed windows, 429 + Retry-After — https://langfuse.com/faq/all/api-limits
| req | Hobby | Core | Pro/Ent |
|---|---|---|---|
| ingestion + otel /min | 1,000 | 4,000 | 20,000 |
| general API /min | 30 | 100 | 1,000 |
| datasets /min | 100 | 200 | 1,000 |
| metrics v2 | 100/day | 200/hour | 1,000/hour |
| deletions /day | 50 | 200 | 1,000 |
- Prompt GET: "No limit" — api-limits page.
- Python SDK sampling: `Langfuse(sample_rate=0.5)` or `LANGFUSE_SAMPLE_RATE`, 0-1, default 1; per trace: "all observations and scores within that trace will be sampled as well." — https://langfuse.com/docs/observability/features/sampling

## Changes
- OpenAI moved from five paid tiers to three (Build/Launch/Grow); Priority renamed Fast mode (July 30, 2026); Scale Tier superseded by Reserved Tier for GPT-5.6+.
- Kong flat redis_* config removed in 4.0.

## Improvements (suggested by docs)
- Kong: policy=redis, nested redis.*, restrict trusted_ips to LB/CDN CIDRs, never limit_by a client-settable header, decide fail-open vs fail-closed for fault_tolerant.
- OpenAI: use Responses API with store=false, set project hard spend limit plus alerts, size TPM on uncached + cached input, retry in one layer only.

## NOT FOUND
1. Vendor CDN+LB recipe for Kong real_ip_header/real_ip_recursive values.
2. Official statement of Valkey (or Redis version) support for Kong 3.9.
3. Exact rule for how max_completion_tokens / max_output_tokens counts toward TPM.
4. Whether project rate limits are capped by organization limits (not stated).
5. Batch price for text-embedding-3-small.
6. Uptime SLA for pay-as-you-go Standard processing on these models.
7. Published tokens-per-second for gpt-6.1-terra / gpt-6-luna.
