# E2-T11 SQL, Valkey and cancel-race claims, measured

Run 2026-12-30 in a copy: `R=/private/tmp/claude-501/s/498598513722/scratchpad/probe-data.jYmE1Q` (backend/, kong/, docker-compose.yml, Makefile; no `.env`). Install from the unchanged lock, `POETRY_VIRTUALENVS_IN_PROJECT=true`, Python 3.12.16. Containers `e2t11-probe-pg` (pgvector/pgvector:0.8.5-pg17) and `e2t11-probe-valkey` (valkey 8.1.13 by the compose digest) on 127.0.0.1. `$R/env.sh` sets `DB_HOST=127.0.0.1 DB_PORT=33364 DB_USER=<throwaway admin> REQUIRE_SERVICES=1 VALKEY_URL=redis://127.0.0.1:33365/0` (ports are gone now). Worktree base: c6484e5.

Baseline before any change: `tests/integration/test_retrieval_sql.py tests/unit/test_retrieval_static.py tests/unit/test_passage_schema.py` `20 passed`; `tests/llm_gateway` `199 passed, 1 failed` because my copy lacked `kong/Dockerfile`; after copying `kong/`, `200 passed`.

## 1. T1: seq 0 insert, conversation insert, rollback, concurrency
answer: CONFIRMED. A repeat returns no row, an unknown conversation_id plus rollback leaves no seq 0 row, and a concurrent second insert waits on the first transaction, then returns no row and reads the first row. If the first rolls back, the second inserts.
evidence: `. $R/env.sh; cd $R/backend; .venv/bin/pytest -q -s -p no:cacheprovider tests/integration/test_probe_sql.py` (`8 passed`)
```
who: ('fa_app', False, False)            # current_user, rolsuper, rolbypassrls
first insert RETURNING: [(UUID('a64f24e0-13aa-4c48-b914-27643b794b66'),)]
repeat RETURNING: []
repeat SELECT: [('hash-1', {'status': 'running'})]
insert RETURNING: [(UUID('66c2f307-869b-4473-bb72-9199ca72eb74'),)]
unknown conversation SELECT 1: []
seq0 rows after rollback (admin): 0
seq0 rows as fa_app: []
[commit] first=[(UUID('71896e0a-...'),)] second.done()=False B={'state': 'active', 'wait_event_type': 'Lock', 'wait_event': 'transactionid'}
[commit] second RETURNING after A commit: []
[commit] B SELECT: [('hash-1', {'status': 'running'})]
[rollback] first=[(UUID('150f538d-...'),)] second.done()=False B={'state': 'active', 'wait_event_type': 'Lock', 'wait_event': 'transactionid'}
[rollback] second RETURNING after A rollback: [(UUID('150f538d-...'),)]
[rollback] B SELECT: [('hash-2', {'status': 'running'})]
```

SQL that ran (also used by item 2):
```python
T1_SEQ0 = """INSERT INTO turn_events (tenant_id, turn_id, seq, user_id, event, data, request_hash, expires_at)
VALUES (:t, :turn, 0, :u, 'turn', CAST(:data AS jsonb), :h, now() + make_interval(secs => :ttl))
ON CONFLICT (tenant_id, turn_id, seq) DO NOTHING RETURNING turn_id"""
T1_EXISTING = "SELECT request_hash, data FROM turn_events WHERE tenant_id = :t AND turn_id = :turn AND seq = 0"
T1_HAS_CONV = "SELECT 1 FROM conversations WHERE tenant_id = :t AND id = :c"
T1_NEW_CONV = "INSERT INTO conversations (tenant_id, id, user_id) VALUES (:t, :c, :u)"
T4_MESSAGE = """INSERT INTO messages (tenant_id, id, conversation_id, turn_id, role, content, status,
  model, prompt_version, citations, retrieval_chunk_ids, retrieval_degraded)
VALUES (:t, :id, :c, :turn, :role, :content, :status, :model, :pv, CAST(:citations AS jsonb),
  CAST(:chunks AS uuid[]), :degraded)"""
T4_PATCH = """UPDATE turn_events SET data = data || CAST(:patch AS jsonb)
WHERE tenant_id = :t AND turn_id = :turn AND seq = 0"""
T4_OUTBOX = """INSERT INTO outbox (tenant_id, id, aggregate_id, aggregate_seq, event_type, schema_version, payload)
VALUES (:t, :id, :turn, 1, 'turn.completed', 1, CAST(:payload AS jsonb))"""
```

## 2. T4: two messages, seq 0 patch, one outbox row
answer: CONFIRMED. All four writes affect 1 row each as fa_app for assistant status complete, refused, interrupted and failed, with model NULL, content `''`, citations jsonb and one turn_id on both rows. No migration was needed (head 0008).
evidence: same run (rowcounts and read-back)
```
[complete] rowcounts user,assistant,patch,outbox=[1, 1, 1, 1]
[complete] messages: [('user', 'complete', None, 'q', None), ('assistant', 'complete', None, '', [{'quote': 'x', 'chunk_id': 'aaf15829-...'}])]
[complete] seq0 data: {'events': [{'seq': 1, 'event': 'status', 'payload': {}}], 'status': 'done'}
[complete] outbox: [('turn.completed', 1, 1, {'turn_id': 'bd56fff1-...'}, None)]
[refused] rowcounts ...=[1, 1, 1, 1]     seq0 status 'done'
[interrupted] rowcounts ...=[1, 1, 1, 1] seq0 status 'failed'
[failed] rowcounts ...=[1, 1, 1, 1]      seq0 status 'failed'
```

## 3. source_meta SQL (retrieval-gate (g))
answer: CONFIRMED as written: as_of 2020-06-01 gives the older version v1, hidden chunks give no row, and a quarantined version is not picked over another one. One behaviour to judge: when the only version covering as_of is quarantined, the row is still returned and `coalesce` gives the passage's own version, which is that quarantined one.
evidence: same run, `test_source_meta`. Principal tier 2, US/UK. Five pairs: a chunk (version_last_id v2, valid 2020-2022) with v1 (2020, superseded), v2 (2021, active), q (2020, quarantined); a chunk whose only version is quarantined; a tier-3 chunk; a chunk of a tier-3 document; an EU chunk.
```
as_of=2020-06-01: 2 rows of 5 pairs
  chunk=spanning passage_version=v2(2021,active) title='Two versions' licence='public' doc_version=v1(2020,superseded)
  chunk=qchunk passage_version=q2(quarantined) title='Only quarantined' licence='public' doc_version=q2(quarantined)
as_of=2021-06-01: 1 rows of 5 pairs
  chunk=spanning passage_version=v2(2021,active) title='Two versions' licence='public' doc_version=v2(2021,active)
wrong passage_version (v1 for a chunk whose version_last_id is v2): []
empty lists: []
```

The tier-3 chunk, the tier-3 document's chunk and the EU chunk are absent at both dates. With this SQL appended to `retriever.py` as a constant, `tests/unit/test_retrieval_static.py` gave `1 passed`.
SQL that ran:
```python
SOURCE_META = """SELECT p.chunk_id, p.passage_version, c.document_id, d.title, d.licence_class,
       coalesce(v.version_id, p.passage_version) AS doc_version
FROM unnest(CAST(:chunk_ids AS uuid[]), CAST(:versions AS uuid[])) AS p(chunk_id, passage_version)
JOIN (
  SELECT tenant_id, id, version_last_id, document_id FROM chunks
  WHERE valid_range @> CAST(:as_of AS date) AND upper_inf(system_range)
) c ON c.id = p.chunk_id AND c.version_last_id = p.passage_version
JOIN documents d ON d.tenant_id = c.tenant_id AND d.id = c.document_id
LEFT JOIN document_versions v
  ON v.tenant_id = c.tenant_id AND v.doc_id = c.document_id
 AND v.valid_range @> CAST(:as_of AS date) AND upper_inf(v.system_range)
 AND v.status NOT IN ('ingesting', 'quarantined', 'erased')"""
```

## 4. Retriever change (retrieval-gate (a))
answer: CONFIRMED in behaviour; WRONG in one detail: the proposed `distance = ...` line is 103 characters and fails ruff (`E501 Line too long (103 > 100)`, format check too). Splitting it in two passes. Identical vector gives `top_similarity=1.0`; the EXPLAIN test still uses `chunks_embedding_gen2_hnsw`.
evidence: `. $R/env.sh; cd $R/backend; .venv/bin/pytest -q -s -p no:cacheprovider tests/integration/test_retrieval_sql.py tests/unit/test_retrieval_static.py tests/unit/test_passage_schema.py` (with added asserts and prints: `21 passed` including one extra cut-off probe; after the line split, `20 passed`; ruff, format and `mypy src/retrieval` clean; `tests/unit` `278 passed, 1 warning`)
```
PROBE identical vector: embed_gen=2 top_similarity=1.0
  CTE dense
          ->  Incremental Sort
                      ->  Limit
                            ->  Index Scan using chunks_embedding_gen2_hnsw on chunks chunks_2
  InitPlan 2
          ->  CTE Scan on dense dense_1
PROBE healthy=1.0 down=None gen=2
PROBE dense timeout=None
PROBE cut: near_returned=False passages=1 top_similarity=1.0        # RETRIEVAL_CANDIDATE_LIMIT=1
PROBE no passages: passages=[] degraded=False embed_gen=2 top_similarity=None
```

The "cut" case: the best vector hit is not among the returned passages, and top_similarity still reports it (1.0), as the design intends.
Code that passed, in full (diff against c6484e5):
```diff
--- retriever.orig	2026-12-30 17:32:58
+++ src/retrieval/retriever.py	2026-12-30 17:33:53
@@ -36,7 +36,7 @@
 # The inner ORDER BY is the distance alone so the HNSW index serves it; ties break outside.
 _DENSE = """dense AS (
   SELECT tenant_id, id, parent_id, version_last_id, section_path, content,
-         row_number() OVER (ORDER BY distance, tenant_id, id) AS r
+         row_number() OVER (ORDER BY distance, tenant_id, id) AS r, distance
   FROM (
     SELECT tenant_id, id, parent_id, version_last_id, section_path, content,
            embedding <=> CAST(CAST(:embedding AS text) AS halfvec) AS distance
@@ -67,6 +67,8 @@
   LIMIT :leg_limit
 )"""
 
+_LEG = "tenant_id, id, parent_id, version_last_id, section_path, content, r"
+
 _MERGE = """, ranked AS (
   SELECT tenant_id, id, parent_id, version_last_id, section_path, content,
          sum(1.0 / (CAST(:rrf_k AS int) + r)) AS rrf
@@ -77,7 +79,7 @@
 )
 SELECT ranked.id AS chunk_id, ranked.version_last_id AS doc_version, ranked.section_path,
        coalesce(parent.content, ranked.content) AS text, ranked.parent_id,
-       CAST(ranked.rrf AS float8) AS rrf
+       CAST(ranked.rrf AS float8) AS rrf, {distance} AS dense_distance
 FROM ranked
 LEFT JOIN (
   SELECT tenant_id, id, content FROM chunks
@@ -92,10 +94,12 @@
     `gen` is inlined (through int()): a bind parameter would not match the partial HNSW index.
     """
     legs = {"dense": _DENSE, "fts": _FTS} if dense else {"fts": _FTS}
-    union = " UNION ALL ".join(f"SELECT * FROM {name}" for name in legs)
+    union = " UNION ALL ".join(f"SELECT {_LEG} FROM {name}" for name in legs)
     words = _ANY_WORD if any_word else _ALL_WORDS
     ctes = ", ".join(leg.format(gen=int(gen), words=words) for leg in legs.values())
-    return "WITH " + ctes + _MERGE.format(union=union)
+    best = "(SELECT CAST(min(distance) AS float8) FROM dense)"
+    distance = best if dense else "CAST(NULL AS float8)"
+    return "WITH " + ctes + _MERGE.format(union=union, distance=distance)
 
 
 def _sqlstate(exc: DBAPIError) -> str | None:
@@ -144,8 +148,17 @@
         if rows is None:
             any_word = embedding is None  # after a dense timeout all words stay
             rows = await self._read(int(gen), params, dense=False, any_word=any_word)
-        passages = [Passage(**row._mapping, retrieval_degraded=degraded) for row in rows]
-        return RetrievalResult(passages=passages, degraded=degraded)
+        passages, distance = [], None
+        for row in rows:
+            data = dict(row._mapping)
+            distance = data.pop("dense_distance")  # Passage is extra="forbid"
+            passages.append(Passage(**data, retrieval_degraded=degraded))
+        return RetrievalResult(
+            passages=passages,
+            degraded=degraded,
+            embed_gen=int(gen),
+            top_similarity=None if distance is None else 1.0 - distance,
+        )
 
     async def _read(
         self, gen: int, params: dict[str, Any], *, dense: bool, any_word: bool = False
--- interfaces.orig	2026-12-30 17:32:58
+++ src/retrieval/interfaces.py	2026-12-30 17:32:58
@@ -34,3 +34,5 @@
 
     passages: list[Passage]
     degraded: bool
+    embed_gen: int | None = None
+    top_similarity: float | None = None  # 1 - smallest cosine distance of the dense leg
```

## 5. Valkey with valkey-py 6.2.0
answer: CONFIRMED, all points. A smaller or equal id raises `valkey.exceptions.ResponseError`; inside a MULTI the other commands (EXPIRE) still run and `execute()` raises. A socket timeout equal to or below BLOCK raises Valkey's `TimeoutError`, not the builtin one.
evidence: `cd $R/backend && .venv/bin/python $R/valkey_probe.py`
```
valkey-py 6.2.0 / server 8.1.13
exists before: 0
1 missing-key XREAD returned after 2.00s: [[b'k1', [(b'1-0', {b'event': b'x', b'data': b'{}'})]]]
2 BLOCK 12000 / socket 15: after 12.04s returned [], no exception
is transaction: True
3 MULTI results: [b'3-0', b'3-1', b'3-2', b'4-0', True] ttl: 600
4 XREAD from 3-0 ids: [b'3-1', b'3-2', b'4-0']
5 XADD 3-5: valkey.exceptions.ResponseError mro=['ResponseError', 'ValkeyError', 'Exception', 'BaseException', 'object'] msg=The ID specified in XADD is equal or smaller than the target stream top item
5 XADD 4-0: valkey.exceptions.ResponseError  (same message)
5b inside MULTI: ResponseError: Command # 1 (XADD k2 1-0 a b) of pipeline caused error: (...); ttl after = 500 (EXPIRE still ran if 500)
6 XADD 0-1 on empty stream ok
6b XADD 0-0: ResponseError: The ID specified in XADD must be greater than 0-0
7 socket 2.0 block 2000: valkey.exceptions.TimeoutError: Timeout reading from 127.0.0.1:33365; isinstance builtin TimeoutError=False
7 socket 1.0 block 2000: valkey.exceptions.TimeoutError: Timeout reading from 127.0.0.1:33365; isinstance builtin TimeoutError=False
```
Script:
```python
import asyncio, time, valkey
from valkey.asyncio import Valkey

URL = "redis://127.0.0.1:33365/0"

def client(t):
    return Valkey.from_url(URL, socket_timeout=t, socket_connect_timeout=1)

async def main():
    print("valkey-py", valkey.__version__)
    w, r = client(1.0), client(15.0)
    print("server", (await w.info("server"))["valkey_version"] if "valkey_version" in await w.info("server") else (await w.info("server"))["redis_version"])
    await w.flushdb()

    async def later():
        await asyncio.sleep(2)
        await w.xadd("k1", {"event": "x", "data": "{}"}, id="1-0")
    t0 = time.monotonic(); print("exists before:", await w.exists("k1"))
    task = asyncio.create_task(later())
    res = await r.xread({"k1": "0-0"}, block=12000)
    print(f"1 missing-key XREAD returned after {time.monotonic()-t0:.2f}s: {res!r}")
    await task

    t0 = time.monotonic()
    res = await r.xread({"nokey": "0-0"}, block=12000)
    print(f"2 BLOCK 12000 / socket 15: after {time.monotonic()-t0:.2f}s returned {res!r}, no exception")

    async with w.pipeline() as p:
        print("is transaction:", p.is_transaction)
        for i in ("3-0", "3-1", "3-2", "4-0"):
            p.xadd("k2", {"event": "e", "data": i}, id=i)
        p.expire("k2", 600)
        print("3 MULTI results:", await p.execute(), "ttl:", await w.ttl("k2"))
    res = await w.xread({"k2": "3-0"})
    print("4 XREAD from 3-0 ids:", [e[0] for e in res[0][1]])
    print("4b raw:", res)

    for bad in ("3-5", "4-0"):
        try:
            await w.xadd("k2", {"a": "b"}, id=bad)
        except Exception as e:
            print(f"5 XADD {bad}: {type(e).__module__}.{type(e).__name__} mro={[c.__name__ for c in type(e).__mro__]} msg={e}")
    try:
        async with w.pipeline() as p:
            p.xadd("k2", {"a": "b"}, id="1-0"); p.expire("k2", 500)
            await p.execute()
    except Exception as e:
        print(f"5b inside MULTI: {type(e).__name__}: {e}; ttl after = {await w.ttl('k2')} (EXPIRE still ran if 500)")
    await w.flushdb(); 
    await w.xadd("k3", {"a": "b"}, id="0-1"); print("6 XADD 0-1 on empty stream ok")
    try:
        await w.xadd("k4", {"a": "b"}, id="0-0")
    except Exception as e:
        print(f"6b XADD 0-0: {type(e).__name__}: {e}")
    # socket timeout equal to / below BLOCK
    for t, block in ((2.0, 2000), (1.0, 2000)):
        c = client(t); c.connection_pool.connection_kwargs["retry_on_timeout"] = False
        from valkey.asyncio.retry import Retry
        from valkey.backoff import NoBackoff
        c = Valkey.from_url(URL, socket_timeout=t, retry=Retry(NoBackoff(), 0))
        try:
            print(f"7 socket {t} block {block}:", await c.xread({"nokey": "0-0"}, block=block))
        except Exception as e:
            print(f"7 socket {t} block {block}: {type(e).__module__}.{type(e).__name__}: {e}; isinstance builtin TimeoutError={isinstance(e, TimeoutError)}")
        await c.aclose()
    await w.aclose(); await r.aclose()

asyncio.run(main())
```

## 6. Lost cancel (gateway-budget (c))
answer: CONFIRMED. On the present `gateway.py` both a plain cancel and an `asyncio.timeout` give 2 calls and a full answer; with the `cancelling()` guard both give 1 call, `CancelledError` and `TimeoutError`. The "already emitted" case also loses the cancel today (1 call, generator ends normally) and the guard fixes it. All `tests/llm_gateway` with the guard: `202 passed` (200 plus the 2 new); ruff, format, mypy clean.
evidence: `. $R/env.sh; cd $R/backend; .venv/bin/pytest -q -s -p no:cacheprovider tests/llm_gateway/test_probe_cancel.py`, then `.venv/bin/pytest -q tests/llm_gateway`
```
=== PRESENT gateway.py
PROBE cancel: calls=2 outcome=[{'type': 'delta', 'text': 'Alpha é 😀.', ...
PROBE deadline: calls=2 outcome=[{'type': 'delta', 'text': 'Alpha é 😀.', ...
E       assert 2 == 1
2 failed
=== WITH GUARD
PROBE cancel: calls=1 outcome=CancelledError
PROBE deadline: calls=1 outcome=TimeoutError()
2 passed
== emitted case (first yield HEAD + S0), present: calls=1, outcome = the events list (cancel lost), 2 failed
== emitted case, guarded: CancelledError / TimeoutError(), 2 passed
202 passed in 8.67s
```

Guard that passed:
```diff
             except httpx.RequestError as exc:
+                task = asyncio.current_task()
+                if task is not None and task.cancelling():
+                    raise asyncio.CancelledError from None  # a failing close replaced the cancel
                 if emitted:  # an error while closing must never replay an answer
                     return
```
Test that passed:
```python
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import httpx
import pytest

from tests.llm_gateway.support import (
    HEAD, HEADERS, build_settings, chunk, collect, gateway_over, make_request,
)
from tests.llm_gateway.test_retry import ok


class Hangs(httpx.AsyncByteStream):
    """Yields a token (no event yet), then waits; closing it fails."""

    def __init__(self, reading: asyncio.Event) -> None:
        self.reading = reading

    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield chunk({"content": HEAD})
        self.reading.set()
        await asyncio.Event().wait()

    async def aclose(self) -> None:
        raise httpx.ReadError("close failed")


@pytest.mark.parametrize("how", ["cancel", "deadline"])
async def test_cancel_survives_a_failing_close(how: str) -> None:
    settings = build_settings()
    reading = asyncio.Event()
    calls = 0
    deadline = asyncio.timeout(None)

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, headers=HEADERS, stream=Hangs(reading)) if calls == 1 else ok()

    async def consume() -> object:
        if how == "deadline":
            async with deadline:
                return await collect(gateway_over(settings, handler), make_request(settings))
        return await collect(gateway_over(settings, handler), make_request(settings))

    task = asyncio.create_task(consume())
    await reading.wait()
    if how == "cancel":
        task.cancel()
    else:
        deadline.reschedule(asyncio.get_running_loop().time())
    done_, _ = await asyncio.wait({task}, timeout=5)
    assert done_
    outcome = "CancelledError" if task.cancelled() else repr(task.exception() or task.result())
    print(f"\nPROBE {how}: calls={calls} outcome={outcome[:200]}")
    assert calls == 1
    with pytest.raises(asyncio.CancelledError if how == "cancel" else TimeoutError):
        await task
```

## 7. textmatch normalize / locate (retrieval-gate (i))
answer: CONFIRMED. Every listed case returns offsets whose `passage[start:end]` is the expected stored text, or None; ruff, format and mypy are clean. A Hangul jamo passage gives None (the case the research predicted as null or same match).
evidence: `cd $R/backend && PYTHONPATH=. .venv/bin/python $R/textmatch_probe.py`
```
OK   double spaces + newline: span=(4, 34) got='client  assets\n must   be held'
OK   curly quotes in passage: span=(5, 27) got='the ‘client’ said “no”'
OK   curly quotes in quote: span=(5, 17) got="the 'client'"
OK   ligature fi: span=(2, 14) got='ﬁnancial ﬁrm'
OK   half ligature ("inancial"): span=(2, 10) got='ﬁnancial'
OK   e + U+0301 in passage: span=(4, 15) got='café rules'        # 11 code points, decomposed as stored
OK   e + U+0301 in quote: span=(4, 8) got='café'
OK   quote "cafe" against cafe + U+0301: None
OK   leading/trailing ws in quote: span=(4, 8) got='held'
OK   nbsp: span=(6, 10) got='10\xa0%'
OK   empty / whitespace / absent quote, case differs, empty passage: None
OK   emoji before match: span=(2, 5) got='fee'
INFO hangul jamo (quote U+AC00, passage U+1100 U+1161): None
NFKC U+2019/2018/201C/201D unchanged: [True, True, True, True]
```
Module that passed (`src/textmatch.py`):
```python
"""Match a quote against a passage and map it back to the passage's offsets."""

from __future__ import annotations

import unicodedata

_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def normalize(text: str) -> tuple[str, list[int], list[int]]:
    """NFKC, straight quotes, single spaces; per output char the original [start, end)."""
    out: list[str] = []
    starts: list[int] = []
    ends: list[int] = []
    i = 0
    while i < len(text):
        j = i + 1
        while j < len(text) and unicodedata.combining(text[j]):
            j += 1  # a base and its marks compose together
        for ch in unicodedata.normalize("NFKC", text[i:j]).translate(_QUOTES):
            ch = " " if ch.isspace() else ch
            if ch == " " and out and out[-1] == " ":
                continue
            out.append(ch)
            starts.append(i)
            ends.append(j)
        i = j
    return "".join(out), starts, ends


def locate(quote: str, passage: str) -> tuple[int, int] | None:
    needle = normalize(quote)[0].strip()
    if not needle:
        return None
    hay, starts, ends = normalize(passage)
    at = hay.find(needle)
    return None if at < 0 else (starts[at], ends[at + len(needle) - 1])
```

## Not found
- No claim of items 1-7 was left unrun. Not run: the api-db history SQL (section e), the `source_meta` variant in turn-stream-cache (g), the pipeline, the HTTP route, the full `tests/integration` suite, anything on FastAPI 0.168.1.
- The HNSW check is the repo's own test on a tiny table with seqscan, bitmapscan and sort off; the planner's choice at real size was not measured.
- The lost cancel was reproduced with a stub stream only, not over a real socket. The 500-then-failing-close variant was not run.
- Cleanup: both `e2t11-probe-` containers removed (`docker ps -a` shows none); `git status --short` of the worktree was empty before and after.
- Side effect: the scratchpad folder `scratchpad/e2t11` already held another run's copy. My first `cp` added `backend/` inside its `backend/` (moved out again) and overwrote its `docker-compose.yml`, `Makefile` and `wt_before.txt`, and ran `poetry install` in its backend (reported "No dependencies to install"). All measurements above come from my own folder `R`.
