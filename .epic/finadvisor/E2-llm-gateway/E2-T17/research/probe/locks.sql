-- Schema 0008 with rows. Each statement of 0009 alone in a rolled-back transaction, as fa_owner:
-- the lock it takes, whether the relfilenode changes (rewrite) and how long it runs.
\timing on
\set locks 'SELECT c.relname, l.mode FROM pg_locks l JOIN pg_class c ON c.oid = l.relation WHERE l.pid = pg_backend_pid() AND c.relnamespace = ''public''::regnamespace ORDER BY 1, 2'
\set nodes 'SELECT relname, pg_relation_filenode(oid) FROM pg_class WHERE relname IN (''conversations'',''messages'',''users'',''feedback'') ORDER BY 1'
\echo '### filenodes before'
:nodes;
\echo '### U1 add deleted_at'
BEGIN; ALTER TABLE conversations ADD COLUMN deleted_at timestamptz; :locks; :nodes; ROLLBACK;
\echo '### U2 add created_at, steps'
BEGIN; ALTER TABLE messages ADD COLUMN created_at timestamptz NOT NULL DEFAULT now(), ADD COLUMN steps jsonb; :locks; :nodes;
SELECT atthasmissing, attmissingval IS NOT NULL AS stored FROM pg_attribute WHERE attrelid = 'messages'::regclass AND attname = 'created_at'; ROLLBACK;
\echo '### U3 add display_name'
BEGIN; ALTER TABLE users ADD COLUMN display_name text; :locks; :nodes; ROLLBACK;
\echo '### U4 add unique'
BEGIN; ALTER TABLE feedback ADD UNIQUE (tenant_id, user_id, message_id); :locks; :nodes; ROLLBACK;
\echo '### U5 messages_conversation_idx'
BEGIN; CREATE INDEX messages_conversation_idx ON messages (tenant_id, conversation_id, id); :locks; ROLLBACK;
\echo '### U6 messages_turn_idx'
BEGIN; CREATE INDEX messages_turn_idx ON messages (tenant_id, turn_id); :locks; ROLLBACK;
\echo '### U7 conversations_list_idx'
BEGIN; ALTER TABLE conversations ADD COLUMN deleted_at timestamptz; COMMIT;
BEGIN; CREATE INDEX conversations_list_idx ON conversations (tenant_id, user_id, updated_at, id) WHERE deleted_at IS NULL; :locks; ROLLBACK;
\echo '### D (down) statements, after building everything inside one transaction'
BEGIN;
ALTER TABLE messages ADD COLUMN created_at timestamptz NOT NULL DEFAULT now(), ADD COLUMN steps jsonb;
ALTER TABLE users ADD COLUMN display_name text;
ALTER TABLE feedback ADD UNIQUE (tenant_id, user_id, message_id);
CREATE INDEX messages_conversation_idx ON messages (tenant_id, conversation_id, id);
CREATE INDEX messages_turn_idx ON messages (tenant_id, turn_id);
CREATE INDEX conversations_list_idx ON conversations (tenant_id, user_id, updated_at, id) WHERE deleted_at IS NULL;
COMMIT;
BEGIN; DROP INDEX conversations_list_idx; :locks; ROLLBACK;
BEGIN; DROP INDEX messages_conversation_idx; :locks; ROLLBACK;
BEGIN; ALTER TABLE feedback DROP CONSTRAINT feedback_tenant_id_user_id_message_id_key; :locks; ROLLBACK;
BEGIN; ALTER TABLE users DROP COLUMN display_name; :locks; :nodes; ROLLBACK;
BEGIN; ALTER TABLE messages DROP COLUMN steps, DROP COLUMN created_at; :locks; :nodes; ROLLBACK;
BEGIN; ALTER TABLE conversations DROP COLUMN deleted_at; :locks; :nodes; ROLLBACK;
-- back to 0008
DROP INDEX conversations_list_idx, messages_turn_idx, messages_conversation_idx;
ALTER TABLE feedback DROP CONSTRAINT feedback_tenant_id_user_id_message_id_key;
ALTER TABLE users DROP COLUMN display_name;
ALTER TABLE messages DROP COLUMN steps, DROP COLUMN created_at;
ALTER TABLE conversations DROP COLUMN deleted_at;
