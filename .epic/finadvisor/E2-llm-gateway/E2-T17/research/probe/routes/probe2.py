"""E2-T17 probe 2: score as an enum that stays strict, and the unit-app app.state.db trap."""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from typing import Annotated, Any, Literal

for _k in (
    "DB_HOST DB_NAME DB_USER DB_PASSWORD KONG_LLM_API_KEY "
    "FA_OWNER_PASSWORD FA_APP_PASSWORD FA_WORKER_PASSWORD FA_EVAL_PASSWORD"
).split():
    os.environ.setdefault(_k, "unit-" + _k.lower().replace("_", "-"))
os.environ.setdefault("DB_POOL_SIZE", "5")
os.environ.setdefault("DB_STATEMENT_TIMEOUT_MS", "30000")

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, BeforeValidator, ConfigDict

from src.api.chat import ChatRoute
from src.auth.principal import Principal, get_principal, get_principal_session
from src.config import Settings
from src.main import create_app
from tests.chat_pipeline.support import PRINCIPAL, FakeDb


def _whole(value: object) -> object:
    if type(value) is not int:
        raise ValueError("not an integer")
    return value


class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    score: Annotated[Literal[-1, 1], BeforeValidator(_whole)]


for raw in ("-1", "1", "0", "2", "1.0", "true", "false", '"1"', "null"):
    try:
        print(raw, "OK", repr(FeedbackIn.model_validate({"score": json.loads(raw)}).score))
    except ValueError as exc:
        print(raw, "refused", type(exc).__name__)
print("schema:", FeedbackIn.model_json_schema()["properties"]["score"])

router = APIRouter(prefix="/v1", route_class=ChatRoute)


@router.post("/probe", status_code=204)
async def probe(
    body: FeedbackIn,
    principal: Principal = Depends(get_principal),
    db: Any = Depends(get_principal_session),
) -> None:
    return None


async def main() -> None:
    app = create_app()
    app.include_router(router)
    app.state.settings = Settings(_env_file=None)  # type: ignore[call-arg]
    app.dependency_overrides[get_principal] = lambda: PRINCIPAL
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for label in ("no app.state.db", "app.state.db = FakeDb()"):
            for score in (0, 1):
                response = await client.post("/v1/probe", json={"score": score})
                print(label, "score", score, "->", response.status_code, response.text[:80])
            app.state.db = FakeDb()


asyncio.run(main())
