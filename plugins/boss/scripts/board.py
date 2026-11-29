"""Write the sage KPI board as one HTML file from memory/kpi/latest.json.

The boss mod writes latest.json every minute (and on /sage-board); this script only draws it, so
the browser board shows the same numbers as the chat cards and the pane.

Usage: python3 -I plugins/boss/scripts/board.py [--root <sage>] [--out <file>]
Default out: <sage>/memory/kpi/board.html
"""

import argparse
import html
import json
import os
import sys

TONE = {"success": "ok", "error": "bad", "warning": "warn", "subtle": "dim", "claude": "accent"}

CSS = """
:root{--bg:#faf9f5;--card:#fff;--ink:#1f1e1b;--dim:#6b6a65;--line:#e6e3da;--accent:#c96442;
--ok:#2f7d4f;--bad:#b3362c;--warn:#a86b00}
@media (prefers-color-scheme:dark){:root{--bg:#1c1b19;--card:#262522;--ink:#ecebe6;--dim:#a19f97;
--line:#3a3833;--accent:#e08a66;--ok:#6cc58f;--bad:#f07a6e;--warn:#e3b04b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:14px/1.45 ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif;padding:24px 16px}
main{max-width:1100px;margin:0 auto}h1{font-size:20px;margin:0 0 4px}
.sub{color:var(--dim);margin:0 0 20px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.card h2{font-size:14px;margin:0 0 10px;color:var(--accent)}
.row{display:flex;justify-content:space-between;gap:12px;padding:3px 0;border-top:1px dashed var(--line)}
.row:first-of-type{border-top:0}.k{color:var(--dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.v{font-variant-numeric:tabular-nums;white-space:nowrap}.bar{font-family:ui-monospace,monospace;color:var(--accent);margin-right:6px}
.foot{color:var(--dim);font-size:12px;margin-top:8px}
.ok{color:var(--ok)}.bad{color:var(--bad)}.warn{color:var(--warn)}.dim{color:var(--dim)}.accent{color:var(--accent)}
.feed{margin-top:20px}.feed li{color:var(--dim);list-style:none;padding:2px 0}.feed ul{padding:0;margin:6px 0}
.feed time{font-family:ui-monospace,monospace;margin-right:10px;color:var(--ink)}
"""


def card_html(card: dict) -> str:
    rows = []
    for r in card.get("rows", []):
        tone = TONE.get(r.get("tone") or "", "")
        bar = f'<span class="bar">{html.escape(r["bar"])}</span>' if r.get("bar") else ""
        rows.append(
            f'<div class="row"><span class="k">{html.escape(str(r.get("label", "")))}</span>'
            f'<span class="v {tone}">{bar}{html.escape(str(r.get("value", "")))}</span></div>'
        )
    foot = f'<div class="foot">{html.escape(card["foot"])}</div>' if card.get("foot") else ""
    return f'<section class="card"><h2>{html.escape(card.get("title", ""))}</h2>{"".join(rows)}{foot}</section>'


def render(data: dict) -> str:
    cards = "".join(card_html(c) for c in data.get("cards", []))
    feed = "".join(
        f'<li><time>{html.escape(f.get("ts", "")[11:19])}</time>{html.escape(f.get("text", ""))}</li>'
        for f in data.get("feed", [])
    )
    updated = html.escape(str(data.get("updated", ""))[:19].replace("T", " "))
    days = html.escape(str(data.get("days", "")))
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Sage board</title><style>{CSS}</style></head><body><main>"
        f'<h1>Sage board</h1><p class="sub">last {days} days · updated {updated} UTC</p>'
        f'<div class="grid">{cards}</div>'
        f'<div class="feed card"><h2>Activity</h2><ul>{feed or "<li>No events yet.</li>"}</ul></div>'
        "</main></body></html>\n"
    )


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.abspath(os.path.join(here, "..", "..", "..")))
    ap.add_argument("--out")
    a = ap.parse_args()
    src = os.path.join(a.root, "memory", "kpi", "latest.json")
    if not os.path.exists(src):
        print(f"No {src}. Open /sage-board or call mcp__boss__kpi once in a session with the boss plugin.", file=sys.stderr)
        return 1
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    out = a.out or os.path.join(a.root, "memory", "kpi", "board.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(data))
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
