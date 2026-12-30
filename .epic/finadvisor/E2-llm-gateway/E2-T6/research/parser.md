# E2-T6 How the SSE reader and the strict-answer parser behave so that bad or incomplete text is never released

## Answer

Release only a whole sentence object that `raw_decode` returned and that passed strict validation
and the key-order check. No proper prefix of an object decodes (probe B, all 167 offsets), so an
incomplete sentence cannot be released. Every other doubt fails closed. Two patterns of
`scripts/spikes/s_l1.py` must NOT be copied: `aiter_lines()` (it cuts a valid `data:` line at
U+2028, U+2029 and U+0085) and `\s` in the header regex (it accepts whitespace that JSON rejects).

### Algorithm

```
SSE  iter_sse_data(byte chunks) -> payload strings
 1  buf += chunk; split with bytes.splitlines (CR, LF, CRLF only); keep the unterminated tail
 2  tail longer than 1 MiB -> INTERRUPT. At EOF the tail is a line too
 3  line = whole_line.decode("utf-8") strict
 4  "data:" line: p = rest minus one leading space; p == "[DONE]" -> stop reading; else yield p
 5  any other line (blank, ":" comment, event:, id:, retry:) is ignored
ADAPTER, per payload
 6  o = json.loads(p); not an object, or choices/delta/content of a wrong type -> INTERRUPT
 7  o has a truthy "error" -> INTERRUPT.  o["usage"] is an object -> keep it, whenever it comes
 8  for the choice with index 0, only while no finish_reason is stored:
 9    delta.refusal non-empty, state not REFUSED/FAILED: nothing released -> emit refusal(POLICY), REFUSED; else FAILED
10    delta.content non-empty -> yield every event of parser.feed(content) before reading on
11    finish_reason not null -> store it
PARSER feed(s) -> list of events; it never raises.  States HEADER ITEM SEP CLOSE END REFUSED FAILED
12  REFUSED or FAILED: return nothing.  buf += s; len(buf) > 65536 -> FAILED
13  HEADER: first char after JSON whitespace exists and is not "{" -> FAILED
14    HEADER_RE.match(buf) fails -> wait   (whitespace is [ \t\n\r]* everywhere, never \s or strip())
15    sufficient false -> emit refusal(INSUFFICIENT_CONTEXT), REFUSED.  true -> ITEM, pos = match end
16  loop: skip [ \t\n\r] from pos; nothing left -> wait
17    ITEM: "]" with no sentence yet -> CLOSE.  Anything else but "{" -> FAILED
18      v, end = decoder.raw_decode(buf, pos)    (object_pairs_hook raises ValueError on a repeated key)
19      JSONDecodeError -> wait.   any other ValueError, or RecursionError -> FAILED
20      strict validate v; then keys of v and of each citation are in model_fields order;
21      text and quotes encode to UTF-8 and hold no NUL; any failure -> FAILED
22      usable = citations whose source has a passage
23      emit delta(text, i, len(usable)), then one citation per usable; i += 1; pos = end; SEP
24    SEP: "," -> ITEM; "]" -> CLOSE; else FAILED
25    CLOSE: "}" -> END; else FAILED            END: any more non-whitespace -> FAILED
TERMINAL (after [DONE] or EOF; INTERRUPT stops reading at once and comes here)
26  httpx.HTTPError before the first content or refusal delta: not terminal, raise to gateway.py (retry)
27  emit usage, once.  INTERRUPT, later httpx.HTTPError, or no finish_reason -> error UPSTREAM_INTERRUPTED
28  else FAILED, or finish_reason not "stop"/"length"            -> error MALFORMED_OUTPUT
29  else REFUSED -> done(refusal);   else "length" -> done(length)
30  else state END -> done(stop);    else error MALFORMED_OUTPUT
```

`HEADER_RE` is `W\{W"sufficient"W:W(true|false)W,W"sentences"W:W\[` with `W = [ \t\n\r]*`.
A `UnicodeDecodeError` from line 3 is an INTERRUPT.

### Event order

`( delta citation{citation_count} )*` or `refusal`, then `usage`, then `done` or `error`.

- `delta` and its `citation` events are built in one step, so nothing comes between them.
- `citation_count` counts only citations whose label maps to a passage of this request.
- `refusal` goes out as soon as it is known. `usage`, `done` and `error` go out at end of stream,
  because the usage chunk comes after the `finish_reason` chunk (the last chunk, `choices: []`).
- `error` is last; no `done` follows. A schema break emits its `error` only after the drain.
- A call that fails for good under the retry rules of `gateway.py`: `error UNAVAILABLE` alone, no
  `usage` (ASSUMPTION).
- No usage chunk (cut stream, error): one `usage` with all four token counts 0 and the headers as
  read (ASSUMPTION; the ticket settles only a missing field and missing headers). Zero tokens means
  "unknown". The upper-bound ledger row is the transport's job (E2-T7 ticket line 43), not this event's.

### How broken JSON in the middle is caught, and the cost

`raw_decode` cannot tell "incomplete" from "never valid": `{"a":tru` and `{"a":xyz` give the same
message and position, and so do other pairs (probe C). So inside an object the parser waits.
A broken sentence 2 then blocks everything after it, because `raw_decode` keeps starting at the same
`pos`; at `finish_reason="stop"` the state is not END and the result is `MALFORMED_OUTPUT`. Between
objects the structure is checked at once (lines 17, 24, 25).

Re-decoding on each delta is quadratic. Measured on Python 3.12.16, arm64 (best of 3, total parse
time of one sentence object per answer):

| content | decode calls | total |
|---|---|---|
| 4,853 chars, plain (1200 tokens x 4 chars, ESTIMATE) | 1,214 | 2.3 ms |
| 4,849 chars, many escapes | 1,213 | 4.3 ms |
| 4,805 chars, many tiny citations | 1,202 | 18.9 ms |
| 12,014 chars, many tiny citations | 1,202 | 46.5 ms |
| 65,588 chars, plain (at the cap) | 1,215 | 16.4 ms |
| 65,555 chars, many tiny citations (at the cap) | 1,214 | 253.7 ms |

With the 1200-token cap this is harmless (under 20 ms of CPU per answer in the realistic worst row).
No `}` gating and no own scanner are needed. The 65,536-char cap bounds it if the provider ignores
`max_completion_tokens`.

### Edge cases

Base answer: two sentences with one usable citation each. `A` = `delta(sentence=0,count=1)`,
`citation(0)`. `B` = the same for sentence 1. `U` = usage with provider numbers, `U0` = zero tokens.
`stop`, `refusal`, `length` = `done(...)`. `MAL` = `error MALFORMED_OUTPUT`. `INT` =
`error UPSTREAM_INTERRUPTED`. `R` = `refusal INSUFFICIENT_CONTEXT`.
In every "sentence 1 is bad" row the finish_reason is `stop` and the usage chunk is present.

| Input | Events | Test `test_parser.py::name[id]` |
|---|---|---|
| content cut in two at every char offset; and one char per delta | A B U stop | `test_split_chunks[content_offsets]` |
| SSE bytes cut inside a line (every byte offset; byte by byte) | A B U stop | `test_split_chunks[sse_mid_line]` |
| cut between CR and LF | A B U stop | `test_split_chunks[sse_mid_crlf]` |
| cut inside a 2-byte and a 4-byte UTF-8 char | A B U stop, text intact | `test_split_chunks[sse_mid_utf8]` |
| literal U+2028, U+2029, U+0085 inside a JSON string | A B U stop, text intact | `test_split_chunks[unicode_line_separators]` |
| all events in one network chunk | A B U stop | `test_split_chunks[many_events_one_chunk]` |
| `: ping`, blank lines, `event:`, `id:` | A B U stop | `test_split_chunks[comments_and_blanks]` |
| `data: [DONE]` then blank line | A B U stop | `test_split_chunks[done_blank_line]` |
| `data: [DONE]\n`, no blank line | A B U stop | `test_split_chunks[done_no_blank_line]` |
| `data: [DONE]` with no newline at all | A B U stop | `test_split_chunks[done_no_newline]` |
| no `[DONE]`, EOF after finish_reason | A B U stop | `test_split_chunks[no_done_marker]` |
| lines after `[DONE]` | ignored: A B U stop | `test_split_chunks[after_done]` |
| `delta: {}` | no event of its own: A B U stop | `test_split_chunks[empty_delta]` |
| `delta.content: null` | same | `test_split_chunks[null_content]` |
| `delta: {"role":"assistant"}` | same | `test_split_chunks[role_only]` |
| unknown chunk keys (`obfuscation`, `usage: null`) | same | `test_split_chunks[extra_chunk_keys]` |
| whitespace and newlines at every JSON position (pretty-printed) | A B U stop | `test_split_chunks[pretty_printed]` |
| usage chunk with `choices: []` | U holds its numbers | `test_usage_event[usage_chunk]` |
| no `cache_write_tokens`, no headers | U: `cache_write_tokens` 0, headers None | `test_usage_event[fields_absent]` |
| no usage chunk, finish `stop` | A B U0 stop | `test_usage_event[no_usage_chunk]` |
| non-digit token header | that field None, no crash | `test_usage_event[bad_header]` |
| 2 usable citations in sentence 0 | delta(count=2), 2 citations | `test_citation_count[two]` |
| one label with no passage | count and citations skip it | `test_citation_count[unknown_label]` |
| every label without a passage | delta(count=0) | `test_citation_count[no_usable_label]` |
| `citations: []` | delta(count=0) | `test_citation_count[empty_list]` |
| chunks fed one by one | A yielded before the first chunk of sentence 1 is fed | `test_citation_count[released_before_next]` |
| `sufficient=false`, `[]` | R U refusal | `test_sufficient_false[empty_list]` |
| `sufficient=false` then sentences | R U refusal, no delta | `test_sufficient_false[with_sentences]` |
| `sufficient=false` then broken text | R U refusal | `test_sufficient_false[then_garbage]` |
| `sufficient=false`, finish `length` | R U refusal | `test_sufficient_false[then_length]` |
| `sufficient=true`, `[]` | U stop, no delta | `test_sufficient_false[true_no_sentences]` |
| `delta.refusal` first | `refusal POLICY` U refusal; its text is in no event | `test_sufficient_false[model_refusal]` |
| `delta.refusal` after sentence 0 | A U MAL | `test_sufficient_false[refusal_after_text]` |
| finish `length` inside sentence 1 | A U length | `test_cut_off[length_mid_sentence]` |
| finish `length` inside the header | U length | `test_cut_off[length_in_header]` |
| finish `length` after the closing brace | A B U length | `test_cut_off[length_after_close]` |
| finish `content_filter` | A U MAL | `test_cut_off[content_filter]` |
| finish `tool_calls` | A U MAL | `test_cut_off[tool_calls]` |
| unknown finish_reason | A U MAL | `test_cut_off[unknown_reason]` |
| EOF or `[DONE]` with no finish_reason | A U0 INT | `test_cut_off[no_finish_reason]` |
| transport error after sentence 0 | A U0 INT | `test_cut_off[transport_error]` |
| transport error after finish_reason, before usage | A B U0 INT | `test_cut_off[error_after_finish]` |
| content after finish_reason (complete document) | ignored: A B U stop | `test_cut_off[content_after_finish]` |
| content after finish `stop` that would close sentence 1 | A U MAL | `test_cut_off[late_completion]` |
| `data:` line not JSON | A U0 INT, nothing later is read | `test_cut_off[data_not_json]` |
| `data:` JSON that is `[]` or `1`; `delta` or `content` of wrong type | A U0 INT | `test_cut_off[bad_chunk_shape]` |
| invalid UTF-8 in a line | A U0 INT | `test_cut_off[invalid_utf8]` |
| `data: {"error":{...}}` | A U0 INT, provider message not copied | `test_cut_off[error_object]` |
| extra top key before `sentences` | U MAL | `test_schema_break_releases_nothing[extra_key_top_first]` |
| extra top key after the array | A B U MAL | `...[extra_key_top_last]` |
| extra key in sentence 1 | A U MAL | `...[extra_key_sentence]` |
| extra key in a citation of sentence 1 | A U MAL | `...[extra_key_citation]` |
| `sentences` before `sufficient` | U MAL | `...[sentences_first]` |
| `citations` before `text`; `quote` before `source` | A U MAL | `...[wrong_order_sentence]`, `...[wrong_order_citation]` |
| `sufficient` is `1`, `"true"`, `null` | U MAL | `...[sufficient_type]` |
| `sentences` not an array; item `null` or string | U MAL; A U MAL | `...[sentences_type]`, `...[item_type]` |
| `text` 1 or null; `citations` null or object; `quote` null | A U MAL | `...[text_type]`, `...[citations_type]`, `...[quote_type]` |
| `source` `"S7"`, `"s1"`, `1` | A U MAL | `...[source_outside_enum]` |
| repeated `sufficient` before `sentences` | U MAL | `...[dup_key_header]` |
| repeated top key after the array | A B U MAL | `...[dup_key_top_tail]` |
| repeated key in sentence 1 / in its citation | A U MAL | `...[dup_key_sentence]`, `...[dup_key_citation]` |
| no `sufficient`; no `sentences` | U MAL | `...[missing_top_key]` |
| sentence without `citations`; citation without `quote` | A U MAL | `...[missing_key]` |
| anything after the last `}` | A B U MAL | `...[trailing_data]` |
| `,]` in the array; missing comma between sentences | A U MAL | `...[bad_separator]` |
| U+00A0 or U+000C between header tokens | U MAL | `...[non_json_whitespace]` |
| plain text | U MAL | `...[plain_text]` |
| code fence | U MAL | `...[code_fence]` |
| sentence 1 invalid JSON after sentence 0 was released | A U MAL | `...[broken_second_sentence]` |
| broken sentence 1, then a good sentence 2 | A U MAL, sentence 2 never out | `...[broken_then_good]` |
| sentence 1 never closes, finish `stop` | A U MAL | `...[unclosed_sentence]` |
| final `}` missing, finish `stop`; empty content | A B U MAL; U MAL | `...[unclosed_document]`, `...[empty_content]` |
| `\ud83d` alone; pair split over two deltas as raw halves | A U MAL | `...[lone_surrogate]`, `...[split_surrogate]` |
| `\u0000` in text or quote | A U MAL | `...[nul_char]` |
| 50,000 nested `[`; 5,000-digit number; `NaN` | A U MAL, no exception | `...[deep_nesting]`, `...[huge_number]`, `...[nan]` |
| one sentence over 65,536 chars | U MAL | `...[over_cap]` |

### Pydantic 2.13.4 (installed version = `backend/poetry.lock`)

- `ConfigDict(strict=True, extra="forbid", frozen=True)` sentence and citation models: a dict with
  nested dicts is accepted; extra and missing keys, `1`/`bytes`/`null` for `str`, `1`/`"true"` for
  `bool`, a tuple for a list, and `"S7"`, `"s1"`, `1` for the `Literal` source are all rejected.
- It does NOT check key order. `model_validate_json` silently keeps the last repeated key and accepts
  `NaN`. So the parser decodes with `json` (with the hook) and then calls `model_validate(dict)`.
- A lone surrogate passes validation and then `model_dump_json()` raises
  `PydanticSerializationError`, so line 21 is needed.
- `frozen=True` blocks assignment (`frozen_instance`) but a list field can still be appended to.
  In strict mode a list is rejected for a tuple field, and a `str` for `UUID` and `date`.
- `Annotated[Delta | ..., Field(discriminator="type")]` with `TypeAdapter`: unknown tag gives
  `union_tag_invalid`, no tag gives `union_tag_not_found`, an instance passes through.
- Freeze names and order in `test_types.py`: compare a literal dict with
  `{m.model_fields["type"].default: list(m.model_fields) for m in typing.get_args(typing.get_args(GatewayEvent)[0])}`
  (declaration order; a subclass lists parent fields first).

## Evidence

Probe scripts and raw output: `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T6/research/probe/`.

`json_probe.out` (Python 3.12.16):
- A: `raw_decode(' {"a":1}')` -> `JSONDecodeError pos=0 'Expecting value'`; `'{"a":1}xyz'` -> `OK ({'a': 1}, 7)`.
  It skips no leading whitespace and checks no trailing data.
- B: `len 167 full: True` / `prefixes that decoded: []`.
- C: `{"a":tru` and `{"a":xyz` both `pos=5 'Expecting value'`.
- D: `{"a":1,"a":2}` -> `{'a': 2}`; `object_pairs_hook` sees every pair, inner objects first.
- E: `[NaN, Infinity, -Infinity]` -> accepted; `[1e400]` -> `[inf]`; 5,000 digits -> plain `ValueError`
  (not `JSONDecodeError`).
- F: `"\ud83d"` decodes to one surrogate char; `.encode("utf-8")` -> `UnicodeEncodeError`; two halves from
  two deltas are not joined into one character (same error).
- G: literal newline or tab in a string -> `'Invalid control character at'`; U+000B, U+000C, U+001C,
  U+0085, U+00A0, U+2028: `json_ws=False re_backslash_s=True str_isspace=True`.
- H: depth 5,000 decodes; 20,000 -> `RecursionError`; `RecursionError is ValueError: False`.

`sse_probe.out` (httpx 0.28.1, same as `backend/poetry.lock`):
- `aiter_lines literal U+2028 in JSON string: ['data: {"c": "a', 'b"}', '']` (same for U+2029, U+0085).
- `aiter_lines invalid utf-8` gives U+FFFD in place of the bad byte, with no error.
- `bytes.splitlines` cuts only at `\n`, `\r`, `\r\n`; the line reader of steps 1-5 gave
  `offsets that differ: [] of 80` and `byte by byte equal: True`.

`pydantic_probe.out` (pydantic 2.13.4, core 2.46.4) and `timing_probe.out`: the facts and the table above.
The httpx and pydantic probes ran with `/Users/keshav/Projects/FinAdvisor/backend/.venv/bin/python -I`
because the worktree had no installed packages.

Design text:
- Ticket lines 55-59: "a decode error mid-stream means \"wait for more\""; "Nothing is emitted from an
  incomplete object"; line 27: "`error` ends the stream; no `done` follows it"; line 61: retry "only
  before the first content token".
- `deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044`: "Handling of
  malformed (not only cut off) JSON is TBD." `#125-verifiers-bound-to-citation-ranges`: "model text that
  failed verification is never emitted."
- `docs/spikes/S-K1.md:64`: "The `llm/v1/chat` stream ends with `data: [DONE]` and no blank line after it."
  The chat routes are now plain D4 services (`decision.md` D11), and `kong/kong.yml.tmpl:18` forces
  `Accept-Encoding:identity` on them.

Provider docs (read 2026-12-30):
- https://developers.openai.com/api/reference/resources/chat/subresources/completions/streaming-events.md :
  `choices` "Can also be empty for the last chunk if you set `stream_options: {\"include_usage\": true}`";
  finish_reason values `stop`, `length`, `content_filter`, `tool_calls`, `function_call`; on an
  interrupted stream "you may not receive the final usage chunk".
- https://developers.openai.com/api/docs/guides/structured-outputs.md : "Structured Outputs emits keys in
  the order they appear in the schema the model receives."
- https://raw.githubusercontent.com/openai/openai-python/main/src/openai/_streaming.py (main, not pinned):
  the SDK handles `[DONE]` and an `error` key inside `data`.
- https://www.postgresql.org/docs/17/datatype-character.html : "the character with code zero (sometimes
  called NUL) cannot be stored."

## For the plan

- `backend/src/llm_gateway/parser.py`: `iter_sse_data(AsyncIterator[bytes]) -> AsyncIterator[str]`,
  `AnswerParser.feed(str) -> list[GatewayEvent]` plus a finish method for lines 27-30, private
  `_Citation` and `_Sentence` strict models, constants `MAX_ANSWER_CHARS = 65536` and
  `MAX_SSE_LINE_BYTES = 1 << 20`. No new dependency.
- `openai_adapter.py`: read `response.aiter_bytes()`, never `aiter_lines()` or `aiter_text()`.
- E2-T7 will read the same lines in `transport.py` for `usage`; it should reuse `iter_sse_data`.
- `backend/tests/llm_gateway/test_parser.py`: drive the adapter with a fake byte stream so reader,
  parser and terminal rules are tested together. `split_surrogate` and `lone_surrogate` need ASCII
  `\ud83d` escapes in the fake chunk (a test str with a raw surrogate cannot be encoded).
- Traps: `feed` must return the events of sentence 0 even when sentence 1 fails in the same call (no
  exception out of it); catch `JSONDecodeError` before `ValueError`; catch `RecursionError`; do not log
  payloads, content or the provider's error message; `int()` on a header needs a guard.
- For E2-T11: a turn can end with `done(stop)` and zero sentences; `usage` can be all zeros.
- The worktree now has an empty `backend/.venv` (made by the first probe run with `poetry run`; ignored
  by `.gitignore:17`). Run `poetry install --with dev` before tests.

## Decisions

All ASSUMPTION unless the ticket is named.
1. Model `delta.refusal` -> `refusal POLICY` + `done(refusal)`; after released text -> `MALFORMED_OUTPUT`.
2. `content_filter`, `tool_calls`, unknown finish_reason -> `MALFORMED_OUTPUT` (no new code).
3. `error` object, bad `data:` line, bad chunk shape, bad UTF-8 -> `UPSTREAM_INTERRUPTED`, no retry.
4. Interruption wins over a schema break already seen; a schema break wins over `length`.
5. `length` keeps `done(length)` also after a complete document (ticket line 58). Text that starts with
   `{` but has a wrong header and ends by `length` gives `done(length)` with no delta.
6. `sufficient=false`: refusal at the header, the rest of the content is not parsed.
7. `sufficient=true` with no sentences is valid: `done(stop)`.
8. One JSON payload per `data:` line (the SDK would join several; OpenAI is assumed to send one).
9. Surrogates and NUL fail the answer; they are not repaired or stripped.
10. Caps 65,536 chars and 1 MiB are module constants, not `Settings` keys (safety limits, not tunables).
11. Missing usage chunk -> `usage` with zeros; a call that fails under the retry rules -> no `usage`.
12. Content after the stored `finish_reason` is not parsed.
13. "First content token" for the retry rule also counts a first `delta.refusal`, so one refusal cannot
    go out twice.

## Unverified

- No OpenAI key: the real stream shape through Kong (order of finish and usage chunks, `delta.refusal`
  with a strict schema and its finish_reason, an `error` object mid-stream, one data line per event)
  comes from docs and stubs only. Live check: E9-T1.
- Whether OpenAI ever splits a surrogate pair over two deltas: unknown. If it does, answers with such
  characters fail closed; the fix would be to join the halves before parsing.
- "One content delta per token" and "4 chars per token" in the timing are ESTIMATE; timing is from one
  arm64 laptop, not Fargate.
- The algorithm itself has not run as code; only the library facts under it were probed. The table is
  what the tests must prove.
