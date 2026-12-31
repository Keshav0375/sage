"""Apply the pin changes of 0009 to a COPY of the repo (argv[1]); never the worktree."""

import sys
from pathlib import Path

root = Path(sys.argv[1])
assert "worktrees" not in str(root.resolve())


def sub(path: str, old: str, new: str) -> None:
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old, s.count(old))
    p.write_text(s.replace(old, new))


sub("backend/tests/test_migrations.py", 'HEAD = "0008"', 'HEAD = "0009"')
v3 = "backend/tests/integration/test_v3_schema.py"
sub(v3, '"jurisdictions": "text[]",\n    },', '"jurisdictions": "text[]",\n        "display_name": "text",\n    },')
sub(v3, '"updated_at": TS,\n    },\n    "messages"', '"updated_at": TS,\n        "deleted_at": TS,\n    },\n    "messages"')
sub(v3, '"refusal_code": "text",\n    },', '"refusal_code": "text",\n        "created_at": TS,\n        "steps": "jsonb",\n    },')
sub(v3, '"conversations.title",\n', '"conversations.title",\n    "conversations.deleted_at",\n    "messages.steps",\n    "users.display_name",\n')
sub(v3, '"messages.retrieval_degraded": "false",\n', '"messages.retrieval_degraded": "false",\n    "messages.created_at": "now()",\n')
sub(v3, '"feedback": {"PK (tenant_id, id)"},', '"feedback": {"PK (tenant_id, id)", "(tenant_id, user_id, message_id)"},')
leak = "backend/tests/integration/test_leak_matrix.py"
sub(
    leak,
    '        for table in (*SUBJECT_TABLES, "outbox"):\n            await db.execute(*insert_sql(table, row_for(table, a)))\n',
    '        rows = {table: row_for(table, a) for table in (*SUBJECT_TABLES, "outbox")}\n'
    "        # One feedback row per user and message (0009): the new row points at the new message.\n"
    '        rows["feedback"]["message_id"] = rows["messages"]["id"]\n'
    "        for table, row in rows.items():\n"
    "            await db.execute(*insert_sql(table, row))\n",
)
sub("tests/compose/check_compose.sh", '[ "$version" = "0008" ]', '[ "$version" = "0009" ]')
sub("backend/tests/docker/check_image.sh", '[ "$version" = "0008" ]', '[ "$version" = "0009" ]')
print("patched")
