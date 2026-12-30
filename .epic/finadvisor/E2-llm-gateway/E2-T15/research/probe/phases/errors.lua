-- What does LuaJIT / cjson put into an error message? S is the "secret" value.
local S = "MARKER_VALUE_77"
local cjson = require("cjson")
local cases = {
  { "index-field", function() local t = S; return t.a.b end },
  { "call-string", function() local t = S; return t() end },
  { "arithmetic", function() local t = S; return t + 1 end },
  { "concat-table", function() return S .. {} end },
  { "compare", function() local t = S; return t < 1 end },
  { "nil-key", function() local t = {}; t[nil] = S end },
  { "format-d", function() return string.format("%d", S) end },
  { "ipairs", function() return ipairs(S) end },
  { "table-concat", function() return table.concat({ {} }) end },
  { "bad-pattern", function() return S:find(S .. "(") end },
  { "ngx-re-bad", function() assert(ngx.re.match("x", S .. "(")) end },
  { "cjson-decode-token", function() return cjson.decode('{"a": ' .. S) end },
  { "cjson-decode-trail", function() return cjson.decode('{"a":1} ' .. S) end },
  { "cjson-decode-str", function() return cjson.decode('{"' .. S .. '\\q":1}') end },
  { "cjson-encode-fn", function() return cjson.encode({ [S] = print }) end },
  { "error-value", function() error(S) end },
  { "assert-msg", function() assert(false, S) end },
  { "set-header-bad", function() local t = { a = S }; t.a.b.c = 1 end },
}
for _, c in ipairs(cases) do
  local ok, err = pcall(c[2])
  err = tostring(err)
  print(c[1], " ok=", tostring(ok), " leaks=", tostring(err:find(S, 1, true) ~= nil), " err=", err)
end
local safe = require("cjson.safe")
local v, err = safe.decode('{"a": ' .. S)
print("cjson.safe -> ", tostring(v), " / ", tostring(err))
local gz = require("kong.tools.gzip").inflate_gzip
print("inflate garbage -> ", tostring(select(2, gz(S))))
print("inflate empty -> ", tostring(gz("")), " ", tostring(select(2, gz(""))))
local rand = require("kong.tools.rand").get_rand_bytes
local to_hex = require("resty.string").to_hex
print("trace id -> ", to_hex(rand(16)), " span id -> ", to_hex(rand(8)))
