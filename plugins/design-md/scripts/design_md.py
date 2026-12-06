#!/usr/bin/env python3
"""List and fetch DESIGN.md files from VoltAgent/awesome-design-md (MIT).

  design_md.py list                       one style name per line
  design_md.py get <style> --out <file>   save that DESIGN.md with a provenance header
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

REPO = "VoltAgent/awesome-design-md"
API = f"https://api.github.com/repos/{REPO}"
TIMEOUT = 20


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "sage-design-md"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()


def styles() -> list[str]:
    return sorted(e["name"] for e in json.loads(_get(f"{API}/contents/design-md")) if e["type"] == "dir")


def get(style: str, out: Path) -> str:
    sha = json.loads(_get(f"{API}/commits/main"))["sha"]
    url = f"https://raw.githubusercontent.com/{REPO}/{sha}/design-md/{style}/DESIGN.md"
    body = _get(url).decode()
    header = (
        f"<!-- source: {url}\n"
        f"     style: {style} | commit: {sha[:12]} | licence: MIT | fetched: {date.today()}\n"
        f"     A style analysis, not the brand: never copy its name, logo or trademarked fonts into the product. -->\n\n"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(header + body)
    return url


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    g = sub.add_parser("get")
    g.add_argument("style")
    g.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    if a.cmd == "list":
        print("\n".join(styles()))
        return
    if a.style not in styles():
        sys.exit(f"unknown style {a.style!r}; run: design_md.py list")
    print(get(a.style, a.out))


if __name__ == "__main__":
    main()
