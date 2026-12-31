# E2-T17 What is the smallest change to `chat_pipeline` for delete, updated_at, steps and a safe delete during a turn?

Paths are under `context/.runtime/sde/worktrees/E2-T17/`.

## Answer

All production changes are in `backend/src/chat_pipeline/store.py`. `pipeline.py`, `turn_stream.py`,
`sse_schema.py`, `answer_cache.py` and the `SavedTurn`, `Opened` and `TurnStore` signatures do not change.

1. `_HAS_CONVERSATION`: add `AND deleted_at IS NULL` (new turn gives 404).
2. `_STATUS`: join `conversations` and require `deleted_at IS NULL`. This one gate covers the replay
   with the same key and `GET /v1/chat/{turn_id}/events`, running or finished, before Valkey is read.
3. New `_TOUCH` (`updated_at = now()`), run in `save` when message rows are written.
4. `Packed.steps` property, written by `_MESSAGE` on the assistant row.

A delete during a running turn needs no code: the rows are written and stay hidden, the stream ends
normally, nothing clears `deleted_at`, and no deadlock is possible (below). The ticket says
`pipeline.py` changes; it does not need to (only `backend/src/chat_pipeline/` is touched).

```python
_HAS_CONVERSATION = text(
    "SELECT 1 FROM conversations WHERE tenant_id = :t AND id = :c AND deleted_at IS NULL"
)
_STATUS = text(
    """SELECT e.data ->> 'status' FROM turn_events e
    JOIN conversations c
        ON c.tenant_id = e.tenant_id AND c.id = CAST(e.data ->> 'conversation_id' AS uuid)
    WHERE e.tenant_id = :t AND e.turn_id = :turn AND e.seq = 0 AND c.deleted_at IS NULL"""
)
_TOUCH = text("UPDATE conversations SET updated_at = now() WHERE tenant_id = :t AND id = :c")

class Packed(NamedTuple):
    ...
    @property
    def steps(self) -> list[dict[str, Any]]:
        """`messages.steps` (ADR-081): the finished `status` payloads, already without sources."""
        return [e["payload"] for e in self.entries
                if e["event"] == "status" and e["payload"]["state"] != "start"]
```

`_MESSAGE`: add column `steps`, value `CAST(:steps AS jsonb)`; the user dict passes `"steps": None`,
the assistant dict `json.dumps(packed.steps)`. `_TOUCH` goes after the two inserts, inside
`if turn.question is not None:`, with `{"t": principal.tenant_id, "c": turn.conversation_id}`.
The `seq0_status` docstring (store.py:372) gains "or its conversation is deleted". The comment at
store.py:56-57 goes stale with the migration (time column, indexes); `_HISTORY` keeps `ORDER BY id`.

## Every read and write of the three tables in backend/src

| Statement | path:line (store.py = `backend/src/chat_pipeline/store.py`) | Use | Must see deleted_at | Change |
|---|---|---|---|---|
| `_SEQ0` | store.py:38-44 | insert turn_events | no: the conversation check follows in the same tx and rolls it back | none |
| `_EXISTING` | store.py:45-48 | read turn_events | no: its caller then goes to `resume`, gated by `_STATUS` | none |
| `_HAS_CONVERSATION` | store.py:49 (run :280) | read conversations | **yes** | add `AND deleted_at IS NULL` |
| `_NEW_CONVERSATION` | store.py:50 (run :279) | insert conversations | no | none |
| `_HISTORY` | store.py:58-65 (run :295) | read messages | no: only reached for a turn accepted before the delete | none |
| `_MESSAGE` | store.py:66-71 (run :320, :336) | insert messages | no | add `steps` |
| `_PATCH_SEQ0` | store.py:72-75 (run :369) | update turn_events | no | none |
| `_STATUS` | store.py:81-84 (run :374) | read turn_events | **yes** | join, above |
| `_SAVED` | store.py:85-91 (run :382) | read turn_events + messages | no: only `read_turn` calls it, after the `_STATUS` gate | none |
| `_TOUCH` (new) | in `save` | update conversations | no: it writes `updated_at` only | above |

`backend/src/db/rls.py:38-40` names policies only; it is not a query. No other file in `backend/src`
touches the three tables (grep `conversations|turn_events|\bmessages\b`; other hits are model
"messages").

## The paths

| Path | Result | Why |
|---|---|---|
| New turn with a deleted `conversation_id` | 404 `NOT_FOUND` before the stream; no seq 0, no model call | `_HAS_CONVERSATION` finds no row; `ApiError` rolls back the seq 0 insert (store.py:276-281) |
| Same key and body after the delete | 404 | `open_turn` returns `Opened(False)` (store.py:267-275), `answer` calls `resume` (pipeline.py:303-304), `seq0_status` returns None, 404 (pipeline.py:324-326). No second change needed |
| Same key, other body | 409 as today | the hash is compared first (store.py:269-274); it shows nothing of the conversation |
| GET events, finished turn | 404 | same gate; `api/chat.py:86` calls `resume`, the only route to `read_turn` |
| GET events, running turn | 404 | same gate. The Valkey stream `fa:turn:{tenant}:{turn}` is never read; it expires by TTL 600 s (turn_stream.py:30, :61). No purge needed |
| GET stream already open at the delete | runs to its end | authorised before the delete; it gets the same text from Valkey. Filtering only the `_SAVED` fallback would protect nothing |
| Turn that made its own conversation | running: POST with the same key 404, GET events 404; afterwards the same | `data->>'conversation_id'` is written for every turn (store.py:253). `open_turn` returns before `_NEW_CONVERSATION`, so no second conversation is made |
| Delete between `open_turn` and `save` | stream unchanged to `done`; both rows, seq 0 `done` and the outbox row are written; hidden | below |

## Delete during a running turn

**Rows are written, not refused.** Reasons: the ticket keeps every row ("set
`conversations.deleted_at`; remove no row", ticket:47); the user was shown that answer; refusing
needs a row lock, a branch and a new end state for seq 0. The outbox payload is ids and hashes only
(store.py:353-360).

**Client stream:** unchanged. It reads the in-process queue (pipeline.py:240-242, 338-340), never the
database. The next POST, the same key and GET events give 404.

**No way back:** `_TOUCH` writes only `updated_at`; no statement writes `deleted_at = NULL`;
`_NEW_CONVERSATION` is not reached on a replay.

**Answer cache:** no cached text belongs to a conversation. The value is sentences, citations and
document ids (`cache/answer_cache.py:146-152`) under `fa:ac:{tenant}:{sha256}` (:100-101); the key
has no user or conversation, and only turns without history are stored (pipeline.py:465). Delete
purges nothing.

**Row locks** (PG17, tech stack `deep-dive/11-tech-stack.md:47`):

| Who | Lock on the conversations row |
|---|---|
| messages insert, FK check | `FOR KEY SHARE` |
| `_TOUCH` in `save` | `FOR NO KEY UPDATE` |
| delete (`UPDATE ... SET deleted_at`) | `FOR NO KEY UPDATE` |

Table 13.3: `FOR KEY SHARE` conflicts only with `FOR UPDATE`; `FOR NO KEY UPDATE` conflicts with
`FOR SHARE`, `FOR NO KEY UPDATE`, `FOR UPDATE`.

- **Two turns of one conversation saving together:** both hold KEY SHARE (compatible). The first
  `_TOUCH` gets NO KEY UPDATE although the other holds KEY SHARE; the second waits for its commit.
  The first needs nothing the second holds (each patches its own seq 0 row). No cycle.
- **Delete against save:** the delete asks for one lock and holds nothing else, so it can only wait
  or make `_TOUCH` wait. No cycle.
- **So no deadlock**, on two conditions: (a) `updated_at` and `deleted_at` are in no unique index
  that a foreign key could use (else the UPDATE takes `FOR UPDATE`, and two saves that each hold KEY
  SHARE deadlock); (b) the delete transaction updates only the conversations row.
- **STORE_LIMIT_S 2 s** (pipeline.py:76, 790-797): the new wait on the conversation row counts against
  it. The holders are one-row updates, so milliseconds. A holder stuck over 2 s twice gives
  `turn_save_failed` and seq 0 stays `running` (E4-T7 handles that state). `statement_timeout` is 30 s
  (`.env.example:21`), so the 2 s limit fires first. No change needed.

## steps

Definition: ADR-081 "The finished steps are saved in `messages.steps`"; ticket:52 "the finished
`status` payloads of the turn without `sources`. The save of E2-T11 writes it on the assistant row;
old rows and user rows have null."

One item (`Status`, sse_schema.py:48-52; `StatusFacts`, :38-45):

```
{"stage": "checking|searching|reranking|deciding|answering|verifying",
 "state": "done|failed|skipped",
 "duration_ms": int,
 "facts": {cached?, passages?, scored?, kept?, answer?, dropped?}}   # key absent when the step had none
```

Events are dumped with `exclude_unset=True` (pipeline.py:238), so unset keys are absent, not null.
`pack` already strips `sources` (store.py:161-163), so `steps` is a filter of `entries`. It must be a
**property**, not a fourth `Packed` field: `rebuild(*packed)` (test_turn_stream.py:221, :236) would
break.

| Turn | steps, in order of finish |
|---|---|
| answered | checking, searching, reranking, deciding, answering, verifying, all `done` |
| no passages | checking, searching, deciding(`answer:false`): **no reranking item** (pipeline.py:567-568) |
| gate refusal | checking, searching, reranking, deciding |
| policy refusal | checking only |
| refused after the model | ends with answering `done`, plus verifying `done` only if a sentence was checked |
| failed or interrupted | finished ones, then each open stage `failed` in opening order (pipeline.py:278-279), e.g. answering `failed`, verifying `failed` |
| cache hit | checking, searching(`cached:true`), reranking/deciding/answering `skipped` (0 ms), verifying `done` |
| passages only | answering `skipped`, verifying `skipped` (via the gateway, answering keeps a real duration, pipeline.py:684) |
| no budget | reranking `skipped` |
| no question (guard error or earlier) | no message rows, so no steps; seq 0 keeps the events |

NUL or non-JSON cannot reach the jsonb: stages and states are literals, the rest ints and bools from
`model_dump(mode="json")`; the only free text in facts is `sources`, which is stripped.

**Seq 0 `data.events` stays as it is.** `rebuild` (store.py:168-181) replays every entry with its
`seq`, `start` ones too; the reader requires consecutive seq (turn_stream.py:110) and the tests assert
it (test_chat.py:127, 989-991). `steps` is a second copy.

## updated_at

- `_TOUCH`, in the `save` transaction (store.py:316-369), the same one that writes the messages.
- A turn with no question writes no message and does **not** touch it (Decision 2). A replay runs no
  `save`. A save that fails twice changes nothing.
- A new conversation gets `created_at` and `updated_at` from the column defaults `now()`
  (`backend/migrations/versions/0002_v3_schema.py:153-154`) in the `open_turn` transaction;
  `_NEW_CONVERSATION` sets neither and needs no change. `now()` is the transaction start, so
  `_TOUCH` gives the start of the save transaction.

## citations and message id

- Streamed payload = `event.data` (pipeline.py:238-240). Stored = the same dicts in order, with NUL
  removed from strings (store.py:158-160), then `json.dumps` (store.py:346). They differ only if a
  model-written `quote` holds NUL (`test_pack_drops_nul`).
- `messages.id` of the assistant = `turn.message_id` (store.py:340; pipeline.py:780) = `meta.message_id`
  (pipeline.py:262).
- Already asserted: test_chat.py:355 and :359.

## Evidence

- PostgreSQL 17, https://www.postgresql.org/docs/17/explicit-locking.html : "`FOR NO KEY UPDATE` ...
  This lock mode is also acquired by any `UPDATE` that does not acquire a `FOR UPDATE` lock."; FOR
  UPDATE is taken by an UPDATE of columns "that have a unique index on them that can be used in a
  foreign key (so partial indexes and expressional indexes are not considered)"; "`FOR KEY SHARE` ...
  `SELECT FOR UPDATE` is blocked, but not `SELECT FOR NO KEY UPDATE`"; Table 13.3 as used above.
- FK check lock, https://raw.githubusercontent.com/postgres/postgres/REL_17_STABLE/src/backend/utils/adt/ri_triggers.c :
  `appendStringInfoString(&querybuf, " FOR KEY SHARE OF x");`
- https://www.postgresql.org/docs/17/functions-datetime.html : `now()` is the "start of current
  transaction".
- FK: `messages (tenant_id, conversation_id) REFERENCES conversations`
  (`0002_v3_schema.py:175`); PK of conversations is `(tenant_id, id)` (:155).
- Policies: owner only on conversations, turn_events; messages through the owning conversation
  (`0003_roles_rls.py:39-43, 207-222`). The join in `_STATUS` adds no exposure.
- `deep-dive/06-interfaces-and-contracts.md` 6.2 Resume 1: "Read the turn row in Postgres under RLS
  first (ownership), then the Valkey stream." The new gate sits exactly there.

## For the plan

Files: `backend/src/chat_pipeline/store.py`; tests below. Depends on the migration part
(`conversations.deleted_at`, `messages.steps`).

Tests (pipeline tests live in `backend/tests/chat_pipeline/`, not `tests/unit/`):

| Test | Change |
|---|---|
| `tests/chat_pipeline/test_turn_stream.py` (after :236) | add `test_packed_steps`: start events left out, done/failed/skipped kept in order, no `sources`. :171-236 stay unchanged |
| `tests/integration/test_chat.py:347-362` `check_saved` | assert `json.loads(saved["steps"])` equals the non-`start` status events with `facts.sources` removed **on a copy** (callers reuse `events`, e.g. :814, :989), and `rows["user"]["steps"] is None`. Covers complete, refused, interrupted, cached, degraded |
| `test_chat.py:720-740` `test_foreign_conversation_404` | add an own conversation with `deleted_at` set to the 404 loop |
| `test_chat.py:743-764` `test_meta_conversation_id` | `updated_at > created_at` after turn one, larger after turn two, unchanged after a replay |
| `test_chat.py` new `test_delete_during_turn` (use `FakeGateway(pause_at=2)` and `start_post`, :843-852) | set `deleted_at` by admin SQL while paused; GET events 404 (running); resume the gateway: stream ends `done`, `check_saved` passes, `deleted_at` still set; then GET events 404, same key 404, new key with the id 404, one model request |
| `backend/tests/test_service_gate.py:60` | `test_chat.py`: 19 becomes 20 |

Unchanged: `tests/chat_pipeline/support.py` `FakeStore` (:151-229), `test_turn_stream.py` `Store`
(:39-54), `tests/unit/test_chat_route.py` (:118-164 uses a real `TurnStore` with a stuck `execute`),
every `SavedTurn` reader.

Traps for the other parts:
- Migration: no unique index with `updated_at` or `deleted_at` (deadlock, above).
- Migration: keep `deleted_at` out of the RLS policies. The save after a delete inserts messages under
  a policy that reads `conversations` (`0003_roles_rls.py:40-43`); hiding deleted rows there would
  refuse the insert and leave the turn `running`.
- Delete route: update the conversations row only.
- Messages route: a question and its answer share `created_at` (one transaction); tie-break by `id`
  (question first, pipeline.py:293-295; D7). `created_at` is the save time, not the ask time.
- Messages route: do not type `steps` with `Status` unless it is dumped with `exclude_unset`, else
  null keys appear and criterion 3 ("`steps` equal the finished `status` events") fails.
- List route: a conversation exists from `open_turn`, so it can have no message and a null `title`
  (running turn, or one that failed before the question was set).

## Decisions

1. A delete during a turn: write the rows, keep them hidden (smallest; the ticket removes no row).
2. "Each saved turn" sets `updated_at` = each turn that writes message rows.
3. `_HISTORY` and `_SAVED` get no `deleted_at` filter: both are reachable only for work accepted
   before the delete.
4. `_TOUCH` has no `deleted_at IS NULL`: moving `updated_at` of a hidden row changes nothing anyone reads.

## Unverified

- Nothing was run (no Docker): the new SQL, the `_STATUS` join under RLS and the lock analysis come
  from code, docs and PostgreSQL source, not from a measurement.
- Other parts' routes and migration are not in the worktree files read here; the two deadlock
  conditions must be checked against them.
