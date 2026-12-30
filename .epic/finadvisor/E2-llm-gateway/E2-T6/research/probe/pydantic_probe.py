"""Probe: Pydantic facts for the installed version. Not product code."""

from __future__ import annotations

import typing
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

import pydantic
import pydantic_core
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

print("pydantic", pydantic.VERSION, "core", pydantic_core.__version__)


def run(label, fn):
    try:
        print(f"{label}: OK {fn()!r}"[:300])
    except ValidationError as e:
        print(f"{label}: ValidationError {[(x['type'], x['loc']) for x in e.errors()]}"[:300])
    except BaseException as e:  # probe
        print(f"{label}: {type(e).__name__} {str(e)[:150]!r}")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Citation(Strict):
    source: Literal["S1", "S2", "S3", "S4", "S5", "S6"]
    quote: str


class Sentence(Strict):
    text: str
    citations: list[Citation]


good = {"text": "t", "citations": [{"source": "S1", "quote": "q"}]}
print("== strict sentence model")
run("dict with nested dicts", lambda: Sentence.model_validate(good))
run("extra key top", lambda: Sentence.model_validate({**good, "x": 1}))
run("extra key citation", lambda: Sentence.model_validate({"text": "t", "citations": [{"source": "S1", "quote": "q", "x": 1}]}))
run("missing key", lambda: Sentence.model_validate({"text": "t"}))
run("text int", lambda: Sentence.model_validate({**good, "text": 1}))
run("text bytes", lambda: Sentence.model_validate({**good, "text": b"t"}))
run("text null", lambda: Sentence.model_validate({**good, "text": None}))
run("citations null", lambda: Sentence.model_validate({**good, "citations": None}))
run("citations tuple", lambda: Sentence.model_validate({**good, "citations": ()}))
for bad in ["S7", "s1", "S1 ", 1]:
    run(f"source {bad!r}", lambda bad=bad: Sentence.model_validate({"text": "t", "citations": [{"source": bad, "quote": "q"}]}))
run("reversed key order accepted?", lambda: Sentence.model_validate({"citations": [], "text": "t"}))
run("lone surrogate validates?", lambda: Sentence.model_validate({"text": "\ud83d", "citations": []}))
run("lone surrogate dump_json", lambda: Sentence.model_validate({"text": "\ud83d", "citations": []}).model_dump_json())
run("lone surrogate in quote", lambda: Citation.model_validate({"source": "S1", "quote": "a\udc00"}))


class B(Strict):
    ok: bool
    n: int = 0
    f: float = 0.0


print("== strict bool/int")
for v in [True, 1, 0, "true", "false", None]:
    run(f"bool from {v!r}", lambda v=v: B.model_validate({"ok": v}))
run("int from True", lambda: B.model_validate({"ok": True, "n": True}))
print("== model_validate_json")
run("duplicate key", lambda: Sentence.model_validate_json('{"text":"a","text":"b","citations":[]}'))
run("NaN float", lambda: B.model_validate_json('{"ok":true,"f":NaN}'))


class T(Strict):
    items: tuple[int, ...]
    turn_id: UUID
    as_of: date


print("== strict python mode on tuple/uuid/date")
u = UUID(int=1)
run("list for tuple", lambda: T.model_validate({"items": [1], "turn_id": u, "as_of": date(2026, 1, 1)}))
run("str for uuid and date", lambda: T.model_validate({"items": (1,), "turn_id": str(u), "as_of": "2026-01-01"}))


class Lax(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    items: list[int]


print("== frozen")
x = Lax(items=[1])
run("assign", lambda: setattr(x, "items", []))
run("mutate list in frozen model", lambda: (x.items.append(2), x.items)[1])


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Delta(Base):
    type: Literal["delta"] = "delta"
    text: str
    sentence: int
    citation_count: int


class Done(Base):
    type: Literal["done"] = "done"
    stop_reason: Literal["stop", "refusal", "length", "retrieval_only"]


Event = Annotated[Delta | Done, Field(discriminator="type")]
A = TypeAdapter(Event)
print("== discriminated union")
run("delta", lambda: A.validate_python({"type": "delta", "text": "a", "sentence": 0, "citation_count": 0}))
run("unknown tag", lambda: A.validate_python({"type": "nope"}))
run("no tag", lambda: A.validate_python({"stop_reason": "stop"}))
run("extra", lambda: A.validate_python({"type": "done", "stop_reason": "stop", "x": 1}))
run("instance passthrough", lambda: A.validate_python(Done(stop_reason="stop")))
run("assign type", lambda: setattr(Done(stop_reason="stop"), "type", "delta"))
members = typing.get_args(typing.get_args(Event)[0])
run("field order by tag", lambda: {m.model_fields["type"].default: list(m.model_fields) for m in members})


class Child(Delta):
    extra_one: int = 0


run("inherited order", lambda: list(Child.model_fields))
run("dump order", lambda: list(Delta(text="a", sentence=0, citation_count=0).model_dump()))
