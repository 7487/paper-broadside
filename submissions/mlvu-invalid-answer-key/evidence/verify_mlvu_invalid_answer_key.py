#!/usr/bin/env python3
"""Verify malformed multiple-choice answer keys in the pinned MLVU dev data.

This is a standard-library witness.  It hashes the upstream files first, then
extracts and executes the real ``MLVU.qa_template`` and ``check_ans`` functions
from the pinned checkout.  The data objects are read from that checkout and
are never copied into this submission.

Usage
    python3 evidence/verify_mlvu_invalid_answer_key.py --upstream <MLVU_ROOT> \
      --results evidence/results.json
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import platform
from pathlib import Path
from typing import Any


COMMIT = "bc1a68d1efbcdb949a20a83677e1e8b4ec9f3e79"
SOURCE_FILES = {
    "evaluation/multiple_choice_evaluation/choice_bench.py":
        "82ba60a85196a99bf48a2c175592bc24ff869ae13fb43cf299f6a48eaeab7ae9",
    "data/1_plotQA.json":
        "453cdabe10409fe5ed4c0d98dcde2be53e13ae3dacb19fd3173c8b27c4bf388b",
    "data/2_needle.json":
        "e31deed2c719f035054f5229f7ea77075eb4b69bf83680e8baf3b272a9eabb1d",
    "data/3_ego.json":
        "4566a3e9e19c8cee8183f0368e9a8d0f484098bd2f1eb949c832535764eb9701",
    "data/4_count.json":
        "4b063074ab8e676e4756e4aaa369c18e38ed49563ec4e0cd0a381c4260dacb8a",
    "data/5_order.json":
        "c332f83c45a1a28cec156658f8cb6a948fcb181ed0ee5e044a9be3fb95dc6bdb",
    "data/6_anomaly_reco.json":
        "caccb62cd52775cdcf3989ce15aa2bbb4269c2df2863eb7d0f48e83620a705e8",
    "data/7_topic_reasoning.json":
        "54a5287703fddc2bc2b6cfdc92918e099d50257c575a12d194423128deefc99d",
}

DATA_FILES = [
    "data/1_plotQA.json",
    "data/2_needle.json",
    "data/3_ego.json",
    "data/4_count.json",
    "data/5_order.json",
    "data/6_anomaly_reco.json",
    "data/7_topic_reasoning.json",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def extract_function(source: str, *, class_name: str | None, function_name: str, filename: str):
    tree = ast.parse(source, filename=filename)
    nodes: list[ast.AST]
    if class_name is None:
        nodes = list(tree.body)
    else:
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
        nodes = list(cls.body)
    fn = next(
        n for n in nodes
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == function_name
    )
    module = ast.Module(body=[fn], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace: dict[str, Any] = {}
    exec(compile(module, filename, "exec"), namespace)
    return namespace[function_name]


def load_upstream_logic(root: Path):
    path = root / "evaluation/multiple_choice_evaluation/choice_bench.py"
    source = path.read_text(encoding="utf-8")
    qa_template = extract_function(
        source, class_name="MLVU", function_name="qa_template", filename=str(path)
    )
    check_ans = extract_function(
        source, class_name=None, function_name="check_ans", filename=str(path)
    )
    return qa_template, check_ans


def letter(index: int) -> str:
    return chr(ord("A") + index)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    args = parser.parse_args()
    root = args.upstream
    if not root.is_dir():
        raise SystemExit(f"upstream directory not found: {root}")

    print("MLVU multiple-choice answer-key witness")
    print(f"pinned commit {COMMIT}")
    print(f"python {platform.python_version()}")
    print("scope pinned MLVU dev multiple-choice JSON and choice_bench.py only")

    actual_hashes = {}
    for rel, expected in SOURCE_FILES.items():
        path = root / rel
        actual = sha256(path)
        actual_hashes[rel] = actual
        print(f"sha256 {rel} {actual}")
        if actual != expected:
            raise SystemExit(f"SHA-256 mismatch for {rel}: {actual} != {expected}")

    qa_template, check_ans = load_upstream_logic(root)
    owner = object.__new__(object)
    # qa_template only reads self indirectly through no fields. This instance
    # lets the exact upstream method body execute without importing torch.
    records: list[dict[str, Any]] = []
    total = 0
    file_counts: dict[str, int] = {}
    duplicate_candidate_rows = []
    duplicate_answer_rows = []
    missing_answer_rows = []
    normal_controls = []

    for rel in DATA_FILES:
        rows = json.loads((root / rel).read_text(encoding="utf-8"))
        file_counts[rel] = len(rows)
        task = Path(rel).stem
        for index, data in enumerate(rows):
            total += 1
            candidates = data.get("candidates", [])
            answer = data.get("answer")
            matching = [i for i, candidate in enumerate(candidates) if candidate == answer]
            duplicated_values = sorted({candidate for candidate in candidates if candidates.count(candidate) > 1})
            if duplicated_values:
                duplicate_candidate_rows.append({
                    "file": rel,
                    "index": index,
                    "duplicate_value_count": len(duplicated_values),
                })
            if not matching:
                missing_answer_rows.append({"file": rel, "index": index})
            elif len(matching) > 1:
                duplicate_answer_rows.append({
                    "file": rel,
                    "index": index,
                    "matching_positions_zero_based": matching,
                    "matching_letters": [letter(i) for i in matching],
                })
            question, gold = qa_template(owner, data)
            expected_gold = f"({letter(matching[-1] if matching else -1)}) {answer}"
            if gold != expected_gold:
                raise AssertionError((rel, index, gold, expected_gold))
            if not normal_controls and len(matching) == 1 and len(set(candidates)) == len(candidates):
                normal_controls.append({
                    "file": rel,
                    "index": index,
                    "gold_letter": letter(matching[0]),
                    "expected_letter": letter(matching[0]),
                    "question_field_present": bool(data.get("question")),
                    "candidate_count": len(candidates),
                })
            records.append({
                "file": rel,
                "index": index,
                "candidate_count": len(candidates),
                "matching_positions_zero_based": matching,
                "gold": gold,
            })

    if total != 2175:
        raise AssertionError(f"unexpected total {total}")
    if len(duplicate_candidate_rows) != 16:
        raise AssertionError(f"unexpected duplicate-candidate rows {len(duplicate_candidate_rows)}")
    if len(duplicate_answer_rows) != 6:
        raise AssertionError(f"unexpected duplicate-answer rows {len(duplicate_answer_rows)}")
    if len(missing_answer_rows) != 2:
        raise AssertionError(f"unexpected missing-answer rows {len(missing_answer_rows)}")

    # The first real duplicate-answer row is a minimal counterexample.  The
    # upstream template chooses the last equal candidate, so the first equal
    # letter is semantically the same text but scores false under check_ans.
    counter = duplicate_answer_rows[0]
    counter_record = next(r for r in records if r["file"] == counter["file"] and r["index"] == counter["index"])
    positions = counter_record["matching_positions_zero_based"]
    gt = counter_record["gold"]
    first_pred = f"({letter(positions[0])})"
    last_pred = f"({letter(positions[-1])})"
    counterexample = {
        "file": counter["file"],
        "index": counter["index"],
        "gold_letter": gt[1:2],
        "first_equal_option": first_pred,
        "last_equal_option": last_pred,
        "first_equal_scores": bool(check_ans(first_pred, gt)),
        "last_equal_scores": bool(check_ans(last_pred, gt)),
    }
    if counterexample["first_equal_scores"] or not counterexample["last_equal_scores"]:
        raise AssertionError(counterexample)

    # Exercise every branch in check_ans with the real gold label from a real
    # unique upstream row, plus the malformed/no-match boundary forms.
    control = normal_controls[0]
    control_letter = control["expected_letter"]
    control_record = next(r for r in records if r["file"] == control["file"] and r["index"] == control["index"])
    control_gt = control_record["gold"]
    boundary_cases = [
        {"label": "bare_correct_letter", "pred": control_letter, "expected": True},
        {"label": "parenthesized_correct_letter", "pred": f"({control_letter})", "expected": True},
        {"label": "bare_wrong_letter", "pred": "Z", "expected": False},
        {"label": "malformed_right_paren_only", "pred": ")", "expected": False},
    ]
    for case in boundary_cases:
        case["actual"] = bool(check_ans(case["pred"], control_gt))
        if case["actual"] != case["expected"]:
            raise AssertionError(case)

    summary = {
        "commit": COMMIT,
        "source_sha256": actual_hashes,
        "dataset_total": total,
        "file_counts": file_counts,
        "duplicate_candidate_rows": len(duplicate_candidate_rows),
        "duplicate_answer_rows": len(duplicate_answer_rows),
        "missing_answer_rows": len(missing_answer_rows),
        "duplicate_answer_rows_detail": duplicate_answer_rows,
        "duplicate_candidate_rows_detail": duplicate_candidate_rows,
        "missing_answer_rows_detail": missing_answer_rows,
        "counterexample": counterexample,
        "normal_control": normal_controls,
        "check_ans_boundary_cases": boundary_cases,
        "rates_pct": {
            "duplicate_candidate_rows": round(100 * len(duplicate_candidate_rows) / total, 6),
            "duplicate_answer_rows": round(100 * len(duplicate_answer_rows) / total, 6),
            "missing_answer_rows": round(100 * len(missing_answer_rows) / total, 6),
            "malformed_or_ambiguous_rows": round(100 * (len(duplicate_answer_rows) + len(missing_answer_rows)) / total, 6),
        },
    }
    args.results.parent.mkdir(parents=True, exist_ok=True)
    args.results.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"dataset rows {total}")
    print(f"rows with any duplicate candidate text {len(duplicate_candidate_rows)}")
    print(f"rows with duplicated correct answer text {len(duplicate_answer_rows)}")
    print(f"rows with no candidate equal to answer {len(missing_answer_rows)}")
    print(f"malformed or position-ambiguous rows {len(duplicate_answer_rows) + len(missing_answer_rows)}")
    print("counterexample", json.dumps(counterexample, ensure_ascii=False, sort_keys=True))
    print("check_ans boundary cases all passed")
    print("results written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
