"""Probe: cost of re-decoding the unfinished sentence on every delta. Not product code."""

from __future__ import annotations

import json
import platform
import time

D = json.JSONDecoder(object_pairs_hook=lambda pairs: dict(pairs))


def one_sentence(n, filler):
    quote = filler * (n // len(filler))
    return '{"text":"t","citations":[{"source":"S1","quote":"' + quote + '"}]}'


def many_citations(n):
    c = '{"source":"S1","quote":""}'
    return '{"text":"t","citations":[' + ",".join([c] * (n // (len(c) + 1))) + "]}"


def feed(doc, step):
    buf, done, calls = "", False, 0
    start = time.perf_counter()
    for i in range(0, len(doc), step):
        buf += doc[i : i + step]
        calls += 1
        try:
            D.raw_decode(buf)
            done = True
        except ValueError:
            pass
    return (time.perf_counter() - start) * 1000, calls, done


print(platform.python_version(), platform.machine(), platform.system())
for label, doc, deltas in [
    ("plain 4800 chars (1200 tokens x 4), 1200 deltas", one_sentence(4800, "word "), 1200),
    ("escapes 4800, 1200 deltas", one_sentence(4800, "\\n\\u00e9 x "), 1200),
    ("many citations 4800, 1200 deltas", many_citations(4800), 1200),
    ("plain 4800, one char per delta", one_sentence(4800, "word "), 4800),
    ("plain 12000 (10 chars per token), 1200 deltas", one_sentence(12000, "word "), 1200),
    ("many citations 12000, 1200 deltas", many_citations(12000), 1200),
    ("plain 65536, 1200 deltas", one_sentence(65536, "word "), 1200),
    ("many citations 65536, 1200 deltas", many_citations(65536), 1200),
    ("plain 65536, one char per delta", one_sentence(65536, "word "), 65536),
]:
    step = max(1, len(doc) // deltas)
    best = min(feed(doc, step) for _ in range(3))
    print(f"{label}: len={len(doc)} calls={best[1]} total_ms={best[0]:.1f} per_call_max_est_us={2000 * best[0] / best[1]:.1f} decoded={best[2]}")
