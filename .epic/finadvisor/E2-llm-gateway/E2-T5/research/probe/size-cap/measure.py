"""Size of a 64-chunk embeddings body: tokens (cl100k_base) against bytes on the wire (httpx 0.28.1)."""

from __future__ import annotations

import json

import httpx
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")
CHUNKS, TOKENS, CAP = 64, 512, 1_048_576

SAMPLES = {
    "english_reg": "Section 275.206(4)-7 requires each registered investment adviser to adopt and implement written policies and procedures reasonably designed to prevent violation of the Act. ",
    "german": "Wertpapierfirmen müssen angemessene Grundsätze und Verfahren festlegen, die ausreichen, um sicherzustellen, dass die Firma ihren Verpflichtungen nachkommt. ",
    "french": "Les entreprises d'investissement établissent des politiques et des procédures adéquates permettant de détecter tout risque de non-conformité à leurs obligations. ",
    "greek": "Οι επιχειρήσεις επενδύσεων θεσπίζουν κατάλληλες πολιτικές και διαδικασίες για τον εντοπισμό κάθε κινδύνου μη συμμόρφωσης. ",
    "bulgarian": "Инвестиционните посредници въвеждат подходящи политики и процедури за откриване на всеки риск от неспазване на задълженията им. ",
    "chinese": "投资公司应当制定适当的政策和程序，以发现任何未能遵守其义务的风险。",
    "emoji": "\U0001f600\U0001f4c8\U0001f3e6",
    "spaces": " " * 4096,
    "dashes": "-" * 4096,
    "newlines": "\n" * 4096,
    "control_chars": "\x01\x02\x03",
    "quotes_backslashes": '"\\"\\',
}


def chunk(sample: str) -> str:
    """A text of at most TOKENS tokens made from the sample."""
    text = sample
    while len(enc.encode(text)) < TOKENS:
        text += sample
    ids = enc.encode(text)[:TOKENS]
    # errors="ignore": a cut in the middle of a character drops it, so the count stays <= TOKENS
    return enc.decode_bytes(ids).decode("utf-8", errors="ignore")


print(f"httpx {httpx.__version__}, tiktoken {tiktoken.__version__}")
print("sample | tokens/chunk | utf8 B/token | 64-chunk body httpx B | same, ensure_ascii=True B")
for name, sample in SAMPLES.items():
    text = chunk(sample)
    body = {"model": "text-embedding-3-small", "input": [text] * CHUNKS, "dimensions": 1024}
    wire = httpx.Request("POST", "http://x/llm/embeddings", json=body).content
    ascii_len = len(json.dumps(body, separators=(",", ":")).encode())
    n = len(enc.encode(text))
    print(f"{name} | {n} | {len(text.encode()) / n:.2f} | {len(wire)} | {ascii_len}")

probe = httpx.Request("POST", "http://x", json={"a": "é\n"})
print("httpx wire bytes for é+newline:", probe.content, "| headers:", dict(probe.headers))
longest = 0
for token in range(enc.n_vocab):
    try:
        longest = max(longest, len(enc.decode_single_token_bytes(token)))
    except KeyError:
        pass
print(f"longest cl100k_base token: {longest} bytes; 64*512 of it = {longest * CHUNKS * TOKENS} bytes")
print(f"bytes per token needed to pass {CAP}: {CAP / (CHUNKS * TOKENS):.1f}")
