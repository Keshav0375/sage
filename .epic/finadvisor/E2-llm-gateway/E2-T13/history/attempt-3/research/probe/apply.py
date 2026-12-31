"""Apply the proposed edits to a COPY of the repo: `apply.py <copy> red|green`.

red: src/db/rls.py only (with 0010 copied in, the merged tests show what breaks).
green: the proposed edits of the merged tests.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
assert "scratchpad" in str(ROOT), "only a scratchpad copy"
BACKEND = ROOT / "backend"


def sub(path: str, old: str, new: str, count: int = 1) -> None:
    file = BACKEND / path
    text = file.read_text()
    assert text.count(old) == count, (path, old, text.count(old))
    file.write_text(text.replace(old, new))


def red() -> None:
    sub(
        "src/db/rls.py",
        '    "llm_ledger": ("read", "insert"),\n',
        '    "llm_ledger": ("read", "insert", "read_worker", "insert_worker", "insert_eval"),\n'
        '    "tenant_budget": _SHARED,\n'
        '    "budget_reservation": _SHARED,\n',
    )


def green() -> None:
    sub("tests/test_migrations.py", 'HEAD = "0009"', 'HEAD = "0010"')

    schema = "tests/integration/test_v3_schema.py"
    sub(
        schema,
        '        "llm_egress_ack": "boolean",\n    },\n',
        '        "llm_egress_ack": "boolean",\n        "monthly_budget_usd": "numeric(12,6)",\n'
        "    },\n"
        '    "tenant_budget": {"tenant_id": "uuid", "month": "date", "used_usd": "numeric(12,6)"},\n'
        '    "budget_reservation": {\n'
        '        "turn_id": "uuid",\n'
        '        "tenant_id": "uuid",\n'
        '        "month": "date",\n'
        '        "amount_usd": "numeric(12,6)",\n'
        '        "created_at": TS,\n'
        "    },\n",
    )
    sub(
        schema,
        '    "feedback": {"PK (tenant_id, id)", "(tenant_id, user_id, message_id)"},\n',
        '    "feedback": {"PK (tenant_id, id)", "(tenant_id, user_id, message_id)"},\n'
        '    "tenant_budget": {"PK (tenant_id, month)"},\n'
        '    "budget_reservation": {"PK (turn_id)"},\n',
    )
    sub(
        schema,
        '    "eval_scores.created_at": "now()",\n',
        '    "eval_scores.created_at": "now()",\n'
        '    "tenants.monthly_budget_usd": "0",\n'
        '    "tenant_budget.used_usd": "0",\n'
        '    "budget_reservation.created_at": "now()",\n',
    )
    sub(schema, "assert len(COLUMNS) == 18", "assert len(COLUMNS) == 20")

    support = "tests/integration/rls_support.py"
    sub(
        support,
        '    "eval_scores",\n    "feedback",\n)\n_EXTRA_ROWS',
        '    "eval_scores",\n    "feedback",\n    "tenant_budget",\n    "budget_reservation",\n'
        ")\n_EXTRA_ROWS",
    )
    sub(
        support,
        '    "eval_scores",\n    "feedback",\n)\n\n\n@dataclass',
        '    "eval_scores",\n    "feedback",\n    "tenant_budget",\n    "budget_reservation",\n'
        ")\n\n\n@dataclass",
    )
    sub(
        support,
        '        "outbox": {\n',
        '        "tenant_budget": {"tenant_id": tenant, "month": date(2026, 1, 1)},\n'
        '        "budget_reservation": {\n'
        '            "turn_id": uuid.uuid4(),\n'
        '            "tenant_id": tenant,\n'
        '            "month": date(2026, 1, 1),\n'
        '            "amount_usd": Decimal("0.015"),\n'
        "        },\n"
        '        "outbox": {\n',
    )
    sub(
        support,
        "from dataclasses import dataclass\n",
        "from dataclasses import dataclass\nfrom datetime import date\nfrom decimal import Decimal\n",
    )

    matrix = "tests/integration/test_leak_matrix.py"
    sub(
        matrix,
        '            "fa_app": {*SUBJECT_TABLES, "outbox", "users"},\n',
        '            "fa_app": {*SUBJECT_TABLES, *BUDGET_TABLES, "outbox", "users"},\n',
    )
    sub(matrix, '            "fa_eval": set(),\n', '            "fa_eval": set(BUDGET_TABLES),\n')
    sub(
        matrix,
        'SUBJECT_TABLES = ("conversations", "messages", "turn_events", "feedback")\n',
        'SUBJECT_TABLES = ("conversations", "messages", "turn_events", "feedback")\n'
        'BUDGET_TABLES = ("tenant_budget", "budget_reservation")\n',
    )

    sub(
        "tests/integration/test_rls_roles.py",
        '    ]\n    return {\n        f"{role} {privilege} {name}"',
        "        *(\n"
        '            (role, privilege, "tenant_budget budget_reservation")\n'
        '            for role in ("fa_app", "fa_worker", "fa_eval")\n'
        '            for privilege in ("SELECT", "INSERT", "UPDATE")\n'
        "        ),\n"
        '        ("fa_app", "DELETE", "budget_reservation"),\n'
        '        ("fa_worker", "DELETE", "budget_reservation"),\n'
        '        ("fa_eval", "DELETE", "budget_reservation"),\n'
        '        ("fa_worker", "SELECT", "tenants.monthly_budget_usd llm_ledger"),\n'
        '        ("fa_worker", "INSERT", "llm_ledger"),\n'
        '        ("fa_eval", "INSERT", "llm_ledger"),\n'
        '    ]\n    return {\n        f"{role} {privilege} {name}"',
    )


{"red": red, "green": green}[sys.argv[2]]()
print("applied", sys.argv[2])
