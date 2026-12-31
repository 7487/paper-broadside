#!/usr/bin/env python3
"""Check that the reader-facing card still explains the finding without names."""

import json
import re
from pathlib import Path


README = Path(__file__).resolve().parents[1] / "README.md"
FIELDS = ["一句话标题", "一分钟读懂", "原说法", "动手核对", "核对结果", "证据边界", "来源定位"]


def section(text: str, name: str) -> str:
    match = re.search(r"^## " + re.escape(name) + r"\n\n([\s\S]*?)(?=\n\n## |$)", text, re.M)
    if not match:
        raise AssertionError(f"missing section: {name}")
    return match.group(1).strip()


def main() -> None:
    source = README.read_text()
    card = "\n\n".join(section(source, field) for field in FIELDS)
    masked = re.sub(r"https?://\S+", "[来源已遮蔽]", card)
    masked = masked.replace("LIBERO-Plus", "[论文已遮蔽]")
    masked = masked.replace("2510.13626v3", "[编号已遮蔽]")
    checks = {
        "object": "非语言扰动" in masked,
        "condition": "table_1" in masked and "固定提交" in masked,
        "finding": "task.language" in masked and "prompt" in masked,
        "boundary": "不能单独证明" in masked and "静态复算" in masked,
        "alternative": "模型可能忽略" in masked,
        "source_hidden": not re.search(r"https?://|2510\.13626|LIBERO-Plus", masked),
    }
    result = {"readable_without_paper_name": all(checks.values()), "checks": checks}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    assert result["readable_without_paper_name"]


if __name__ == "__main__":
    main()
