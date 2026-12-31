"""The candidate SQL of E2-T17, one string per statement, with named binds as SQLAlchemy text()."""

_TITLE = (
    "COALESCE(c.title, (SELECT left(m.content, 80) FROM messages m "
    "WHERE m.tenant_id = c.tenant_id AND m.conversation_id = c.id AND m.role = 'user' "
    "ORDER BY m.id LIMIT 1)) AS title"
)
_ITEM = f"SELECT c.id, {_TITLE}, c.created_at, c.updated_at FROM conversations c"

LIST = f"""{_ITEM}
WHERE c.tenant_id = :t AND c.deleted_at IS NULL
    AND (c.updated_at, c.id) < (CAST(:at AS timestamptz), CAST(:id AS uuid))
ORDER BY c.updated_at DESC, c.id DESC LIMIT :n"""

ONE = f"""{_ITEM}
WHERE c.tenant_id = :t AND c.id = :c AND c.deleted_at IS NULL"""

HAS_CONVERSATION = """SELECT 1 FROM conversations
WHERE tenant_id = :t AND id = :c AND deleted_at IS NULL"""

PAGE = """SELECT m.id, m.turn_id, m.role, m.content, m.status, m.citations, m.refusal_code,
    m.retrieval_degraded, m.steps, m.created_at, f.score AS feedback_score
FROM messages m
LEFT JOIN feedback f ON f.tenant_id = m.tenant_id AND f.message_id = m.id
WHERE m.tenant_id = :t AND m.conversation_id = :c AND m.id > CAST(:after AS uuid)
ORDER BY m.id LIMIT :n"""

DELETE = """UPDATE conversations SET deleted_at = now()
WHERE tenant_id = :t AND id = :c AND deleted_at IS NULL RETURNING id"""

FEEDBACK_TARGET = """SELECT 1 FROM messages m
JOIN conversations c ON c.tenant_id = m.tenant_id AND c.id = m.conversation_id
WHERE m.tenant_id = :t AND m.id = :m AND m.role = 'assistant' AND c.deleted_at IS NULL"""

UPSERT = """INSERT INTO feedback (tenant_id, id, message_id, user_id, score, comment)
VALUES (:t, :id, :m, :u, :score, :comment)
ON CONFLICT (tenant_id, user_id, message_id)
DO UPDATE SET score = EXCLUDED.score, comment = EXCLUDED.comment"""

DISPLAY_NAME = "SELECT display_name FROM users WHERE tenant_id = :t AND id = :u"

TOUCH = "UPDATE conversations SET updated_at = now() WHERE tenant_id = :t AND id = :c"

# Unchanged statements of chat_pipeline/store.py.
HISTORY = """WITH t AS (
    SELECT turn_id FROM messages WHERE tenant_id = :t AND conversation_id = :c
        AND role = 'assistant' AND status = 'complete' AND model IS NOT NULL
    ORDER BY id DESC LIMIT 4)
SELECT m.role, m.content FROM messages m JOIN t USING (turn_id)
WHERE m.tenant_id = :t AND m.conversation_id = :c ORDER BY m.id"""

REPLAY = """SELECT m.content, m.citations, e.data -> 'events' AS entries
FROM turn_events e
JOIN messages m ON m.tenant_id = e.tenant_id AND m.turn_id = e.turn_id AND m.role = 'assistant'
WHERE e.tenant_id = :t AND e.turn_id = :turn AND e.seq = 0
    AND e.data ->> 'status' = 'done' AND m.status IN ('complete', 'refused')"""
