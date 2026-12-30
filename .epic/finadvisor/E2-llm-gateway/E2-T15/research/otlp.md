# E2-T15 What OTLP HTTP/JSON payload makes Langfuse show one span as a generation with our fields?

Web pages read 2026-12-30. Quotes come through a fetch tool that returns short excerpts; `OIP` =
https://raw.githubusercontent.com/langfuse/langfuse/main/packages/shared/src/server/otel/OtelIngestionProcessor.ts
(`main` branch, not a release tag). `LF-OTEL` = https://langfuse.com/integrations/native/opentelemetry(.md).

## Answer

`POST {LANGFUSE_HOST}/api/public/otel/v1/traces`, headers:

```
Authorization: Basic base64(public_key:secret_key)
Content-Type: application/json
x-langfuse-ingestion-version: 4
```
No gzip. One span per call, `langfuse.observation.type=generation`, only `langfuse.observation.*` attributes, no trace-level attribute.

| Field | Attribute / span field | Value | Kind |
|---|---|---|---|
| traceId, spanId, name, startTimeUnixNano, endTimeUnixNano | span fields | hex, hex, `llm.<route>`, ns strings | required (OTLP) |
| parentSpanId | span field | from `traceparent` | optional (omit without it) |
| observation type | `langfuse.observation.type` | `generation` | required |
| latency | end minus start | no attribute | required |
| model | `langfuse.observation.model.name` | string | optional |
| usage | `langfuse.observation.usage_details` | JSON string `{"input":prompt-cached,"input_cached_tokens":cached,"output":completion}` | optional |
| cost | `langfuse.observation.cost_details` | JSON string `{"input":..,"input_cached_tokens":..,"output":..,"total":..}` USD | optional |
| time to first chunk | `langfuse.observation.completion_start_time` | ISO 8601 `2026-12-30T10:00:00.350Z` | optional |
| level | `langfuse.observation.level` | `ERROR` when status >= 400, else omit | optional |
| status text | `langfuse.observation.status_message` | `HTTP 502` (never the upstream body) | optional |
| HTTP status | `langfuse.observation.metadata.http_status` | string | our metadata |
| prompt_version | `langfuse.observation.metadata.prompt_version` | string | our metadata |
| request_id | `langfuse.observation.metadata.request_id` | string | our metadata |
| route | `langfuse.observation.metadata.route` | string | our metadata |
| hashed tenant | `langfuse.observation.metadata.tenant_hash` | 16 hex | our metadata |

### Example (demo values; valid JSON)

```json
{"resourceSpans":[{
  "resource":{"attributes":[{"key":"service.name","value":{"stringValue":"kong-llm"}}]},
  "scopeSpans":[{
    "scope":{"name":"langfuse-tracer"},
    "spans":[{
      "traceId":"0af7651916cd43dd8448eb211c80319c",
      "spanId":"b7ad6b7169203331",
      "parentSpanId":"00f067aa0ba902b7",
      "name":"llm.answer",
      "kind":3,
      "startTimeUnixNano":"1798624800000000000",
      "endTimeUnixNano":"1798624801200000000",
      "attributes":[
        {"key":"langfuse.observation.type","value":{"stringValue":"generation"}},
        {"key":"langfuse.observation.model.name","value":{"stringValue":"gpt-6.1-terra"}},
        {"key":"langfuse.observation.usage_details","value":{"stringValue":"{\"input\":176,\"input_cached_tokens\":1024,\"output\":200}"}},
        {"key":"langfuse.observation.cost_details","value":{"stringValue":"{\"input\":0.000176,\"input_cached_tokens\":0.0000512,\"output\":0.001,\"total\":0.0012272}"}},
        {"key":"langfuse.observation.completion_start_time","value":{"stringValue":"2026-12-30T10:00:00.350Z"}},
        {"key":"langfuse.observation.metadata.http_status","value":{"stringValue":"200"}},
        {"key":"langfuse.observation.metadata.prompt_version","value":{"stringValue":"demo0123abcd"}},
        {"key":"langfuse.observation.metadata.request_id","value":{"stringValue":"req-demo-1"}},
        {"key":"langfuse.observation.metadata.route","value":{"stringValue":"answer"}},
        {"key":"langfuse.observation.metadata.tenant_hash","value":{"stringValue":"9f86d081884c7d65"}}
      ]
    }]
  }]
}]}
```
`resource`, `scope`, `kind` (3 = CLIENT) are optional. On failure add `"status":{"code":2}`, `level`, `status_message`. A missing value means the whole attribute is absent (and the whole key inside usage/cost).

### Do NOT send
`langfuse.trace.*` (name, tags, metadata, input, output, public), `langfuse.tags`, `user.id`, `langfuse.user.id`, `session.id`, `langfuse.session.id`, `langfuse.internal.as_root`, `langfuse.version/release/environment`, `langfuse.observation.input/output`, `gen_ai.prompt*`, `gen_ai.completion*`, `gen_ai.usage.*`.

## Evidence

### Mapping (LF-OTEL)
- Type: "A recognized `langfuse.observation.type` always wins". `generation` is a listed value.
- Precedence: "These specific attributes always take precedence over the generic OpenTelemetry conventions" (the `langfuse.*` ones over `gen_ai.*`).
- model row: "The name of the generative model used. _Generation only._"; sources `langfuse.observation.model.name`, `gen_ai.request.model`, `gen_ai.response.model`, ...
- usage row: "Token counts for the generation. _Generation only._"; `langfuse.observation.usage_details` (JSON string), `gen_ai.usage.*`.
- cost row: "The calculated cost in USD. _Generation only._"; `langfuse.observation.cost_details` (JSON string).
- prompt row: "The name of a versioned prompt managed in Langfuse. _Generation only._"; `langfuse.observation.prompt.name` (string), `...prompt.version` (integer).
- completionStartTime row: "Timestamp for when the model began generating. _Generation only._"; `langfuse.observation.completion_start_time`, ISO 8601 string.
- level: `DEBUG, DEFAULT, WARNING, ERROR`, default DEFAULT, "Inferred from `span.status.code`" if unset. status: `langfuse.observation.status_message`.
- metadata: "Langfuse only supports filtering on top-level keys within the `metadata` of an event." and "use the `langfuse.observation.metadata` prefix to map them to the top-level `metadata` object". Unmapped attributes go under `metadata.attributes`.
- No Langfuse field for HTTP status, request_id, route or tenant, so metadata.

### Tokens are not double counted
https://langfuse.com/docs/observability/features/token-and-cost-tracking.md
- "each token must be counted in exactly one key."; "If buckets overlap, usage and inferred cost will be counted double."
- "`input` excludes any `input_*` values (such as `input_cached_tokens`)."
- `langfuse.observation.usage_details`: "Stored unchanged; values must already be exclusive." OpenAI's `prompt_tokens` includes cached ("Inclusive counts must be converted into exclusive buckets").
- `total` "is the sum of the buckets, not a bucket itself"; derived when absent, so omit it in usage. Cost keys mirror usage keys; ingested `cost_details` "are unchanged" (not recalculated).
- OIP: the observation usage attribute is parsed as a JSON object and, if present, returned at once (generic `gen_ai.usage.*` skipped). Cost entries: only finite numbers kept (`toNumericEntries`).

### Completion start time
OIP `readCompletionStartTime`: a value starting with `"` is `JSON.parse`d first ("Older SDKs JSON-encode the timestamp"), else read as a date string. So send the plain ISO string.

### prompt_version
- Our value is a hash (arch 13-evaluation-and-llmops.md: "`prompt_version` (hash) is in the answer-cache key, every Langfuse generation"); `types.py:81` `prompt_version: str`.
- Langfuse version is an integer. OIP `extractPromptVersion`: integers and digit-only strings become numbers, anything else `null`. Linking also needs a prompt name, which the `X-FA-*` headers do not carry. So metadata, no `langfuse.observation.prompt.*`.

### Tenant and user
- OIP reads `user.id` / `langfuse.user.id` as the trace user.
- `tracing.py:237-249`: `user_id` goes through `propagate_attributes`, `tenant_id` into observation metadata as the raw id (`tracing.py:239`). No caller of `open_span`/`traced` exists in `backend/src` today, so the api sets no trace name or user yet. `user_hash` = sha256 hex, first 16 (`tracing.py:215`). Use key `tenant_hash` so it is not confused with the api's raw `tenant_id`.

### Trace-level behaviour (OIP)
- `isRootSpan` = `!parentObservationId || attributes[AS_ROOT] === "true"`.
- `if (isRootSpan || hasTraceUpdates || !this.seenTraces.has(traceId))` creates a trace event. `hasTraceUpdates` is true for trace name/input/output/metadata/user/session/public/tags attributes and the trace metadata prefix. A child with none of these yields at most a shallow trace (`id`, `timestamp`, `environment`), so it does not overwrite the api's name, user, tags or metadata.
- A child WITH them updates the trace ("if (hasTraceUpdates && !isRootSpan)").
- LF-OTEL: trace name falls back to "Span name of the root span"; "Langfuse also requires that a root span is sent to our backend to ensure that a trace is created correctly." It also says to propagate trace attributes "to every span in the trace" for filtering; we deliberately do not (they would update the trace). Cost: these generations cannot be filtered by trace user/tags.
- No `traceparent`: the span is a root, so it creates its own trace named `llm.<route>`.
- Parent never received: https://github.com/langfuse/langfuse/issues/12896 (closed): a phantom parent "Shows up as an empty observation in the v4 preview UI"; fixed for SDK app roots only; the API can still return a dangling `parentObservationId`. How our plugin span renders: UNVERIFIED.

### Endpoint, auth, headers
- LF-OTEL: "the trace endpoint is `/api/public/otel/v1/traces`." "Langfuse currently supports OTLP over HTTP with both `HTTP/JSON` and `HTTP/protobuf`." "`gRPC` is not supported yet." Gzip not mentioned.
- "`x-langfuse-ingestion-version: 4` header so that new data appears in real time"; "Without this header, directly ingested OpenTelemetry data can be delayed by up to 10 minutes."
- CHANGE: LF-OTEL and https://langfuse.com/docs/api-and-data-platform/features/public-api now document `Authorization: Bearer sk-lf-...` plus `langfuse-project-id`, and no longer mention Basic.
- Basic still holds: https://cloud.langfuse.com/generated/api/openapi.yml "Authenticate with the API using [Basic Auth]"; https://langfuse.com/changelog/2026-12-09-organization-api-keys-across-projects "Existing project API keys keep working unchanged, with their public key or the project ID."; installed SDK 5.1.0 (`backend/poetry.lock:1345`), `langfuse/_client/span_processor.py:184-195` sends `Basic base64(public:secret)` and `x-langfuse-ingestion-version: 4`.
- Gzip: OTLP "The client MAY gzip the content and in that case MUST include "Content-Encoding: gzip"". The server route gunzips only when that header is present.

### Replies
- https://opentelemetry.io/docs/specs/otlp/: "On success, the server MUST respond with `HTTP 200 OK`." Partial success is also 200 with `partialSuccess` set (`rejectedSpans`, `errorMessage`); "The client MUST NOT retry the request". Bad data is 400, no retry. Retryable: 408, 429, 502, 503, 504; "All other `4xx` or `5xx` response status codes MUST NOT be retried."
- Langfuse route `web/src/pages/api/public/otel/v1/traces/index.ts`: 400 on body read/decompress failure, a separate too-large path, `ForbiddenError` when ingestion is suspended; success returns `result.body ?? {}`; no `partialSuccess` in that file.
- https://langfuse.com/faq/all/api-limits: `/otel` Hobby 1,000 req/min, 429 with `Retry-After`; Cloud payload limit 5MB per request.

### OTLP JSON rules (https://opentelemetry.io/docs/specs/otlp/)
- "The `traceId` and `spanId` byte arrays are represented as case-insensitive hex-encoded strings"
- "Values of enum fields MUST be encoded as integer values."
- "The keys of JSON objects are field names converted to lowerCamelCase."
- "64-bit integer numbers (`int64`, ...) in JSON-encoded payloads are encoded as decimal strings." This covers `*UnixNano` and `intValue`.
- `Content-Type: application/json`.
- https://raw.githubusercontent.com/open-telemetry/opentelemetry-proto/main/examples/trace.json: `"startTimeUnixNano": "1544712660000000000"`, `"kind": 2`.

### 19-digit nanoseconds in Lua
- https://developer.konghq.com/gateway/pdk/reference/kong.request/ `get_start_time()`: "Returns the request start time, in Unix epoch milliseconds." (usable in body_filter and log).
- Never multiply to ns. Keep integer ms (13 digits, exact in a double) and append zeros as text: `string.format("%.0f000000", ms)`.
- `ngx.now()` (lua-nginx-module README): seconds with milliseconds as the decimal part, from nginx's cached time; `ngx.update_time()` refreshes it. So `ms = math.floor(ngx.now()*1000 + 0.5)`.
- ISO string: `os.date("!%Y-%m-%dT%H:%M:%S", math.floor(ms/1000)) .. string.format(".%03dZ", ms % 1000)`.

### Unit
https://langfuse.com/docs/administration/billable-units.md: "`Units` = `Traces` + `Observations` + `Scores` + `Facet results`". One call = one observation; without `traceparent` also one new trace.

## For the plan
- Keep the ticket's Basic auth; the schema has no project id, so Bearer is not possible without a new key.
- Stub checks: path, the three headers, one span per call, type, `input + input_cached_tokens == prompt_tokens`, cost total, parsed JSON strings, trace/parent ids, and none of the "Do NOT send" keys.
- Cached count unknown: `input` = prompt, omit `input_cached_tokens`. Embeddings: `input` only, no `output`, no completion start time. No usage: omit usage and cost.
- Metadata values are plain strings (SDK v5 JSON-encodes them; a raw exporter need not).
- Langfuse counts `input` without cached: the stub test must not expect prompt_tokens in `input`.
- Treat any 2xx as done. Do not log the reply body.

## Decisions
- Basic auth (public:secret), not the newly documented Bearer + project id.
- `prompt_version`, route, request_id, tenant_hash, http_status are observation metadata; no native prompt link; no `user.id`.
- Only `langfuse.*` names, no `gen_ai.*`; no gzip.

## Unverified
All need a real Langfuse account (live run E9-T3):
- that the generation renders with these fields, and that Basic auth with our keys is accepted on Cloud;
- how a span with a never-received parent id renders, and whether the shallow trace event affects a trace the api writes later or earlier;
- the real success body, `partialSuccess`, and the status for bad auth.
Also not checked: how Kong 3.9.5 `kong.tools.queue` retries when the handler returns false (it matters for the "do not retry 4xx" rule); deployed Langfuse Cloud may differ from `main`.
