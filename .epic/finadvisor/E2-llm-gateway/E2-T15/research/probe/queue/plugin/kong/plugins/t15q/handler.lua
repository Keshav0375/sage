-- Throwaway probe plugin for E2-T15. Not product code.
local Queue = require "kong.tools.queue"
local http = require "resty.http"
local kong = kong
local ngx = ngx

local dropped = 0

local P = { PRIORITY = 10, VERSION = "0.0.1" }

local function send(conf, entries)
  if conf.log_probe then
    kong.log.warn("T15Q-HANDLER-WARN")
    kong.log.err("T15Q-HANDLER-ERR")
  end
  if dropped > 0 then
    kong.log.err("T15Q-DROPCOUNT-FROM-HANDLER count=", dropped)
    dropped = 0
  end
  if conf.mode == "throw" then
    error("boom " .. entries[1]) -- deliberately unsafe: shows what queue.lua prints
  end
  local httpc = http.new()
  httpc:set_timeouts(1000, 5000, 5000)
  local params = { method = "GET" }
  if conf.mode ~= "get" then
    params = {
      method = "POST",
      body = "[" .. table.concat(entries, ",") .. "]",
      headers = { ["Content-Type"] = "application/json", ["Authorization"] = "Basic T15Q-SK-MARKER" },
    }
  end
  local res, err = httpc:request_uri(conf.endpoint, params) -- ssl_verify left unset on purpose
  if not res then
    kong.log.notice("T15Q-SENDFAIL q=", conf.name, " err=", err)
    if conf.mode == "get" then return true end
    return false, "request failed: " .. err
  end
  if res.status >= 300 and conf.mode ~= "get" then
    return false, "status " .. res.status
  end
  kong.log.notice("T15Q-SENT q=", conf.name, " count=", #entries, " status=", res.status)
  return true
end

function P:log(conf)
  local seq = tonumber(kong.request.get_header("x-seq")) or 0
  local entry = '{"seq":' .. seq .. ',"secret":"T15Q-RECORD-SECRET"}'
  if conf.log_probe then
    kong.log.notice("T15Q-LOGPHASE-NOTICE q=", conf.name)
    kong.log.warn("T15Q-LOGPHASE-WARN q=", conf.name)
    kong.log.err("T15Q-LOGPHASE-ERR q=", conf.name)
    ngx.timer.at(0, function()
      kong.log.warn("T15Q-NGXTIMER-WARN q=", conf.name)
      kong.log.err("T15Q-NGXTIMER-ERR q=", conf.name)
    end)
  end
  local qc = {
    name = conf.name,
    log_tag = "t15q",
    max_batch_size = conf.max_batch_size,
    max_coalescing_delay = conf.max_coalescing_delay,
    max_entries = conf.max_entries,
    max_retry_time = conf.max_retry_time,
    initial_retry_delay = 0.01,
    max_retry_delay = 60,
    concurrency_limit = 1,
  }
  local full = Queue.is_full(qc)
  local can = Queue.can_enqueue(qc, entry)
  if full then dropped = dropped + 1 end
  local ok, err = Queue.enqueue(qc, send, conf, entry)
  -- crit so the evidence line shows in every location
  kong.log.crit("T15Q-ENQ q=", conf.name, " seq=", seq, " mode=", ngx.var.kong_proxy_mode,
                " full=", full, " can=", can, " ok=", ok, " err=", err)
end

return P
