return {
  name = "langfuse-tracer",
  fields = {
    { config = { type = "record", fields = { { route = { type = "string", default = "probe" } } } } },
  },
}
