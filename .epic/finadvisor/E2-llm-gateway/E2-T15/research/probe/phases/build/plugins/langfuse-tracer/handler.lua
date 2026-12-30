-- Probe version of the sketch. Lines tagged PROBE are measurement only; the rest is the proposed code.
local cjson = require("cjson.safe")
local inflate_gzip = require("kong.tools.gzip").inflate_gzip
local get_rand_bytes = require("kong.tools.rand").get_rand_bytes
local to_hex = require("resty.string").to_hex

local TAIL = 4 * 1024             -- `usage` is at the end of every reply
local MAX_GZIP = 8 * 1024 * 1024  -- a gzip body cannot be cut, so keep all of it up to this

local Handler = { PRIORITY = 760, VERSION = "0.1.0" }

local function has(flag) -- PROBE
  return (kong.request.get_header("X-Probe") or ""):find(flag, 1, true) ~= nil -- PROBE
end -- PROBE

local function say(phase, t) -- PROBE
  kong.log.notice("t15p ", phase, " case=", kong.request.get_header("X-Probe-Case") or "-", " ", cjson.encode(t)) -- PROBE
end -- PROBE

local function traceparent(value)
  local trace, parent = (value or ""):match("^00%-([0-9a-f]+)%-([0-9a-f]+)%-[0-9a-f][0-9a-f]$")
  if trace and #trace == 32 and #parent == 16 and trace:find("[^0]") and parent:find("[^0]") then
    return trace, parent
  end
end

function Handler:access(_)
  if has("boom-access") then local t = kong.request.get_header("X-Probe-Secret"); t.x.y = 1 end -- PROBE
  local ctx, xfa = kong.ctx.plugin, {}
  local headers = ngx.req.get_headers(0) -- 0 = all; the PDK call stops at 100 (1000 at most)
  if has("pdkdefault") then headers = kong.request.get_headers() end -- PROBE
  for name, value in pairs(headers) do
    if name:find("^x[-_]fa[-_]") then
      kong.service.request.clear_header(name)
      -- ids only, never free text; a repeated header is a table and is dropped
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
  ctx.trace_id = ctx.trace_id or to_hex(get_rand_bytes(16))
  ctx.span_id = to_hex(get_rand_bytes(8))
  if has("identity") then kong.service.request.set_header("Accept-Encoding", "identity") end -- PROBE
  say("access", { priority = Handler.PRIORITY }) -- PROBE
end

function Handler:header_filter(_) -- PROBE
  say("header_filter", { ran_access = kong.ctx.plugin.call == true, status = kong.response.get_status(), -- PROBE
    upstream_ce = kong.service.response.get_header("Content-Encoding"), -- PROBE
    client_ce = kong.response.get_header("Content-Encoding"), -- PROBE
    client_cl = kong.response.get_header("Content-Length"), -- PROBE
    source = kong.response.get_source() }) -- PROBE
end -- PROBE

-- Read only: an error here would cut the client's reply, so nothing here may raise.
function Handler:body_filter(_)
  local p = ngx.ctx -- PROBE
  p.p_calls = (p.p_calls or 0) + 1; p.p_seen = (p.p_seen or 0) + #ngx.arg[1] -- PROBE
  if ngx.arg[2] then p.p_eof = true end -- PROBE
  if has("boom-bf") then local s = ngx.arg[1]; if s ~= "" then s.a.b = 1 end end -- PROBE
  local ctx = kong.ctx.plugin
  local chunk = ngx.arg[1] -- never assign ngx.arg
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
  -- only the `usage` object is decoded, so no reply text reaches the JSON parser
  for object in body:gmatch('"usage"%s*:%s*(%b{})') do last = object end
  local usage = last and cjson.decode(last)
  return type(usage) == "table" and usage or nil
end

local function num(value)
  return type(value) == "number" and value or nil
end

function Handler:log(_)
  local ctx = kong.ctx.plugin
  local n = ngx.ctx -- PROBE
  local keys = {} -- PROBE
  for k in pairs(ctx) do keys[#keys + 1] = k end -- PROBE
  local ai_ok, ai_prompt = pcall(require("kong.llm.plugin.observability").metrics_get, "llm_prompt_tokens_count") -- PROBE
  say("log_raw", { ctx_keys = #keys, status = kong.response.get_status(), var_status = ngx.var.status, -- PROBE
    source = kong.response.get_source(), upstream_addr = ngx.var.upstream_addr, upstream_status = ngx.var.upstream_status, -- PROBE
    bf_calls = n.p_calls, bf_bytes = n.p_seen, eof = n.p_eof or false, ai_metric = ai_ok and ai_prompt or "err", -- PROBE
    request_time = ngx.var.request_time }) -- PROBE
  -- not a model call (Kong refused before access), or not sampled
  if not ctx.call or not ctx.sampled then return end
  local status = kong.response.get_status()
  -- a chunked body over the cap is refused only after access ran
  if status == 413 and kong.response.get_source() ~= "service" then return end
  ngx.update_time()
  local latency = ngx.now() - ngx.req.start_time()
  collectgarbage("collect") local kb0 = collectgarbage("count") -- PROBE
  local c0 = os.clock() -- PROBE
  local usage = usage_of(ctx) or {}
  local c1 = os.clock() local kb1 = collectgarbage("count") -- PROBE
  if has("full-decode") then -- PROBE
    collectgarbage("collect") local a = collectgarbage("count") -- PROBE
    local body = ctx.gzip and inflate_gzip(ctx.buf) or ctx.buf -- PROBE
    local b = collectgarbage("count") -- PROBE
    local t = cjson.decode(body) -- PROBE
    local c = collectgarbage("count") -- PROBE
    say("mem", { gzip_len = #ctx.buf, plain_len = #body, after_inflate_kb = math.floor(b - a), -- PROBE
      full_decode_extra_kb = math.floor(c - b), rows = t and t.data and #t.data }) -- PROBE
  end -- PROBE
  local details = type(usage.prompt_tokens_details) == "table" and usage.prompt_tokens_details or {}
  local record = {
    status = status,
    request_id = ctx.request_id, prompt_version = ctx.prompt_version, tenant = ctx.tenant,
    trace_id = ctx.trace_id, parent_id = ctx.parent_id, span_id = ctx.span_id,
    prompt_tokens = num(usage.prompt_tokens),
    cached_tokens = num(details.cached_tokens),
    completion_tokens = num(usage.completion_tokens),
    latency_s = latency, ttfc_s = ctx.first_chunk_s,
  }
  say("record", record) -- PROBE (the real plugin enqueues `record`)
  local k = ngx.ctx -- PROBE
  say("timing", { gzip = ctx.gzip or false, buf_len = ctx.buf and #ctx.buf or 0, parse_cpu_ms = (c1 - c0) * 1000, -- PROBE
    parse_kb = math.floor(kb1 - kb0), ttfc_ms = ctx.first_chunk_s and ctx.first_chunk_s * 1000, latency_ms = latency * 1000, -- PROBE
    waiting_ms = k.KONG_WAITING_TIME, receive_ms = k.KONG_RECEIVE_TIME, -- PROBE
    bf_start_ms = k.KONG_BODY_FILTER_START and (k.KONG_BODY_FILTER_START - k.KONG_PROCESSING_START), -- PROBE
    hf_start_ms = k.KONG_HEADER_FILTER_START and (k.KONG_HEADER_FILTER_START - k.KONG_PROCESSING_START), -- PROBE
    start_ms_matches = k.KONG_PROCESSING_START == math.floor(ngx.req.start_time() * 1000) }) -- PROBE
end

return Handler
