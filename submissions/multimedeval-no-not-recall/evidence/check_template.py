#!/usr/bin/env python3
"""Check the eight Paper Broadside headings and Unicode character limits."""

from __future__ import annotations

import json
import pathlib
import re
import sys


FIELDS = [
    ("一句话标题", 50),
    ("一分钟读懂", 240),
    ("原说法", 180),
    ("动手核对", 200),
    ("核对结果", 180),
    ("证据边界", 180),
    ("来源定位", 400),
    ("调查记录", 0),
]


def main() -> int:
    path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parents[1] / "README.md"
    text = path.read_text(encoding="utf-8").replace("\r", "")
    headings = re.findall(r"^## +(.*?) *$", text, flags=re.MULTILINE)
    expected = [name for name, _ in FIELDS]
    if headings != expected:
        raise SystemExit(f"heading order mismatch: {headings!r}")
    sections = {}
    for index, (name, limit) in enumerate(FIELDS):
        start = text.index(f"## {name}") + len(f"## {name}")
        end = text.index(f"## {FIELDS[index + 1][0]}") if index + 1 < len(FIELDS) else len(text)
        value = text[start:end].strip()
        count = len(value)
        if limit and count > limit:
            raise SystemExit(f"{name} exceeds {limit}: {count}")
        sections[name] = {"characters": count, "limit": limit}
    result = {"headings": headings, "sections": sections, "all_limits_passed": True}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
