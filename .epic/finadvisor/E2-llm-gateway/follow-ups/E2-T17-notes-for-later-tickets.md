# E2-T17 notes for later tickets

- type: story, epic: E2, E3, E4. Human only: no. Evidence: E2-T17/review.md, E2-T17/research.md. PR 549.

- E2-T13: the migration head is `0009`; take the next free number and move the pins (D6). `test_v3_schema.py` and `test_service_gate.py` changed here.
- E2-T12, T13: `Packed.steps` is a property, not a fourth tuple field; `save` also sets `conversations.updated_at`. A replay (`resume`) of a deleted conversation is 404. All `/v1/` answers get `Cache-Control: no-store` in `src/api/edge.py` unless the route sets its own.
- E2-T12, T13: compose check host ports are 13xxx and 14xxx now.
- E3-T2: `operation_id`s are `get_me`, `list_conversations`, `get_conversation`, `list_messages`, `delete_conversation`, `send_feedback`. `GUARD_ERROR` on feedback is 503, not retryable (ASSUMPTION). `title`, `display_name`, `steps` and `feedback_score` may be null; `citations` is `[]` on a user row.
- E3-T10: messages sort by `id`. A page walk can miss a turn that is saved late, so load again from the first page after a turn ends. A turn moves its conversation to the top of the list.
- E3 or E4, before the SPA goes live: arch 17.10 asks for `no-store` on all `/v1/*`, but E2-T11 pins `no-cache` on the two chat streams, so a browser may store answer text from the resume GET. Decide one.
- E4-T11: delete only sets `deleted_at`; rows, the Valkey stream (TTL 600 s) and `turn_events` stay. A turn that runs during the delete still writes its hidden rows.
- Rollback: the old image ignores `deleted_at` in chat. See the comment on PR 549.
- Arch (sage change after the run): 05 5.3 (new columns, three indexes, feedback unique key), 06 6.1 (`steps`, `INVALID_REQUEST`, status of `GUARD_ERROR`).
- UNVERIFIED: migration 0009 under live traffic (plain `CREATE INDEX`, no `lock_timeout`), RDS, and live Cognito (E9). `check_image.sh` was not run; only its head pin changed.
