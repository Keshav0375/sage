"""Probe: stdlib json facts the strict-answer parser rests on. Not product code."""

from __future__ import annotations

import json
import re
import sys

D = json.JSONDecoder()


def run(label, fn):
    try:
        print(f"{label}: OK {fn()!r}"[:300])
    except BaseException as e:  # probe: any type is the answer
        extra = f" pos={e.pos} msg={e.msg!r}" if isinstance(e, json.JSONDecodeError) else ""
        print(f"{label}: {type(e).__name__}{extra} {str(e)[:120]!r}")


print(sys.version)
print("\n== A leading/trailing")
run("leading space", lambda: D.raw_decode(' {"a":1}'))
run("leading newline idx0", lambda: D.raw_decode('\n{"a":1}'))
run("idx at whitespace", lambda: D.raw_decode('[ {"a":1}', 1))
run("trailing garbage", lambda: D.raw_decode('{"a":1}xyz'))
run("decode leading+trailing ws", lambda: D.decode(' \t\r\n{"a":1} \t\r\n'))

print("\n== B every prefix of a sentence object")
S = '{"text": "A \\"b\\" \\u00e9 \\ud83d\\ude00 }] 1,000.", "citations": [{"source": "S1", "quote": "q\\n}"}, {"source": "S2", "quote": ""}], "n": [1.5e3, true, false, null, -2]}'
print("len", len(S), "full:", D.raw_decode(S)[1] == len(S))
ok, classes = [], {}
for i in range(len(S)):
    try:
        D.raw_decode(S[:i])
        ok.append(i)
    except json.JSONDecodeError as e:
        key = (e.msg, "pos==len" if e.pos == i else "pos<len")
        classes.setdefault(key, [0, S[:i][-25:]])
        classes[key][0] += 1
    except BaseException as e:
        classes.setdefault((type(e).__name__, ""), [0, S[:i][-25:]])[0] += 1
print("prefixes that decoded:", ok)
for k, v in classes.items():
    print(k, "count", v[0], "example tail", repr(v[1]))

print("\n== C incomplete vs never valid")
for label, s in [
    ("incomplete literal tru", '{"a":tru'),
    ("never valid literal xyz", '{"a":xyz'),
    ("incomplete string", '{"a":"bc'),
    ("never: unescaped quote", '{"a":"b"c'),
    ("never: missing colon", '{"a" 1'),
    ("incomplete after comma", '{"a":1,'),
    ("never: double comma", '{"a":1,,'),
    ("never: trailing comma", '{"a":1,}'),
    ("incomplete \\u12", '{"a":"\\u12'),
    ("never \\uZZZZ", '{"a":"\\uZZZZ"}'),
    ("never bad escape \\x", '{"a":"\\x41"}'),
    ("never: sentence 2 lacks closing quote", '{"text":"abc,"citations":[]}, {"text":"d","citations":[]}]}'),
]:
    run(f"{label} len={len(s)}", lambda s=s: D.raw_decode(s))

print("\n== D duplicate keys")
run("default top", lambda: D.raw_decode('{"a":1,"a":2}'))
run("default nested", lambda: D.raw_decode('{"x":[{"a":1,"a":2}]}'))
seen = []
json.JSONDecoder(object_pairs_hook=lambda p: seen.append(p) or dict(p)).raw_decode('{"b":0,"x":[{"a":1,"a":2}],"b":3}')
print("hook calls (inner first):", seen)

print("\n== E constants and numbers")
run("NaN/Infinity default", lambda: D.raw_decode('[NaN, Infinity, -Infinity]'))


def boom(name):
    raise ValueError(f"constant {name}")


run("parse_constant raising", lambda: json.JSONDecoder(parse_constant=boom).raw_decode("[NaN]"))
run("1e400", lambda: D.raw_decode("[1e400]"))
run("5000 digit int", lambda: D.raw_decode("[" + "1" * 5000 + "]")[1])

print("\n== F surrogates")
lone = D.raw_decode('"\\ud83d"')[0]
print("lone decoded len", len(lone), hex(ord(lone)))
run("lone encode utf-8", lambda: lone.encode("utf-8"))
run("pair escaped", lambda: D.raw_decode('"\\ud83d\\ude00"')[0].encode("utf-8"))
a, b = json.loads('{"c":"\\ud83d"}')["c"], json.loads('{"c":"\\ude00"}')["c"]
joined = '"' + a + b + '"'
run("two deltas each half, concatenated, then raw_decode", lambda: (lambda v: (len(v), v.encode("utf-8")))(D.raw_decode(joined)[0]))
run("lone surrogate as key", lambda: D.raw_decode('{"\\ud83d":1}'))
run("json.dumps lone then encode", lambda: json.dumps(lone, ensure_ascii=False).encode("utf-8"))

print("\n== G control chars and whitespace")
run("literal newline in string", lambda: D.raw_decode('"a\nb"'))
run("literal tab in string", lambda: D.raw_decode('"a\tb"'))
run("strict=False", lambda: json.JSONDecoder(strict=False).raw_decode('"a\nb"'))
run("literal U+2028 in string", lambda: D.raw_decode('"a\u2028b"')[0] == "a\u2028b")
for ch in ["\t", "\n", "\r", " ", "\x0b", "\x0c", "\x1c", "\x85", "\xa0", "\u2028", "\ufeff"]:
    try:
        D.decode("[" + ch + "]")
        j = True
    except ValueError:
        j = False
    print(f"U+{ord(ch):04X}: json_ws={j} re_backslash_s={bool(re.match(r'\s', ch))} str_isspace={ch.isspace()}")

print("\n== H nesting")
print("recursionlimit", sys.getrecursionlimit())
for depth in (500, 900, 1000, 5000, 20000, 100000):
    run(f"arrays depth {depth}", lambda d=depth: D.raw_decode("[" * d + "]" * d)[1])
    run(f"objects depth {depth}", lambda d=depth: D.raw_decode('{"a":' * d + "1" + "}" * d)[1])
run("unclosed 100000", lambda: D.raw_decode("[" * 100000))
print("RecursionError is ValueError:", issubclass(RecursionError, ValueError))
print("JSONDecodeError is ValueError:", issubclass(json.JSONDecodeError, ValueError))

print("\n== I non-dict payloads")
for s in ["1", "[]", '"x"', "null"]:
    print(repr(s), "->", type(json.loads(s)).__name__)
