#!/usr/bin/env python3
"""Compare two audits of the same site (before/after fixes).

Usage: python compare.py OLD_DIR/audit.json NEW_DIR/audit.json [--md out.md]

Only checks measured in BOTH runs are compared. A score change can come from a
different page sample, so the report lists the pages each run saw.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import CHECKS  # noqa: E402

RANK = {"fail": 0, "warn": 1, "pass": 2}


def index(rep: dict) -> dict:
    out = {("site", r["id"]): r["status"] for r in rep["site_checks"]}
    for p in rep["pages"]:
        for r in p["checks"]:
            out[(p["url"], r["id"])] = r["status"]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--md")
    a = ap.parse_args()
    old = json.loads(Path(a.old).read_text(encoding="utf-8"))
    new = json.loads(Path(a.new).read_text(encoding="utf-8"))
    io, inew = index(old), index(new)
    fixed, worse = [], []
    for k in sorted(set(io) & set(inew)):
        a_, b_ = io[k], inew[k]
        if a_ in RANK and b_ in RANK and a_ != b_:
            (fixed if RANK[b_] > RANK[a_] else worse).append((k, a_, b_))
    same_pages = {p["url"] for p in old["pages"]} == {p["url"] for p in new["pages"]}
    lines = [f"# Audit comparison: {new['target']}", "",
             f"- Before: {old['date']} — score {old['scores']['overall']['score']} "
             f"({old['scores']['overall']['counted']} checks)",
             f"- After: {new['date']} — score {new['scores']['overall']['score']} "
             f"({new['scores']['overall']['counted']} checks)",
             "- Page sample: " + ("identical" if same_pages else "DIFFERENT (score change partly reflects the sample)"),
             "", f"## Improved ({len(fixed)})"]
    lines += [f"- {cid} {CHECKS.get(cid, (cid, cid))[1]} — {url}: {x} → {y}" for (url, cid), x, y in fixed] or ["- none"]
    lines += ["", f"## Got worse ({len(worse)})"]
    lines += [f"- {cid} {CHECKS.get(cid, (cid, cid))[1]} — {url}: {x} → {y}" for (url, cid), x, y in worse] or ["- none"]
    text = "\n".join(lines) + "\n"
    if a.md:
        Path(a.md).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
