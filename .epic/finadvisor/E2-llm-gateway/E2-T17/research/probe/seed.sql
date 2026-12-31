-- Schema 0008. One tenant: 1,000 users, 50,000 conversations (user 1 holds 2,000), 500,000
-- messages (+190 in conversation 25), 250,000+ turn rows, 5,000 feedback rows. Run as superuser.
\set ON_ERROR_STOP on
INSERT INTO tenants (id, slug, kind) VALUES ('11111111-1111-1111-1111-111111111111', 'big', 'firm');
INSERT INTO users (tenant_id, id, idp_sub, role, tier, jurisdictions)
SELECT '11111111-1111-1111-1111-111111111111', md5('user' || u)::uuid, 'sub' || u, 'advisor', 2, ARRAY['US']
FROM generate_series(1, 1000) u;

INSERT INTO conversations (tenant_id, id, user_id, created_at, updated_at)
SELECT '11111111-1111-1111-1111-111111111111', md5('conv' || n)::uuid,
       md5('user' || CASE WHEN n % 25 = 0 THEN 1 ELSE 2 + (n % 999) END)::uuid,
       timestamptz '2026-10-01' + n * interval '1 second 7 microseconds',
       timestamptz '2026-10-01' + n * interval '1 second 7 microseconds'
FROM generate_series(1, 50000) n;

-- ids are time ordered like src/ids.py: 48 bits of ms, then 80 "random" bits.
INSERT INTO messages (tenant_id, id, conversation_id, turn_id, role, content, status, model, citations)
SELECT '11111111-1111-1111-1111-111111111111',
       (lpad(to_hex(1790000000000 + k), 12, '0') || substr(md5('m' || k), 1, 20))::uuid,
       md5('conv' || (((k - 1) / 2) % 50000 + 1))::uuid,
       md5('turn' || ((k - 1) / 2))::uuid,
       CASE WHEN k % 2 = 1 THEN 'user' ELSE 'assistant' END,
       repeat('text ' || k || ' ', 20), 'complete',
       CASE WHEN k % 2 = 0 THEN 'm' END,
       CASE WHEN k % 2 = 0 THEN '[]'::jsonb END
FROM generate_series(1, 500000) k;

INSERT INTO messages (tenant_id, id, conversation_id, turn_id, role, content, status, model)
SELECT '11111111-1111-1111-1111-111111111111',
       (lpad(to_hex(1790000600000 + k), 12, '0') || substr(md5('l' || k), 1, 20))::uuid,
       md5('conv25')::uuid, md5('long' || ((k - 1) / 2))::uuid,
       CASE WHEN k % 2 = 1 THEN 'user' ELSE 'assistant' END, 'long ' || k, 'complete',
       CASE WHEN k % 2 = 0 THEN 'm' END
FROM generate_series(1, 190) k;

INSERT INTO turn_events (tenant_id, turn_id, seq, user_id, event, data, expires_at)
SELECT m.tenant_id, m.turn_id, 0, c.user_id, 'turn',
       '{"status":"done","events":[{"seq":1,"event":"meta","payload":{}}]}'::jsonb, now() + interval '1 day'
FROM messages m JOIN conversations c ON c.tenant_id = m.tenant_id AND c.id = m.conversation_id
WHERE m.role = 'assistant';

INSERT INTO feedback (tenant_id, id, message_id, user_id, score)
SELECT m.tenant_id, gen_random_uuid(), m.id, c.user_id, 1
FROM messages m JOIN conversations c ON c.tenant_id = m.tenant_id AND c.id = m.conversation_id
WHERE m.role = 'assistant' ORDER BY m.id LIMIT 5000;

VACUUM ANALYZE;
SELECT 'conversations', count(*) FROM conversations UNION ALL SELECT 'messages', count(*) FROM messages
UNION ALL SELECT 'turn_events', count(*) FROM turn_events UNION ALL SELECT 'feedback', count(*) FROM feedback;
