"""E2-T13 D20: bytes of the real request bodies and their USD bound. No network, no DB.

Run from the worktree's backend/:  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. poetry run python <this file>
"""

from __future__ import annotations

import asyncio
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import httpx

from src.config import Settings
from src.llm_gateway import gateway as gw
from src.llm_gateway.budget import turn_amount_usd
from src.llm_gateway.meter import cost_usd
from src.llm_gateway.openai_adapter import build_body
from src.llm_gateway.types import ANSWER_SCHEMA, GatewayMessage, GatewayPassage, GatewayRequest
from src.pii.fallback import RegexRedactor
from src.retrieval.embeddings import EmbedClient, InMemoryEmbeddingCache
from src.retrieval.rerank import LunaRerankClient

S = Settings(_env_file=None)
POLICY = gw.load_static_policy()
ID = UUID(int=1)
CHUNK = 2048  # ASSUMPTION: 512 tokens x 4 bytes


def enc(body: dict) -> bytes:
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def text(n: int, unit: str = "The adviser must disclose conflicts. ") -> str:
    return (unit * (n // len(unit) + 1))[:n]


def usd(model: str, tokens: int, out: int) -> Decimal:
    return cost_usd("openai", model, tokens, 0, tokens, out)


def row(name: str, body: dict, model: str, out: int) -> Decimal:
    b = enc(body)
    sent = httpx.Request("POST", "http://x", json=body).content
    n, third = len(b), (len(b) + 2) // 3
    full = usd(model, n, out)
    print(f"{name}: bytes={n} httpx_bytes={len(sent)} third={third} "
          f"usd_bytes={full} usd_third={usd(model, third, out)}")
    return full


def answer(history: list, passages: int, chunk: int, question: str, role: str = "answer") -> dict:
    req = GatewayRequest(
        request_id=str(ID), tenant_id=ID, turn_id=ID, role=role,
        model=S.answer_model if role == "answer" else S.degrade_model,
        system=POLICY, messages=history,
        passages=[
            GatewayPassage(label=f"S{i}", chunk_id=UUID(int=i), doc_version=ID,
                           title="17 CFR Part 275 - Investment Advisers Act rules",
                           section_path="Part 275 > 275.206(4)-1 > (a)(1)", text=text(chunk))
            for i in range(1, passages + 1)
        ],
        question=question, as_of=date(2026, 12, 31),
        max_completion_tokens=S.answer_max_completion_tokens,
        prompt_version=gw.PROMPT_VERSION, jurisdiction="CA, US, UK, EU",
    )
    return build_body(req, S)


class Capture:
    def __init__(self) -> None:
        self.body: dict = {}

    async def post_json(self, role: str, body: dict, timeout_s: float) -> dict:
        self.body = body
        raise ValueError("captured")


async def rerank_body(question: str, docs: list[str]) -> dict:
    cap = Capture()
    try:
        await LunaRerankClient(cap, S).rerank(question, docs)
    except Exception:
        pass
    return cap.body


async def embed_body(question: str) -> dict:
    cap = Capture()
    try:
        await EmbedClient(S, cap, InMemoryEmbeddingCache()).embed([question])
    except Exception:
        pass
    return cap.body


async def main() -> None:
    q_short = "What must an adviser disclose about conflicts of interest?"
    q16 = text(S.request_max_bytes)
    q_ctl = "\x01" * S.request_max_bytes
    redact = RegexRedactor().redact
    q_red = redact(text(S.request_max_bytes, "a@b.co ")).redacted_text

    print(f"policy_file_bytes={len(Path(gw.__file__).with_name('prompts').joinpath(gw.PROMPT_VERSION + '.md').read_bytes())}")
    print(f"schema_bytes={len(enc(ANSWER_SCHEMA))}")
    print(f"models={S.answer_model},{S.degrade_model},{S.rerank_model},{S.embed_model} "
          f"out={S.answer_max_completion_tokens} turn_amount={turn_amount_usd(S)} "
          f"q_redacted_bytes={len(q_red.encode())}")

    hist = [
        m for _ in range(4)
        for m in (GatewayMessage(role="user", content=q16),
                  GatewayMessage(role="assistant", content=text(4800)))
    ]
    hist_red = [
        m for _ in range(4)
        for m in (GatewayMessage(role="user", content=q_red),
                  GatewayMessage(role="assistant", content=text(4800)))
    ]
    hist_ctl = [
        m for _ in range(4)
        for m in (GatewayMessage(role="user", content=q_ctl),
                  GatewayMessage(role="assistant", content=text(4800)))
    ]
    for role in ("answer", "degrade"):
        model = S.answer_model if role == "answer" else S.degrade_model
        out = S.answer_max_completion_tokens
        row(f"{role} smallest", answer([], 1, 16, "q?", role), model, out)
        row(f"{role} usual", answer([], 6, CHUNK, q_short, role), model, out)
        row(f"{role} largest", answer(hist, 6, CHUNK, q16, role), model, out)
        row(f"{role} largest_redacted", answer(hist_red, 6, CHUNK, q_red, role), model, out)
        row(f"{role} largest_ctl", answer(hist_ctl, 6, CHUNK, q_ctl, role), model, out)

    for name, q in (("usual", q_short), ("largest", q16), ("largest_redacted", q_red),
                    ("largest_ctl", q_ctl)):
        docs = [text(CHUNK)] * S.rerank_candidates
        r = row(f"rerank {name}", await rerank_body(q, docs), S.rerank_model, 1000)
        e = row(f"embed1 {name}", await embed_body(q), S.embed_model, 0)
        total = 3 * e + r
        print(f"  embed3+rerank {name}: usd={total} left_of_0.015={Decimal('0.015') - total}")
        empty = len(enc(await rerank_body(q, [""] * S.rerank_candidates)))
        room = (Decimal("0.015") - 3 * e - usd(S.rerank_model, empty, 1000)) / Decimal("0.125e-6")
        print(f"  break_even_chunk_bytes {name}: empty_rerank_bytes={empty} "
              f"per_chunk={int(room / S.rerank_candidates)}")


asyncio.run(main())
