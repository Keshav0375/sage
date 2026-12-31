"""Review probe E2-T13: bytes measured vs bytes sent, and reserved vs worst case per call."""
import json, uuid
from datetime import date
from decimal import Decimal as D, ROUND_CEILING
import httpx
from src.config import Settings
from src.llm_gateway.budget import turn_amount_usd
from src.llm_gateway.meter import worst_case_usd
from src.llm_gateway.openai_adapter import build_body
from src.llm_gateway.gateway import load_static_policy, PROMPT_VERSION
from src.llm_gateway.types import GatewayRequest, GatewayPassage, GatewayMessage
from src.retrieval.rerank import rerank_body
from src.pii.fallback import RegexRedactor

s = Settings(_env_file=None)
P = {"answer": (D("1.25"), D(5)), "aux": (D("0.125"), D("0.5")), "emb": (D("0.02"), D(0))}
ceil6 = lambda v: v.quantize(D("0.000001"), rounding=ROUND_CEILING)
enc = lambda b: json.dumps(b, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
sent = lambda b: httpx.Request("POST", "http://kong/llm/x", json=b).content
mine = lambda role, b: (len(sent(b)) * P[role][0] + b.get("max_completion_tokens", 0) * P[role][1]).scaleb(-6)

def bodies(q, docs, history, k=15):
    ps = [GatewayPassage(label=f"S{i+1}", chunk_id=uuid.uuid4(), doc_version=uuid.uuid4(), title="Custody rules é",
                         section_path=f"{i}.1", text=t) for i, t in enumerate(docs[:6])]
    req = GatewayRequest(request_id="r", tenant_id=uuid.uuid4(), turn_id=uuid.uuid4(), role="answer", model=s.answer_model,
                         system=load_static_policy(), messages=history, passages=ps, question=q, as_of=date(2026,1,1),
                         prompt_version=PROMPT_VERSION, jurisdiction="CA")
    emb = {"model": s.embed_model, "input": [q], "dimensions": s.embed_dim}
    return emb, rerank_body(q, docs[:k], s), build_body(req, s)

nasty = "é€😀 \u2028\u2029\x01\x07\x1f\x7f\"\\/\n\t"
for name, b in zip(("embed", "rerank", "answer"), bodies(nasty, [nasty]*6, [GatewayMessage(role="user", content=nasty)])):
    print("bytes", name, len(enc(b)), len(sent(b)), "identical" if enc(b) == sent(b) else "DIFFERENT")

short = "a@b.co " * (16384 // 7)
print("redaction: question bytes", len(short.encode()), "->", len(RegexRedactor().redact(short).redacted_text.encode()))

usual = ["x" * 2000] * 15            # ASSUMPTION: a 512-token child chunk is about 2 KB
big = ["x" * 8000] * 15              # ASSUMPTION: parent text of 8 KB (ingest is not built, no bound in code)
# Store history: only the last 4 complete turns with a model (store.py _HISTORY). The answer is at
# most MAX_ANSWER_CHARS (65,536) of JSON; the question at most REQUEST_MAX_BYTES before redaction.
hist = []
for _ in range(4):
    hist += [GatewayMessage(role="user", content="\x01" * 16384),
             GatewayMessage(role="assistant", content="\u00e9" * 65536)]
cases = {
    "plain question, 2 KB passages": ("What is alpha?", usual, []),
    "question 16384 B ascii": ("a" * 16384, usual, []),
    "question 16384 B control chars": ("\x01" * 16384, usual, []),
    "longest history (4 answered turns at both caps)": ("What is alpha?", usual, hist),
    "six longest passages (8 KB)": ("What is alpha?", big, []),
    "all of it": ("\x01" * 16384, big, hist),
}
base = max(turn_amount_usd(s), D("0.015"))
print("turn_amount_usd", turn_amount_usd(s), "reserved", base)
for name, (q, docs, h) in cases.items():
    emb, rr, ans = bodies(q, docs, h)
    for role, b in (("emb", emb), ("aux", rr), ("answer", ans)):
        assert mine(role, b) == worst_case_usd(b), (role, mine(role, b), worst_case_usd(b))
    e, r, a = mine("emb", emb), mine("aux", rr), mine("answer", ans)
    excess = r + 3 * e - D("0.015")
    held = base
    spent = D(0)
    print(f"\n### {name}  (bytes embed {len(sent(emb))}, rerank {len(sent(rr))}, answer {len(sent(ans))})")
    top = ceil6(excess) if excess > 0 else D(0)
    for call, cost, add in (("embed 1", e, 0), ("embed 2", e, 0), ("embed 3", e, 0), ("rerank", r, top),
                            ("answer", a, ceil6(a)), ("answer retry", a, ceil6(a))):
        held += add; spent += cost
        print(f"| {call} | held {ceil6(held)} | call {ceil6(cost)} | cumulative {ceil6(spent)} | margin {ceil6(held - spent)} |")
