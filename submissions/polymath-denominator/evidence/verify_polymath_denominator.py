#!/usr/bin/env python3
"""Standard-library witness for the PolyMath medium/middle evaluator mismatch."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import runpy
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

COMMIT = "fbf4e41cae78687d6be7447dbea897357c06aaa7"
EXPECTED = {
    "README.md": "195f6da95f65b2344246bdda4ffbc2f441b4493fe8e271c7d1402e47d576f499",
    "eval/run_eval.py": "b4c11db236ac5f264b55571129b1499bb93eb3c1d50eb9dd30aa03fc00dfa96a",
    "eval/run_eval.sh": "8e0585b0d1333f49cfb8ac970329f0f994898767f0bbc1c21c1907780ac1294c",
}
HEADINGS = [
    "一句话标题", "一分钟读懂", "原说法", "动手核对",
    "核对结果", "证据边界", "来源定位", "调查记录",
]
LIMITS = [50, 240, 180, 200, 180, 180, 400]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_upstream(value: str) -> Path:
    path = Path(value).expanduser()
    if path.is_file():
        if path.name != "run_eval.py":
            raise ValueError("--upstream file must be run_eval.py")
        return path.parent.parent
    return path


def verify_hashes(root: Path) -> dict:
    observed = {}
    for relative, expected in EXPECTED.items():
        path = root / relative
        if not path.is_file():
            raise FileNotFoundError(relative)
        actual = sha256(path)
        observed[relative] = actual
        if actual != expected:
            raise ValueError(f"SHA-256 mismatch for {relative}")
    return {"commit": COMMIT, "sha256": observed}


def read_sections(readme: Path) -> dict[str, str]:
    text = readme.read_text(encoding="utf-8")
    matches = list(re.finditer(r"^## (.+?)\s*$", text, flags=re.MULTILINE))
    titles = [m.group(1) for m in matches]
    if titles[:8] != HEADINGS or len(titles) < 8:
        raise AssertionError(f"unexpected eight headings: {titles[:8]}")
    sections = {}
    for i, match in enumerate(matches[:8]):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[match.group(1)] = text[start:end].strip()
    return sections


def validate_readme(readme: Path) -> dict:
    sections = read_sections(readme)
    counts = {}
    for heading, limit in zip(HEADINGS[:7], LIMITS):
        count = len(re.sub(r"\s+", "", sections[heading]))
        counts[heading] = {"count": count, "limit": limit, "pass": count <= limit}
        if count > limit:
            raise AssertionError(f"{heading} exceeds {limit}: {count}")
    return {"headings": HEADINGS, "counts": counts}


CHILD = r'''
import runpy, sys, types

# Only dependency seams are stubbed so the fixed upstream run_eval.py itself runs.
np = types.ModuleType("numpy")
sys.modules["numpy"] = np
tqdm = types.ModuleType("tqdm")
tqdm.tqdm = lambda values: values
sys.modules["tqdm"] = tqdm
langdetect = types.ModuleType("langdetect")
langdetect.detect_langs = lambda value: []
sys.modules["langdetect"] = langdetect
scripts = types.ModuleType("scripts")
scripts.math_equal = lambda prediction, reference: prediction == reference
sys.modules["scripts"] = scripts
sys.argv = ["run_eval.py", "--model", "demo", "--language", "en", "--level", LEVEL]
try:
    runpy.run_path(UPSTREAM, run_name="__main__")
except BaseException as exc:
    print("EXCEPTION", type(exc).__name__, str(exc))
    sys.exit(7)
'''


def record(idx: int) -> dict:
    return {
        "idx": idx,
        "question": "synthetic boundary witness",
        "answer": "42",
        "thinking_pred": "",
        "answer_pred": r"\\boxed{42}",
    }


def run_case(upstream_file: Path, name: str, stored_level: str, arg_level: str, count: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="pb-polymath-") as temporary:
        root = Path(temporary)
        (root / "eval").mkdir()
        output = root / "output" / "demo" / stored_level
        output.mkdir(parents=True)
        target = output / "en.jsonl"
        with target.open("w", encoding="utf-8") as handle:
            for idx in range(count):
                handle.write(json.dumps(record(idx), ensure_ascii=False) + "\n")
        child = textwrap.dedent(CHILD).replace("UPSTREAM", repr(str(upstream_file))).replace("LEVEL", repr(arg_level))
        process = subprocess.run(
            [sys.executable, "-c", child],
            cwd=str(root / "eval"),
            text=True,
            capture_output=True,
            timeout=20,
        )
        score = None
        score_file = root / "output" / "demo" / "score.json"
        if score_file.is_file():
            score = json.loads(score_file.read_text(encoding="utf-8"))
        return {
            "name": name,
            "stored_level": stored_level,
            "argument_level": arg_level,
            "records": count,
            "returncode": process.returncode,
            "stdout": process.stdout.strip(),
            "stderr": process.stderr.strip(),
            "accuracy": None if score is None else score.get("en", {}).get(arg_level, {}).get("accuracy"),
        }


def assert_cases(upstream_file: Path) -> list[dict]:
    cases = [
        run_case(upstream_file, "README_medium_called_middle", "medium", "middle", 125),
        run_case(upstream_file, "middle_path_called_middle", "middle", "middle", 125),
        run_case(upstream_file, "README_medium_called_medium", "medium", "medium", 125),
        run_case(upstream_file, "low_control", "low", "low", 125),
        run_case(upstream_file, "empty_middle_boundary", "middle", "middle", 0),
        run_case(upstream_file, "one_record_incomplete_boundary", "middle", "middle", 1),
    ]
    by_name = {case["name"]: case for case in cases}
    failed = []
    if by_name["README_medium_called_middle"]["returncode"] == 0 or "ZeroDivisionError" not in by_name["README_medium_called_middle"]["stdout"]:
        failed.append("README_medium_called_middle")
    if by_name["middle_path_called_middle"]["returncode"] != 0 or by_name["middle_path_called_middle"]["accuracy"] != 100.0:
        failed.append("middle_path_called_middle")
    if by_name["README_medium_called_medium"]["returncode"] == 0 or "KeyError" not in by_name["README_medium_called_medium"]["stdout"]:
        failed.append("README_medium_called_medium")
    if by_name["low_control"]["returncode"] != 0 or by_name["low_control"]["accuracy"] != 100.0:
        failed.append("low_control")
    if by_name["empty_middle_boundary"]["returncode"] == 0 or "ZeroDivisionError" not in by_name["empty_middle_boundary"]["stdout"]:
        failed.append("empty_middle_boundary")
    if by_name["one_record_incomplete_boundary"]["returncode"] != 0 or by_name["one_record_incomplete_boundary"]["accuracy"] != 100.0 or "incomplete" not in by_name["one_record_incomplete_boundary"]["stdout"]:
        failed.append("one_record_incomplete_boundary")
    if failed:
        raise AssertionError("case failures: " + ", ".join(failed))
    return cases


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True, help="PolyMath checkout or eval/run_eval.py at the fixed commit")
    parser.add_argument("--readme", default=None, help="submission README, defaults to sibling package README.md")
    parser.add_argument("--results", default=None, help="write machine-readable results JSON")
    args = parser.parse_args()
    root = resolve_upstream(args.upstream)
    target = root / "eval" / "run_eval.py"
    readme = Path(args.readme) if args.readme else Path(__file__).resolve().parents[1] / "README.md"
    result = {
        "license": "CC BY 4.0",
        "upstream": verify_hashes(root),
        "readme_validation": validate_readme(readme),
        "cases": assert_cases(target),
    }
    encoded = json.dumps(result, ensure_ascii=False, indent=2)
    print(encoded)
    if args.results:
        Path(args.results).write_text(encoded + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
