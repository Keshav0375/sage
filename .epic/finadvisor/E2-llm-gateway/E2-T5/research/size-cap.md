# E2-T5 Which request body size cap works on all five /llm routes of Kong 3.9.5 (DB-less), and at what value?

## Answer
Set `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m` in `kong/Dockerfile` (1,048,576 bytes, inclusive). Over it:
**413**, upstream not called, on all five routes, with Content-Length, chunked, `Expect: 100-continue`,
and over HTTP/2. Measured on kong:3.9.5 against the spike stub. Keep `max_request_body_size: 1048576` on
the embeddings `ai-proxy`: it is not the cap, but it lets `ai-proxy` read a chunked body nginx put on disk.
A full 64-chunk batch is about 50-183 KB, so it passes (ASSUMPTION: chunk text averages under 32 bytes per token).

## Evidence
Image `kong@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683`. Source paths are under
`/usr/local/share/lua/5.1/kong/`; copies, scripts and raw output are in `research/probe/size-cap/`
(`src/`, `run.sh`, `client.py`, `run.out`, `measure.py`, `measure.out`).

### Source (3.9.5)
- nginx option. `templates/kong_defaults.lua:90-91`: `nginx_http_client_max_body_size = 0` (off),
  `nginx_http_client_body_buffer_size = 8k`. `templates/nginx_kong.lua:42` injects `nginx_http_directives`;
  `:100` `error_page 400 404 405 408 411 412 413 414 417 /kong_error_handler;`; `error_handlers.lua:20`
  `[413] = "Payload too large"`. nginx docs: "If the size in a request exceeds the configured value, the 413
  (Request Entity Too Large) error is returned to the client." (https://nginx.org/en/docs/http/ngx_http_core_module.html#client_max_body_size)
- Plugin. `plugins/request-size-limiting/handler.lua:11` `PRIORITY = 951`; `:34-37` over the limit gives
  **417** when `Expect: 100-continue`, else 413; `:46-47` with Content-Length only the header is compared;
  `:49` `if conf.require_content_length and headers["Transfer-Encoding"] ~= "chunked"` (so that flag does
  NOT refuse chunked bodies); `:53-61` no Content-Length: reads the whole body, then `#data` or the temp
  file size. `schema.lua:15-17`: `allowed_payload_size` (default 128), `size_unit` (`bytes` allowed),
  `require_content_length` (default false).
- ai-proxy reading. `llm/plugin/shared-filters/parse-request.lua:41`
  `kong.request.get_body(content_type, nil, conf.max_request_body_size)`; `pdk/request.lua:719-737`: a body
  in the buffer is returned whatever its size; a body on disk is read from the file when its size is
  `<= max_allowed_file_size`, else `nil, "request body file too big"`.
- `templates/nginx_kong.lua:286-293`: `location @unbuffered_response` (used by `response_buffering: false`)
  keeps `proxy_request_buffering on` and does not get the `nginx_location_*` directives of `location /` (`:186`).

### Measured (`run.out`; cap = 1,048,576; same result on answer, degrade, aux, offline, embeddings)
Format: status / upstream calls. Routes had key-auth, rate-limiting and `response_buffering: false`.

| case | nginx http cap (chosen) | request-size-limiting |
|---|---|---|
| 200 B, Content-Length and chunked | 200/1 | 200/1 |
| exactly cap, Content-Length and chunked (64 KiB and 64 B chunks) | 200/1, stub got 1048576 B | same |
| cap+1 and 5,000,000 B, Content-Length | 413/0 | 413/0 |
| cap+1 and 5,000,000 B, chunked | 413/0 | 413/0 |
| cap+1 with `Expect: 100-continue` | 413/0 | **417**/0 |
| cap+1, no apikey | 413/0 (before auth) | 401/0 (after auth) |
| h2c listener, cap+1 with and without Content-Length | 413/0 | 413/0 |
| embeddings, another model, exactly cap (CL; chunked 64 B and 16 B) | 400/0 | 400/0 |
| chat stream at cap, first to last `data:` (stub gap 0.5 s) | 1.50-1.52 s | 1.50-1.52 s |
| error body | `{"message":"Payload too large",...}` | `{"message":"Request size limit exceeded",...}` |

- h2c, nginx cap, with Content-Length: the 413 body is nginx's HTML page, not JSON. Assert the status only.
- Variants: `KONG_NGINX_PROXY_CLIENT_MAX_BODY_SIZE=1m` (server block) behaves like the chosen one.
  **`KONG_NGINX_LOCATION_CLIENT_MAX_BODY_SIZE=1m` is not a cap**: chunked cap+1 and 5,000,000 B reached
  the stub with 200 on all five routes (Content-Length was refused). Never use it.

### Options compared
| | nginx cap | plugin |
|---|---|---|
| small body cost (source; latency not measured) | a size compare in nginx, no Lua, no extra read | Lua access handler; header compare with CL, full body read without |
| chunked oversize | stops once the decoded size passes the cap | writes the whole body to disk first, no upper bound (nginx cap stays 0) |
| streaming, `client_body_buffer_size` | unchanged | unchanged |
| covers | every proxy route, also ones added later | the routes it is put on |

`client_body_buffer_size` stays `1m` in both (rendered `nginx-kong.conf:31`; the cap renders at `:32`).

### Full embeddings batch
Inputs of the number:
- 64 inputs: `backend/src/config.py:150` `embed_batch_size ... default=64, ge=1, le=1000`.
- at most 512 tokens each: `deep-dive/05-data-model-and-storage.md:36` and `:89`; `E4-T2` ticket `:24`, `:40`
  (`CHUNK_MAX_TOKENS`). **No chunker exists yet**, and `content text NOT NULL`, `context_prefix text` have
  no length limit (`backend/migrations/versions/0002_v3_schema.py:107-108`).
- body is exactly `model`, `input`, `dimensions`: `E2-T8` ticket `:24`; `text-embedding-3-small`, 1024: `:38`.
- encoding: `KongTransport` uses httpx (`E2-T6` ticket `:31`), 0.28.1 (`backend/poetry.lock:1322-1323`), which
  sends raw UTF-8 (measured: `é` goes as `\xc3\xa9`, not `\u00e9`).
- upstream: "Limit each input to 8,192 tokens and the sum across all inputs to 300,000 tokens per request."
  (https://developers.openai.com/api/reference/resources/embeddings/methods/create, read 2026-12-30).
  64 x 512 = 32,768 tokens, well inside.

`measure.out` (cl100k_base, tiktoken 0.14.0, 64 x 512 tokens; samples are repeated sentences, not the corpus):

| text | bytes/token | body, httpx | body if a client escaped non-ASCII |
|---|---|---|---|
| English regulation | 5.55 | 182,078 | 182,078 |
| German / French | 3.59 / 4.19 | 117,822 / 137,534 | 123,966 / 156,990 |
| Greek / Bulgarian | 2.09 / 3.83 | 68,734 / 125,822 | 196,222 / **358,270** |
| Chinese / emoji | 2.68 / 1.50 | 88,190 / 49,406 | 176,126 / 147,710 |
| control chars / quotes and backslashes | 1.00 / 2.00 | 196,862 / 131,326 | same |
| **runs of spaces** | 128 | **4,194,558** | same |
| runs of `-` / newlines | 64 / 32 | 2,097,406 / 2,097,406 | same |

- Normal: about 118-183 KB (under 18% of the cap). Worst natural text, escaped: 358 KB. With an A3
  `context_prefix` that doubles each input, about 364 KB English (ASSUMPTION: the prefix has no stated limit).
- 1,048,576 needs an average above **32 bytes per token** to be passed. Only long runs of whitespace or
  punctuation do that (longest cl100k token: 128 bytes). **ASSUMPTION**: the chunker's text is ordinary
  prose. If it is not, the batch gets 413. A guarantee from the token limit alone would need about 4.2 MB;
  not recommended, fix the chunker (collapse runs of whitespace).

### Interplay with ai-proxy preserve
- Under the cap no size breaks embeddings or skips the model check: a Content-Length body up to 1m stays in
  the 1m buffer; a chunked body that spills to disk (run.out: "buffered to a temporary file") is read from
  the file because its size is <= `max_request_body_size`. Measured at the boundary (rows above); the rest
  follows from `pdk/request.lua:719-737`.
- The rule that keeps this true: **cap <= `max_request_body_size`**. Raise the cap alone and a chunked body
  on disk becomes unreadable again (check skipped); the plugin's default is 8 KiB (S-K1 row 21).
- Not size-related, read in source, NOT run (for the owner of route config): a body whose `Content-Type` is
  not JSON, or that is not valid JSON, is not parsed (`parse-request.lua:39-49` "fall through"), and
  `preserve` skips validation (`normalize-request.lua:85-92`), so the model check does not happen at any size.

## For the plan
`kong/Dockerfile`:
```
ENV KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m \
    KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m
```
`kong/kong.yml.tmpl`: keep `max_request_body_size: 1048576` on the `/llm/embeddings` `ai-proxy`. No plugin block.
Do not set either value again in compose. Do not add `http2` to `KONG_PROXY_LISTEN` (not needed; the ticket's
`0.0.0.0:8000` is HTTP/1.1 only, unlike the default at `kong_defaults.lua:27`).

`tests/kong/test_render.py::test_body_size` should read: the rendered config has one `ai-proxy`
(`/llm/embeddings`) with `max_request_body_size` 1048576; `kong/Dockerfile` sets
`KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m` and `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m`; `1m` in bytes is
<= `max_request_body_size`; no compose file sets a `KONG_NGINX_*CLIENT_MAX_BODY_SIZE`.

`tests/kong/check_kong.sh http` (offline route enabled, so all five; bodies are valid JSON padded to the exact
size, chat with `model`, embeddings with `text-embedding-3-small`; clear the stub log before each):
1. just under: 1,048,576 B with Content-Length -> 200, stub got 1 request of 1048576 bytes.
2. just over: 1,048,577 B with Content-Length -> 413, stub count 0.
3. over, no Content-Length: same body with `-H 'Transfer-Encoding: chunked'` -> 413, stub count 0. This is
   the case that catches the `LOCATION` variant.
4. embeddings only: 1,048,576 B chunked with `"model":"text-embedding-3-large"` -> 400, stub count 0.

Use `curl --data-binary @file` (not `-d`, which strips newlines). Run the `?probe=secret123` log check with
a small body (see Unverified).

Traps:
- `request-size-limiting` answers 417 to curl's large bodies (curl adds `Expect: 100-continue`), and
  `require_content_length` does not stop chunked.
- An unauthenticated oversize request gets 413, not 401. Do not write the 401 test with a big body.
- `EMBED_BATCH_SIZE` may be set up to 1000, but at 5.55 B/token more than about 360 chunks passes 1 MiB
  (and more than 585 passes OpenAI's 300,000 tokens). 64 is safe. For E2-T8.
- E5-T10's contextual prefix may send a whole document to `/llm/aux`; over 1 MiB it gets 413 (ASSUMPTION:
  the ticket does not say what it sends). Chat and rerank bodies are far below (30 x 512 tokens, about 85 KB).

## Decisions
1. Cap = nginx `client_max_body_size` at the http level, not `request-size-limiting`: one env line, all
   routes, 413 in every case tried, refuses before reading an unlimited chunked body; no 417.
2. Value 1,048,576 (`1m`): arch 06:106 (ASSUMPTION there), equal to the buffer and to
   `max_request_body_size`, and about 5 times the largest natural-text batch measured.
3. `response_buffering: false` and the buffer size are unchanged.

## Unverified
- Not run on the repo's `kong/` image (it does not exist yet); the probe used plain kong:3.9.5 with a probe
  config and the same three settings. The curl form of the check cases is to prove in build (the probe sent
  HTTP/1.1 from a raw socket).
- What httpx raises or returns when Kong answers 413 before the body is fully sent.
- nginx error lines for a refused body normally include the request line, so a query string could reach the
  log on a 413 (the probe cut that part of the line; not checked).
- OpenAI's own handling of these bodies: no live call. Token counts are from cl100k_base on made-up samples.
- The non-JSON `Content-Type` path above.
