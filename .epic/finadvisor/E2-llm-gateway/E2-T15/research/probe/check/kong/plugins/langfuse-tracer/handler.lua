-- research-check merge: phases-usage.md sketch + queue-export.md code + changes 1 and 2 + otlp.md payload
local cjson = require("cjson.safe")
local inflate_gzip = require("kong.tools.gzip").inflate_gzip
local get_rand_bytes = require("kong.tools.rand").get_rand_bytes
local to_hex = require("resty.string").to_hex
local Queue = require("kong.tools.queue")
local http = require("resty.http")

local TAIL = 4 * 1024
local MAX_GZIP = 8 * 1024 * 1024
local QUEUE = { name = "langfuse-tracer", log_tag = "langfuse-tracer",
  max_batch_size = 200, max_coalescing_delay = 1, max_entries = 10000,
  max_retry_time = 60, initial_retry_delay = 0.01, max_retry_delay = 60, concurrency_limit = 1 }
local dropped = 0

local Handler = { PRIORITY = 760, VERSION = "0.1.0" }

local function traceparent(value)
  local trace, parent = (value or ""):match("^00%-([0-9a-f]+)%-([0-9a-f]+)%-[0-9a-f][0-9a-f]$")
  if trace and #trace == 32 and #parent == 16 and trace:find("[^0]") and parent:find("[^0]") then
    return trace, parent
  end
end

function Handler:access(_)
  local ctx, xfa = kong.ctx.plugin, {}
  local headers = ngx.req.get_headers(0)
  for name, value in pairs(headers) do
    if name:find("^x[-_]fa[-_]") then
      kong.service.request.clear_header(name)
      if type(value) == "string" and #value <= 128 and value:find("^[%w._:-]+$") then
        xfa[name] = value
      end
    end
  end
  ctx.call = true
  ctx.sampled = xfa["x-fa-trace-sample"] ~= "0"
  ctx.request_id = xfa["x-fa-request-id"]
  ctx.prompt_version = xfa["x-fa-prompt-version"]
  ctx.tenant = xfa["x-fa-tenant-hash"]
  ctx.trace_id, ctx.parent_id = traceparent(kong.request.get_header("traceparent"))
end

function Handler:body_filter(_)
  local ctx = kong.ctx.plugin
  local chunk = ngx.arg[1]
  if not ctx.call or ctx.overflow or chunk == "" then return end
  if not ctx.first_chunk_s then
    ngx.update_time()
    ctx.first_chunk_s = ngx.now() - ngx.req.start_time()
    ctx.gzip = kong.response.get_header("Content-Encoding") == "gzip"
  end
  local buf = (ctx.buf or "") .. chunk
  if not ctx.gzip then
    buf = buf:sub(-TAIL)
  elseif #buf > MAX_GZIP then
    ctx.overflow, buf = true, nil
  end
  ctx.buf = buf
end

local function usage_of(ctx)
  local body = ctx.buf
  if body and ctx.gzip then body = inflate_gzip(body) end
  if not body then return end
  local last
  for object in body:gmatch('"usage"%s*:%s*(%b{})') do last = object end
  local usage = last and cjson.decode(last)
  return type(usage) == "table" and usage or nil
end

local function num(value)
  return type(value) == "number" and value or nil
end

local function post(conf, entries)
  local httpc = http.new()
  httpc:set_timeouts(1000, 5000, 5000)
  local res, err = httpc:request_uri(conf.langfuse_host .. "/api/public/otel/v1/traces", {
    method = "POST", ssl_verify = true,
    body = '{"resourceSpans":[{"scopeSpans":[{"scope":{"name":"langfuse-tracer"},"spans":[' .. table.concat(entries, ",") .. ']}]}]}',
    headers = { ["Content-Type"] = "application/json", ["x-langfuse-ingestion-version"] = "4",
      Authorization = "Basic " .. ngx.encode_base64(conf.public_key .. ":" .. conf.secret_key) } })
  if not res then
    if err:find("couldn't parse", 1, true) then err = "bad response" end
    return false, "export failed: " .. err
  end
  local s = res.status
  if s >= 400 and s < 500 and s ~= 408 and s ~= 429 then
    kong.log.err("langfuse_drop reason=status_", s, " count=", #entries)
    return true
  end
  if s >= 300 then return false, "export failed: status " .. s end
  return true
end

local function send(conf, entries)
  if dropped > 0 then
    kong.log.err("langfuse_drop reason=queue_full count=", dropped)
    dropped = 0
  end
  local called, ok, err = pcall(post, conf, entries)
  if not called then return false, "export failed: internal error" end
  return ok, err
end

local function attr(t, k, v)
  if v ~= nil then t[#t + 1] = { key = k, value = { stringValue = tostring(v) } } end
end

function Handler:log(conf)
  local ctx = kong.ctx.plugin
  if not ctx.call or not ctx.sampled then return end
  local status = kong.response.get_status()
  if status == 413 and kong.response.get_source() ~= "service" then return end
  if not (conf.langfuse_host and conf.public_key and conf.secret_key) then return end
  ngx.update_time()
  local end_ms = math.floor(ngx.now() * 1000 + 0.5)
  local start_ms = math.floor(ngx.req.start_time() * 1000 + 0.5)
  local usage = usage_of(ctx) or {}
  local details = type(usage.prompt_tokens_details) == "table" and usage.prompt_tokens_details or {}
  local prompt, cached, completion = num(usage.prompt_tokens), num(details.cached_tokens), num(usage.completion_tokens)
  -- change 1: ids made here
  local trace_id = ctx.trace_id or to_hex(get_rand_bytes(16))
  local span_id = to_hex(get_rand_bytes(8))
  local a = {}
  attr(a, "langfuse.observation.type", "generation")
  attr(a, "langfuse.observation.model.name", conf.model)
  if prompt then
    local c = cached or 0
    attr(a, "langfuse.observation.usage_details", cjson.encode({ input = prompt - c, input_cached_tokens = cached, output = completion }))
    local cost = { input = (prompt - c) * conf.price_in / 1e6, input_cached_tokens = c * conf.price_cached_in / 1e6,
      output = (completion or 0) * conf.price_out / 1e6 }
    cost.total = cost.input + cost.input_cached_tokens + cost.output
    attr(a, "langfuse.observation.cost_details", cjson.encode(cost))
  end
  attr(a, "langfuse.observation.metadata.http_status", status)
  attr(a, "langfuse.observation.metadata.request_id", ctx.request_id)
  attr(a, "langfuse.observation.metadata.prompt_version", ctx.prompt_version)
  attr(a, "langfuse.observation.metadata.tenant_hash", ctx.tenant)
  attr(a, "langfuse.observation.metadata.route", conf.route)
  local entry = cjson.encode({ traceId = trace_id, spanId = span_id, parentSpanId = ctx.parent_id,
    name = "llm." .. conf.route, kind = 3,
    startTimeUnixNano = string.format("%.0f000000", start_ms), endTimeUnixNano = string.format("%.0f000000", end_ms),
    attributes = a })
  if Queue.is_full(QUEUE) then dropped = dropped + 1 end
  local ok, err = Queue.enqueue(QUEUE, send, conf, entry)
  if not ok then kong.log.err("langfuse_drop reason=enqueue_failed: ", err) end
end

return Handler
