# S-K1 items of arch 10.1 that E2-T1 had no row for

- type: spike, epic: E2 (inside E2-T5 and E2-T15), human only: no

Why: arch 10.1 also asks which OSS plugins load without a licence (`key-auth`, `rate-limiting`) and for trace export.
E2-T1 did not test them. OpenAI's own behaviour (accepts the cache fields, compresses streams, writes output in schema
order) is UNVERIFIED: stub only, live run in E9.
What to do: E2-T5 loads `key-auth` and `rate-limiting` in `check_kong.sh`; E2-T15 proves trace export.
