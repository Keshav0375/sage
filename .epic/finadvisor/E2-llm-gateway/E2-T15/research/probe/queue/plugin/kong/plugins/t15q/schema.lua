return {
  name = "t15q",
  fields = {
    { config = { type = "record", fields = {
      { endpoint = { type = "string", required = true } },
      { name = { type = "string", default = "t15q" } },
      { mode = { type = "string", default = "post" } },
      { max_entries = { type = "integer", default = 10000 } },
      { max_batch_size = { type = "integer", default = 1 } },
      { max_coalescing_delay = { type = "number", default = 1 } },
      { max_retry_time = { type = "number", default = 60 } },
      { log_probe = { type = "boolean", default = false } },
    } } },
  },
}
