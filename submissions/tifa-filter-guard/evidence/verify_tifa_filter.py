#!/usr/bin/env python3
"""Run the fixed TIFA question filter without copying upstream source.

The caller supplies a checkout (or a directory containing the two fixed files)
with --upstream.  This witness hashes those files, imports the exact upstream
functions, and supplies only small QA stubs so the filtering branches can run
without third-party packages or model weights.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import runpy
import sys
import types
from pathlib import Path


UPSTREAM_COMMIT = "8e37050f44ab4ee681e4251f3c8a9d4cc86e901e"
FILTER_SHA256 = "4854a4a45081d2659f101b5f95f98f61d6431a900309d258597108ff12726528"
DATA_SHA256 = "b793c5193552dd5690c991ce8c2aaedd144799afca757a777261e242a86dfde0"
FILTER_RELATIVE = Path("tifascore/question_filter.py")
DATA_RELATIVE = Path("tifa_v1.0/tifa_v1.0_question_answers.json")
README_LIMITS = {
    "一句话标题": 50,
    "一分钟读懂": 240,
    "原说法": 180,
    "动手核对": 200,
    "核对结果": 180,
    "证据边界": 180,
    "来源定位": 400,
    "调查记录": 0,
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def locate_upstream(root: Path) -> tuple[Path, Path]:
    if root.is_file():
        filter_path = root
        data_path = root.parent.parent / DATA_RELATIVE
    else:
        filter_path = root / FILTER_RELATIVE
        data_path = root / DATA_RELATIVE
    if not filter_path.is_file():
        raise FileNotFoundError(f"missing upstream filter: {FILTER_RELATIVE}")
    if not data_path.is_file():
        raise FileNotFoundError(f"missing upstream data: {DATA_RELATIVE}")
    return filter_path, data_path


def install_dependency_stubs() -> None:
    tqdm_module = types.ModuleType("tqdm")
    tqdm_module.tqdm = lambda values, *args, **kwargs: values
    sys.modules["tqdm"] = tqdm_module

    word2number_module = types.ModuleType("word2number")

    class WordToNumber:
        values = {
            "zero": 0,
            "one": 1,
            "two": 2,
            "three": 3,
            "four": 4,
            "five": 5,
            "six": 6,
            "seven": 7,
            "eight": 8,
            "nine": 9,
            "ten": 10,
        }

        @classmethod
        def word_to_num(cls, value: str) -> int:
            normalized = value.strip().lower()
            if normalized not in cls.values:
                raise ValueError(f"unsupported test number: {value}")
            return cls.values[normalized]

    word2number_module.w2n = WordToNumber
    sys.modules["word2number"] = word2number_module


def load_upstream(filter_path: Path):
    install_dependency_stubs()
    namespace = runpy.run_path(str(filter_path), run_name="__tifa_fixed_commit__")
    return namespace["compute_prf"], namespace["filter_question_and_answers"], namespace[
        "FREE_FORM_THRESHOLD"
    ]


class StubQA:
    def __init__(self, mc_answer: str, free_answer: str) -> None:
        self.mc_answer = mc_answer
        self.free_answer = free_answer
        self.mc_calls = 0
        self.qa_calls = 0

    def mcqa(self, question: str, caption: str, choices: list[str]):
        del question, caption, choices
        self.mc_calls += 1
        return self.mc_answer

    def qa(self, question: str, caption: str):
        del question, caption
        self.qa_calls += 1
        return self.free_answer


def run_case(filter_fn, record: dict, *, mc_answer: str, free_answer: str, repeat: int = 1):
    qa = StubQA(mc_answer, free_answer)
    records = [dict(record) for _ in range(repeat)]
    kept = filter_fn(qa, records)
    return {
        "kept": len(kept),
        "mc_calls": qa.mc_calls,
        "qa_calls": qa.qa_calls,
        "record_id": record["id"],
        "caption": record["caption"],
        "element_type": record.get("element_type"),
        "question": record["question"],
        "gold": record["answer"],
        "mc_answer": mc_answer,
        "free_answer": free_answer,
        "choices": record["choices"],
    }


def paper_rule(record: dict, mc_answer: str, free_answer: str, compute_prf) -> dict:
    f1 = compute_prf(record["answer"].split(), free_answer.split())
    keep = mc_answer == record["answer"] and free_answer == mc_answer and f1 > 0.7
    return {"f1": f1, "keep": keep}


def readme_check(path: Path) -> dict:
    text = path.read_text(encoding="utf-8").replace("\r", "")
    headings = re.findall(r"^## +(.*?) *$", text, flags=re.MULTILINE)
    expected = list(README_LIMITS)
    if headings != expected:
        raise ValueError(f"heading order mismatch: {headings!r}")
    sections = {}
    for index, name in enumerate(expected):
        start = text.index(f"## {name}") + len(f"## {name}")
        end = text.index(f"## {expected[index + 1]}") if index + 1 < len(expected) else len(text)
        value = text[start:end].strip()
        limit = README_LIMITS[name]
        count = len(value)
        if limit and count > limit:
            raise ValueError(f"{name} exceeds {limit}: {count}")
        sections[name] = {"characters": count, "limit": limit}
    return {"headings": headings, "sections": sections, "all_limits_passed": True}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True, type=Path)
    parser.add_argument("--readme", type=Path)
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args()

    filter_path, data_path = locate_upstream(args.upstream)
    filter_hash = sha256_file(filter_path)
    data_hash = sha256_file(data_path)
    if filter_hash != FILTER_SHA256:
        raise SystemExit(f"filter SHA-256 mismatch: {filter_hash}")
    if data_hash != DATA_SHA256:
        raise SystemExit(f"data SHA-256 mismatch: {data_hash}")

    rows = json.loads(data_path.read_text(encoding="utf-8"))
    by_id_and_question = {(row["id"], row["question"]): row for row in rows}
    train_row = by_id_and_question[("coco_24832", "what color is the train?")]
    yes_row = by_id_and_question[("coco_301091", "is this a surfer?")]
    number_row = by_id_and_question[("coco_414886", "how many people are there?")]

    compute_prf, filter_fn, threshold = load_upstream(filter_path)
    results = {
        "upstream_commit": UPSTREAM_COMMIT,
        "filter_sha256": filter_hash,
        "data_sha256": data_hash,
        "filter_relative_path": str(FILTER_RELATIVE),
        "data_relative_path": str(DATA_RELATIVE),
        "upstream_threshold": threshold,
        "source_locations": {
            "threshold": 6,
            "question_filter": [31, 69],
            "duplicate_skip": [42, 46],
            "mc_gate": [49, 51],
            "yes_no_skip": [54, 55],
            "f1_gate": [57, 65],
        },
        "cases": [],
    }

    normal = run_case(
        filter_fn,
        train_row,
        mc_answer=train_row["answer"],
        free_answer=train_row["answer"],
    )
    normal["name"] = "real_row_normal_f1_one"
    normal["paper_rule"] = paper_rule(train_row, train_row["answer"], train_row["answer"], compute_prf)
    results["cases"].append(normal)

    counter = run_case(
        filter_fn,
        train_row,
        mc_answer=train_row["answer"],
        free_answer="red yellow",
    )
    counter["name"] = "real_row_counterexample_f1_two_thirds"
    counter["paper_rule"] = paper_rule(train_row, train_row["answer"], "red yellow", compute_prf)
    counter["free_answer_status"] = "explicit_control_value_not_a_model_log"
    results["cases"].append(counter)

    low = run_case(
        filter_fn,
        train_row,
        mc_answer=train_row["answer"],
        free_answer="red",
    )
    low["name"] = "real_row_low_f1_rejected"
    low["paper_rule"] = paper_rule(train_row, train_row["answer"], "red", compute_prf)
    low["free_answer_status"] = "explicit_control_value_not_a_model_log"
    results["cases"].append(low)

    yes_no = run_case(
        filter_fn,
        yes_row,
        mc_answer=yes_row["answer"],
        free_answer="no",
    )
    yes_no["name"] = "real_row_yes_no_free_form_skipped"
    yes_no["paper_rule"] = paper_rule(yes_row, yes_row["answer"], "no", compute_prf)
    yes_no["free_answer_status"] = "explicit_control_value_not_a_model_log"
    results["cases"].append(yes_no)

    mismatch = run_case(
        filter_fn,
        train_row,
        mc_answer="pure blue",
        free_answer=train_row["answer"],
    )
    mismatch["name"] = "real_row_mc_mismatch_rejected"
    mismatch["paper_rule"] = paper_rule(train_row, "pure blue", train_row["answer"], compute_prf)
    results["cases"].append(mismatch)

    duplicate = run_case(
        filter_fn,
        train_row,
        mc_answer=train_row["answer"],
        free_answer=train_row["answer"],
        repeat=2,
    )
    duplicate["name"] = "real_row_duplicate_question_skipped"
    duplicate["paper_rule"] = paper_rule(train_row, train_row["answer"], train_row["answer"], compute_prf)
    duplicate["input_records"] = 2
    results["cases"].append(duplicate)

    numeric = run_case(
        filter_fn,
        number_row,
        mc_answer=number_row["answer"],
        free_answer="two",
    )
    numeric["name"] = "real_row_numeric_word_to_number"
    numeric["free_answer_status"] = "explicit_control_value_for_published_numeric_row"
    results["cases"].append(numeric)

    numeric_fail = run_case(
        filter_fn,
        number_row,
        mc_answer=number_row["answer"],
        free_answer="not a number",
    )
    numeric_fail["name"] = "real_row_numeric_conversion_failure"
    numeric_fail["free_answer_status"] = "explicit_control_value_not_a_model_log"
    results["cases"].append(numeric_fail)

    results["compute_prf_boundaries"] = [
        {"name": "empty_gold_empty_prediction", "f1": compute_prf([], [])},
        {"name": "empty_gold_nonempty_prediction", "f1": compute_prf([], ["red"])},
        {"name": "counterexample_tokens", "f1": compute_prf("red blue and yellow".split(), "red yellow".split())},
    ]
    results["readme_check"] = readme_check(args.readme) if args.readme else None
    encoded = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    if args.json_out:
        args.json_out.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
