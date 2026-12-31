"""E2-T17 research probe: HTTP layer behaviour with the locked packages. No Docker, no network.

Run: cd <worktree>/backend && PYTHONPATH=. poetry run python <this file>
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import os
import random
import time
import uuid
from datetime import UTC, datetime
from importlib.metadata import version
from types import SimpleNamespace
from typing import Annotated, Any, Literal

for _k, _v in {
    "DB_HOST": "db.test.invalid",
    "DB_NAME": "x",
    "DB_USER": "x",
    "DB_PASSWORD": "x",
    "DB_POOL_SIZE": "5",
    "DB_STATEMENT_TIMEOUT_MS": "30000",
    "KONG_LLM_API_KEY": "unit-kong-llm-key",
    "FA_OWNER_PASSWORD": "unit-a",
    "FA_APP_PASSWORD": "unit-b",
    "FA_WORKER_PASSWORD": "unit-c",
    "FA_EVAL_PASSWORD": "unit-d",
}.items():
    os.environ.setdefault(_k, _v)

import httpx
from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, ConfigDict, Field, StrictInt, TypeAdapter, field_validator
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from src.api.chat import ChatRoute
from src.auth.principal import Principal, get_principal, get_principal_session, scope_session
from src.chat_pipeline.sse_schema import Citation, Status
from src.config import Settings
from src.errors import ApiError
from src.main import create_app
from src.pii.fallback import RegexRedactor

PRINCIPAL = Principal(uuid.uuid4(), uuid.uuid4(), "s", "advisor", 2, ("US",), "ca-1")


def section(name: str) -> None:
    print(f"\n=== {name}", flush=True)


section("versions")
for package in ("fastapi", "starlette", "pydantic", "pydantic-core", "sqlalchemy", "httpx"):
    print(package, version(package))


# ---------------------------------------------------------------- strict score
section("score declarations (OK = accepted, with the value and type it becomes)")
VALUES = [-1, 1, 0, 2, 1.0, -1.0, 1.5, True, False, "1", "-1", None]


def _not_zero(value: int) -> int:
    if value == 0:
        raise ValueError("zero")
    return value


from pydantic import AfterValidator  # noqa: E402

DECLARATIONS: dict[str, Any] = {
    "Literal[-1,1]": Literal[-1, 1],
    "Literal[-1,1]+Field(strict=True)": Annotated[Literal[-1, 1], Field(strict=True)],
    "StrictInt+ge/le+nonzero": Annotated[StrictInt, Field(ge=-1, le=1), AfterValidator(_not_zero)],
    "int strict+ge/le+nonzero": Annotated[
        int, Field(strict=True, ge=-1, le=1), AfterValidator(_not_zero)
    ],
}
for name, declared in DECLARATIONS.items():
    print("--", name)
    try:
        adapter = TypeAdapter(declared)
    except Exception as exc:  # noqa: BLE001
        print("   cannot build:", type(exc).__name__, str(exc)[:200])
        continue
    for value in VALUES:
        try:
            out = adapter.validate_python(value)
            print(f"   {value!r}: OK {out!r} {type(out).__name__}")
        except Exception as exc:  # noqa: BLE001
            print(f"   {value!r}: refused {type(exc).__name__}")


# ---------------------------------------------------------------- the HTTP cases
class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str | None
    retryable: bool


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    score: Annotated[StrictInt, Field(ge=-1, le=1), AfterValidator(_not_zero)]
    comment: str | None = Field(default=None, max_length=2000)

    @field_validator("comment")
    @classmethod
    def _storable(cls, value: str | None) -> str | None:
        if value is not None:
            value.encode()
            if "\0" in value:
                raise ValueError("NUL character")
        return value


class NoValidator(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)


section("comment without our validator: does pydantic itself refuse NUL or a lone surrogate?")
for raw in ('{"comment":"a\\u0000b"}', '{"comment":"a\\ud800b"}'):
    try:
        got = NoValidator.model_validate(json.loads(raw)).comment
        print(raw, "-> accepted", repr(got))
    except Exception as exc:  # noqa: BLE001
        print(raw, "-> refused", type(exc).__name__, str(exc).splitlines()[1:3])


ERRORS: dict[int | str, dict[str, Any]] = {
    code: {"model": ErrorEnvelope} for code in (401, 404, 421, 422, 429, 503)
}
router = APIRouter(prefix="/v1", route_class=ChatRoute, responses=ERRORS)


@router.post(
    "/messages/{message_id}/feedback", operation_id="create_feedback", status_code=204
)
async def feedback(
    message_id: uuid.UUID, body: FeedbackIn, principal: Principal = Depends(get_principal)
) -> None:
    if body.comment == "dberror":
        raise OperationalError("SELECT MARKER", {}, Exception("MARKER"))
    if body.comment == "guard":
        raise ApiError(503, "GUARD_ERROR", "The text could not be checked.")


@router.get("/conversations", operation_id="list_conversations")
async def listing(
    cursor: str | None = Query(default=None, max_length=200),
    principal: Principal = Depends(get_principal),
) -> dict[str, str | None]:
    return {"cursor": cursor}


@router.delete(
    "/conversations/{conversation_id}",
    operation_id="delete_conversation",
    status_code=204,
    response_class=Response,
)
async def delete(conversation_id: uuid.UUID, principal: Principal = Depends(get_principal)) -> None:
    return None


class Steps(BaseModel):
    title: str | None
    steps: list[Status] | None
    citations: list[Citation]
    created_at: datetime


STORED_STEP = {"stage": "searching", "state": "done", "duration_ms": 3, "facts": {"cached": False}}
STORED_SKIP = {"stage": "answering", "state": "skipped", "duration_ms": 0}


def _steps() -> Steps:
    return Steps(
        title=None,
        steps=[STORED_STEP, STORED_SKIP],
        citations=[],
        created_at=datetime(2026, 1, 2, 3, 4, 5, 6, tzinfo=UTC),
    )


@router.get("/steps-plain", operation_id="steps_plain")
async def steps_plain() -> Steps:
    return _steps()


@router.get("/steps-unset", operation_id="steps_unset", response_model_exclude_unset=True)
async def steps_unset() -> Steps:
    return _steps()


def build() -> Any:
    app = create_app()
    app.include_router(router)
    app.state.settings = Settings(_env_file=None)  # type: ignore[call-arg]
    app.state.auth = object()  # configured, so "no token" is 401 and not 503
    return app


GOOD = {"score": 1}
MID = str(uuid.uuid4())
JSON = {"content-type": "application/json"}
FB = f"/v1/messages/{MID}/feedback"


async def cases(client: httpx.AsyncClient, label: str, rows: list[tuple[str, dict[str, Any]]]) -> None:
    for name, kwargs in rows:
        method = kwargs.pop("method", "POST")
        url = kwargs.pop("url", FB)
        response = await client.request(method, url, **kwargs)
        body = response.text
        leak = " LEAK" if "MARKER" in body else ""
        print(f"[{label}] {name}: {response.status_code} {body[:150]}{leak}")


async def http() -> None:
    app = build()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        section("no token: what comes first, 401 or 422?")
        await cases(
            client,
            "anon",
            [
                ("valid", {"json": GOOD}),
                ("broken JSON", {"content": b'{"score":', "headers": JSON}),
                ("bad path uuid", {"json": GOOD, "url": "/v1/messages/nope/feedback"}),
                ("unknown field", {"json": {**GOOD, "x": 1}}),
                ("score 0", {"json": {"score": 0}}),
                ("long cursor", {"method": "GET", "url": "/v1/conversations?cursor=" + "a" * 201}),
                ("Basic scheme", {"json": GOOD, "headers": {"Authorization": "Basic eDp5"}}),
            ],
        )
        app.dependency_overrides[get_principal] = lambda: PRINCIPAL
        section("signed in")
        await cases(
            client,
            "user",
            [
                ("valid", {"json": GOOD}),
                ("bad path uuid", {"json": GOOD, "url": "/v1/messages/nope/feedback"}),
                ("unknown field", {"json": {**GOOD, "x": "MARKER"}}),
                ("score 0", {"json": {"score": 0}}),
                ('score "1"', {"json": {"score": "1"}}),
                ("score 1.0", {"content": b'{"score":1.0}', "headers": JSON}),
                ("score true", {"json": {"score": True}}),
                ("score missing", {"json": {}}),
                ("comment 2000", {"json": {**GOOD, "comment": "a" * 2000}}),
                ("comment 2001", {"json": {**GOOD, "comment": "a" * 2001}}),
                ("comment 2000 astral", {"json": {**GOOD, "comment": "\U0001f600" * 2000}}),
                ("comment NUL", {"content": rb'{"score":1,"comment":"MARKER\u0000"}', "headers": JSON}),
                ("lone surrogate", {"content": rb'{"score":1,"comment":"MARKER\ud800"}', "headers": JSON}),
                ("broken JSON", {"content": b'{"score":1,"comment":"MARKER', "headers": JSON}),
                ("not utf-8", {"content": b'{"score":1,"comment":"\xff"}', "headers": JSON}),
                ("deep nesting", {"content": b"[" * 8000, "headers": JSON}),
                ("array body", {"json": [1]}),
                ("empty body", {"content": b"", "headers": JSON}),
                ("no content-type", {"content": b'{"score":1}'}),
                ("text/plain", {"content": b'{"score":1}', "headers": {"content-type": "text/plain"}}),
                ("body over 16 KB", {"json": {**GOOD, "comment": "a" * 17000}}),
                ("database error", {"json": {**GOOD, "comment": "dberror"}}),
                ("ApiError 503", {"json": {**GOOD, "comment": "guard"}}),
                ("long cursor", {"method": "GET", "url": "/v1/conversations?cursor=" + "a" * 201}),
                ("empty cursor", {"method": "GET", "url": "/v1/conversations?cursor="}),
                ("delete", {"method": "DELETE", "url": f"/v1/conversations/{MID}"}),
                ("delete bad uuid", {"method": "DELETE", "url": "/v1/conversations/nope"}),
                ("steps plain", {"method": "GET", "url": "/v1/steps-plain"}),
                ("steps exclude_unset", {"method": "GET", "url": "/v1/steps-unset"}),
            ],
        )
        for url in ("/v1/steps-plain", "/v1/steps-unset"):
            got = (await client.get(url)).json()
            print(url, "steps equal stored:", got["steps"] == [STORED_STEP, STORED_SKIP], got)
        response = await client.delete(f"/v1/conversations/{MID}")
        print("204 headers:", dict(response.headers), "body:", response.content)
        response = await client.post(FB, json=GOOD)
        print("204 (no response_class) headers:", dict(response.headers), "body:", response.content)

    section("openapi")
    spec = app.openapi()
    for path, item in spec["paths"].items():
        if "feedback" in path or path == "/v1/conversations/{conversation_id}":
            for method, operation in item.items():
                print(method, path, operation["operationId"], "security:", operation.get("security"))
                for code, res in operation["responses"].items():
                    schema = res.get("content", {}).get("application/json", {}).get("schema")
                    print("    ", code, res.get("description"), schema)
    print("securitySchemes:", spec["components"].get("securitySchemes"))
    print("schema names:", sorted(spec["components"]["schemas"]))


# ---------------------------------------------------------------- session timing
section("get_principal_session: order of commit, response and dependency exit")


async def timing() -> None:
    log: list[str] = []
    fail = {"commit": False}

    class Fake:
        def __init__(self) -> None:
            self.sync_session = Session()

        async def commit(self) -> None:
            log.append("commit")
            if fail["commit"]:
                raise OperationalError("COMMIT", {}, Exception("lost"))

    @contextlib.asynccontextmanager
    async def maker() -> Any:
        log.append("open")
        try:
            yield Fake()
        finally:
            log.append("close (rollback of the rest)")

    async def commit_on_exit(db: Any = Depends(get_principal_session)) -> Any:
        yield db
        await db.commit()

    probe = APIRouter(prefix="/v1", route_class=ChatRoute)

    @probe.post("/in-handler", status_code=204)
    async def in_handler(db: Any = Depends(get_principal_session)) -> None:
        await db.commit()
        log.append("handler returns")

    @probe.post("/in-exit", status_code=204)
    async def in_exit(db: Any = Depends(commit_on_exit)) -> None:
        log.append("handler returns")

    app = create_app()
    app.include_router(probe)
    app.state.settings = Settings(_env_file=None)  # type: ignore[call-arg]
    app.state.db = maker
    app.dependency_overrides[get_principal] = lambda: PRINCIPAL

    async def recording(scope: Any, receive: Any, send: Any) -> None:
        async def tracked(message: Any) -> None:
            log.append(message["type"] + " " + str(message.get("status", "")))
            await send(message)

        await app(scope, receive, tracked)

    transport = httpx.ASGITransport(app=recording, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for url in ("/v1/in-handler", "/v1/in-exit"):
            for failing in (False, True):
                fail["commit"] = failing
                log.clear()
                response = await client.post(url)
                print(url, "commit fails" if failing else "commit ok", "->", response.status_code, log)


def after_begin() -> None:
    section("scope_session: after_begin on a second transaction (real function, sqlite stand-in)")
    engine = create_engine("sqlite://")
    event.listen(engine, "connect", lambda dbapi, _: dbapi.create_function("set_config", 3, lambda *a: a[1]))
    seen: list[str] = []
    event.listen(engine, "before_cursor_execute", lambda *a: seen.append(a[2].split("(")[0][:20]))
    session = Session(engine)
    scope_session(SimpleNamespace(sync_session=session), PRINCIPAL)  # type: ignore[arg-type]
    session.execute(text("SELECT 1"))
    session.commit()
    session.execute(text("SELECT 2"))
    session.commit()
    print(seen)


# ---------------------------------------------------------------- cursor
def encode_cursor(at: datetime, row_id: uuid.UUID) -> str:
    raw = json.dumps([at.isoformat(), str(row_id)])
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        at_text, id_text = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
        at = datetime.fromisoformat(at_text)
        if at.tzinfo is None:
            raise ValueError("naive")
        return at.astimezone(UTC), uuid.UUID(id_text)
    except (ValueError, TypeError, AttributeError, OverflowError, RecursionError) as exc:
        raise ApiError(422, "INVALID_REQUEST", "The request is not valid.") from exc


def cursor() -> None:
    section("cursor")
    at, row = datetime(2026, 12, 31, 23, 59, 59, 999999, tzinfo=UTC), uuid.uuid4()
    made = encode_cursor(at, row)
    print("length", len(made), "round trip", decode_cursor(made) == (at, row))

    def b(value: Any) -> str:
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode()

    bad: dict[str, str] = {
        "empty": "",
        "bad base64": "@@@",
        "bad padding": "abc",
        "non-ascii": "\u00e9\u00e9\u00e9\u00e9",
        "not utf-8": base64.urlsafe_b64encode(b"\xff\xfe\x00").decode(),
        "bad JSON": base64.urlsafe_b64encode(b"{").decode(),
        "number": b(1),
        "null": b(None),
        "object": b({"a": 1, "b": 2}),
        "one item": b(["x"]),
        "ints": b([1, 2]),
        "nulls": b([None, None]),
        "int id": b([at.isoformat(), 5]),
        "null id": b([at.isoformat(), None]),
        "naive date": b(["2026-01-01T00:00:00", str(row)]),
        "date only": b(["2026-01-01", str(row)]),
        "year 99999": b(["99999-01-01T00:00:00+00:00", str(row)]),
        "under year 1 in UTC": b(["0001-01-01T00:00:00+14:00", str(row)]),
        "over year 9999 in UTC": b(["9999-12-31T23:59:59-14:00", str(row)]),
        "NUL in date": b(["2026-01-01T00:00:00+00:00\0", str(row)]),
        "NUL in id": b([at.isoformat(), str(row) + "\0"]),
        "surrogate in id": b([at.isoformat(), "\ud800"]),
        "deep nesting": base64.urlsafe_b64encode(b"[" * 100_000).decode(),
        "5000 digits": base64.urlsafe_b64encode(b"1" * 5000).decode(),
    }
    for name, value in bad.items():
        try:
            out = decode_cursor(value)
            print(f"{name}: ACCEPTED {out}")
        except ApiError as exc:
            print(f"{name}: 422 ({type(exc.__cause__).__name__})")
        except BaseException as exc:  # noqa: BLE001
            print(f"{name}: ESCAPED {type(exc).__name__}: {exc}")
    random.seed(1)
    atoms: list[Any] = [None, True, 1, -1, 1.5, "", "x", "1", [], {}, str(row), at.isoformat()]
    escaped = 0
    for _ in range(20000):
        if random.random() < 0.5:
            value = b([random.choice(atoms) for _ in range(random.randint(0, 3))])
        else:
            value = base64.urlsafe_b64encode(random.randbytes(random.randint(0, 80))).decode()
        try:
            decode_cursor(value)
        except ApiError:
            pass
        except BaseException as exc:  # noqa: BLE001
            escaped += 1
            print("fuzz escaped", type(exc).__name__, value)
            break
    print("fuzz escaped:", escaped)


# ---------------------------------------------------------------- redactor
def redactor() -> None:
    section("redactor: output length and time for inputs of at most 2000 characters")
    inputs = {
        "empty": "",
        "emails": ("a@b.co " * 300)[:2000],
        "8 digits": ("12345678 " * 300)[:2000],
        "digits only": "1" * 2000,
        "email backtracking": ("a@" + "a." * 1000)[:2000],
        "dots": "." * 2000,
        "word-at": ("a." * 1000)[:1999] + "@",
    }
    for name, value in inputs.items():
        start = time.perf_counter()
        out = RegexRedactor().redact(value).redacted_text
        ms = (time.perf_counter() - start) * 1000
        print(f"{name}: in {len(value)} out {len(out)} {ms:.1f} ms")


cursor()
redactor()
after_begin()
asyncio.run(timing())
asyncio.run(http())
