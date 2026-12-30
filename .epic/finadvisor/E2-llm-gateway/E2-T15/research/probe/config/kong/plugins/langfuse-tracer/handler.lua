-- Probe only: logs the type and length of each config value, never the value.
local Probe = { PRIORITY = 1, VERSION = "0.0.0" }

local function describe(v)
  if v == nil then return "nil" end
  if type(v) ~= "string" then return type(v) end
  return "string len=" .. #v
end

function Probe:access(conf)
  kong.log.notice("fa-probe route=", conf.route, " model=", conf.model,
    " host=", describe(conf.langfuse_host), " public=", describe(conf.public_key),
    " secret=", describe(conf.secret_key))
end

return Probe
