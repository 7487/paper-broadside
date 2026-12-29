#!/usr/bin/env python3
"""Reproducible verification script for LEO (ICML 2024) QA evaluation defects.

Targets:
  - Paper: Jiangyong Huang et al., "An Embodied Generalist Agent in 3D World",
    ICML 2024 (PMLR 235:20413-20451; arXiv:2311.12871v3).
  - Official repository:
    https://github.com/embodied-generalist/embodied-generalist
    commit 567f2d809cf8b21289d7fb9d3b616ae9c405cba3
      - evaluator/scanqa_eval.py (L41-L50, L52-L71)
      - evaluator/sqa3d_eval.py (L36-L61)
      - data/data_utils.py (L319-L376)
      - data/datasets.py (L733-L751, L825, L855-L883, L1019-L1039)
  - Official annotations archive:
    https://huggingface.co/datasets/huangjy-pku/LEO_data/blob/main/annotations.zip

License: MIT
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any


# Exact copy of clean_answer from embodied-generalist/embodied-generalist@567f2d80
# file: data/data_utils.py L319-L376
def clean_answer(data: str) -> str:
    data = data.lower()
    data = re.sub(r"[ ]+$", "", data)
    data = re.sub(r"^[ ]+", "", data)
    data = re.sub(r" {2,}", " ", data)

    data = re.sub(r"\.[ ]{2,}", ". ", data)
    data = re.sub(r"[^a-zA-Z0-9,'\s\-:]+", "", data)
    data = re.sub("ç", "c", data)
    data = re.sub("’", "'", data)
    data = re.sub(r"\bletf\b", "left", data)
    data = re.sub(r"\blet\b", "left", data)
    data = re.sub(r"\btehre\b", "there", data)
    data = re.sub(r"\brigth\b", "right", data)
    data = re.sub(r"\brght\b", "right", data)
    data = re.sub(r"\bbehine\b", "behind", data)
    data = re.sub(r"\btv\b", "TV", data)
    data = re.sub(r"\bchai\b", "chair", data)
    data = re.sub(r"\bwasing\b", "washing", data)
    data = re.sub(r"\bwaslked\b", "walked", data)
    data = re.sub(r"\boclock\b", "o'clock", data)
    data = re.sub(r"\bo'[ ]+clock\b", "o'clock", data)

    # digit to word, only for answer
    data = re.sub(r"\b0\b", "zero", data)
    data = re.sub(r"\bnone\b", "zero", data)
    data = re.sub(r"\b1\b", "one", data)
    data = re.sub(r"\b2\b", "two", data)
    data = re.sub(r"\b3\b", "three", data)
    data = re.sub(r"\b4\b", "four", data)
    data = re.sub(r"\b5\b", "five", data)
    data = re.sub(r"\b6\b", "six", data)
    data = re.sub(r"\b7\b", "seven", data)
    data = re.sub(r"\b8\b", "eight", data)
    data = re.sub(r"\b9\b", "nine", data)
    data = re.sub(r"\b10\b", "ten", data)
    data = re.sub(r"\b11\b", "eleven", data)
    data = re.sub(r"\b12\b", "twelve", data)
    data = re.sub(r"\b13\b", "thirteen", data)
    data = re.sub(r"\b14\b", "fourteen", data)
    data = re.sub(r"\b15\b", "fifteen", data)
    data = re.sub(r"\b16\b", "sixteen", data)
    data = re.sub(r"\b17\b", "seventeen", data)
    data = re.sub(r"\b18\b", "eighteen", data)
    data = re.sub(r"\b19\b", "nineteen", data)
    data = re.sub(r"\b20\b", "twenty", data)
    data = re.sub(r"\b23\b", "twenty-three", data)

    # misc
    data = re.sub(r"\b([a-zA-Z]+)([0-9])\b", r"\g<1>", data)
    data = re.sub(r"\ba\b ([a-zA-Z]+)", r"\g<1>", data)
    data = re.sub(r"\ban\b ([a-zA-Z]+)", r"\g<1>", data)
    data = re.sub(r"\bthe\b ([a-zA-Z]+)", r"\g<1>", data)

    data = re.sub(r"\bbackwards\b", "backward", data)
    return data


# Exact copy of ScanQAEvaluator.answer_match from evaluator/scanqa_eval.py L41-L50
def answer_match_leo_code(pred: str, gts: list[str]) -> tuple[int, int]:
    """LEO official code implementation (single loop with early return)."""
    for gt in gts:
        if pred == gt:
            return 1, 1
        elif "".join(pred.split()) in "".join(gt.split()):
            return 0, 1
        elif "".join(gt.split()) in "".join(pred.split()):
            return 0, 1
    return 0, 0


# Appendix H.1 (p. 30) separate definitions of strict_em and refined_em
def strict_em_paper(pred: str, gts: list[str]) -> int:
    for gt in gts:
        if pred == gt:
            return 1
    return 0


def refined_em_paper(pred: str, gts: list[str]) -> int:
    for gt in gts:
        if pred == gt:
            return 1
        elif "".join(pred.split()) in "".join(gt.split()):
            return 1
        elif "".join(gt.split()) in "".join(pred.split()):
            return 1
    return 0


# Table A.16 (ICML 2024 PMLR p. 30 / arXiv:2311.12871v3 Appendix Table 12)
TABLE_A16_ROWS = [
    (1, "What color is the chair in the kitchen?", "dark brown", "brown", "case 2"),
    (2, "What is under the long kitchen counter?", "kitchen cabinets", "brown rectangular kitchen cabinets", "case 2"),
    (3, "What type of refrigerator is on the right of a kitchen counter?", "stainless steel refrigerator", "stainless steel", "case 2"),
    (4, "Where is the beige wooden desk placed?", "up against wall", "against wall", "case 2"),
    (5, "What color does the sofa look?", "it looks black", "black", "case 2"),
    (6, "Where is the black office chair located?", "in front of desks", "in front of desk", "case 2"),
    (7, "What is in the corner by windows?", "book shelf", "bookshelf", "case 2"),
    (8, "Where is the chair pulled into?", "table", "under table", "case 3"),
    (9, "How many chairs are to the left of the table?", "4", "4 chairs", "case 3"),
    (10, "What objects are sitting on the black couch?", "pillow", "pillows", "case 3"),
    (11, "Where are the two different size tables located in room?", "in center", "in center of room", "case 3"),
    (12, "Where is the laptop located?", "desk", "on desk", "case 3"),
    (13, "Where is the soap dispenser mounted", "above sink", "on wall above sink", "case 3"),
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_dataset_bytes(
    annotations_zip: Path | None, data_dir: Path | None, rel_zip_path: str, fallback_name: str
) -> tuple[bytes, str]:
    if annotations_zip is not None:
        with zipfile.ZipFile(annotations_zip, "r") as zf:
            raw = zf.read(rel_zip_path)
            return raw, f"zip:{rel_zip_path}"
    if data_dir is not None:
        p1 = data_dir / rel_zip_path
        p2 = data_dir / fallback_name
        target = p1 if p1.exists() else p2
        raw = target.read_bytes()
        return raw, str(target.name)
    raise ValueError("Either --annotations-zip or --data-dir must be provided.")


def analyze_shadowing(items: list[tuple[str, str, list[str]]], apply_clean: bool = True) -> dict[str, Any]:
    n = len(items)
    multi_unique = 0
    shadowed_questions = 0
    total_unique_gts = 0
    shadow_case2 = 0
    shadow_case3 = 0

    oracle_shortest_true = 0
    oracle_shortest_leo = 0
    oracle_longest_true = 0
    oracle_longest_leo = 0
    oracle_last_true = 0
    oracle_last_leo = 0
    oracle_uniform_true = 0.0
    oracle_uniform_leo = 0.0

    sample_shadowed = []
    for qid, q, raw_gts in items:
        gts = [clean_answer(a.strip()) for a in raw_gts] if apply_clean else [a.strip() for a in raw_gts]
        uniq = list(dict.fromkeys(gts))
        if len(uniq) > 1:
            multi_unique += 1
        total_unique_gts += len(uniq)

        q_shadows = []
        for u in uniq:
            em_true = strict_em_paper(u, gts)
            em_leo, _ = answer_match_leo_code(u, gts)
            if em_true == 1 and em_leo == 0:
                for g in gts:
                    if g == u:
                        break
                    if "".join(u.split()) in "".join(g.split()):
                        shadow_case2 += 1
                        q_shadows.append({"shadowed_gt": u, "blocking_earlier_gt": g, "branch": "case2_pred_in_gt"})
                        break
                    elif "".join(g.split()) in "".join(u.split()):
                        shadow_case3 += 1
                        q_shadows.append({"shadowed_gt": u, "blocking_earlier_gt": g, "branch": "case3_gt_in_pred"})
                        break
        if q_shadows:
            shadowed_questions += 1
            if len(sample_shadowed) < 8:
                sample_shadowed.append({
                    "id": qid,
                    "question": q,
                    "cleaned_gts": gts,
                    "shadows": q_shadows,
                })

        shortest = min(uniq, key=len)
        longest = max(uniq, key=len)
        last_gt = gts[-1]

        oracle_shortest_true += strict_em_paper(shortest, gts)
        oracle_shortest_leo += answer_match_leo_code(shortest, gts)[0]
        oracle_longest_true += strict_em_paper(longest, gts)
        oracle_longest_leo += answer_match_leo_code(longest, gts)[0]
        oracle_last_true += strict_em_paper(last_gt, gts)
        oracle_last_leo += answer_match_leo_code(last_gt, gts)[0]
        oracle_uniform_true += sum(strict_em_paper(u, gts) for u in uniq) / len(uniq)
        oracle_uniform_leo += sum(answer_match_leo_code(u, gts)[0] for u in uniq) / len(uniq)

    return {
        "n_questions": n,
        "apply_clean_answer": apply_clean,
        "questions_with_ge2_unique_gts": multi_unique,
        "questions_with_ge2_unique_gts_pct": round(100.0 * multi_unique / n, 2) if n else 0.0,
        "questions_with_shadowed_gt": shadowed_questions,
        "questions_with_shadowed_gt_pct": round(100.0 * shadowed_questions / n, 2) if n else 0.0,
        "shadowed_pct_of_multi_gt_questions": round(100.0 * shadowed_questions / multi_unique, 2) if multi_unique else 0.0,
        "total_unique_gts": total_unique_gts,
        "shadowed_unique_gts": shadow_case2 + shadow_case3,
        "shadowed_unique_gts_pct": round(100.0 * (shadow_case2 + shadow_case3) / total_unique_gts, 2) if total_unique_gts else 0.0,
        "shadowed_by_case2_pred_in_earlier_gt": shadow_case2,
        "shadowed_by_case3_earlier_gt_in_pred": shadow_case3,
        "oracle_strict_em_pct": {
            "shortest_gt": {
                "paper_strict_em": round(100.0 * oracle_shortest_true / n, 2),
                "leo_code_em": round(100.0 * oracle_shortest_leo / n, 2),
                "drop_pp": round(100.0 * (oracle_shortest_true - oracle_shortest_leo) / n, 2),
            },
            "longest_gt": {
                "paper_strict_em": round(100.0 * oracle_longest_true / n, 2),
                "leo_code_em": round(100.0 * oracle_longest_leo / n, 2),
                "drop_pp": round(100.0 * (oracle_longest_true - oracle_longest_leo) / n, 2),
            },
            "last_gt": {
                "paper_strict_em": round(100.0 * oracle_last_true / n, 2),
                "leo_code_em": round(100.0 * oracle_last_leo / n, 2),
                "drop_pp": round(100.0 * (oracle_last_true - oracle_last_leo) / n, 2),
            },
            "uniform_over_unique_gts": {
                "paper_strict_em": round(100.0 * oracle_uniform_true / n, 2),
                "leo_code_em": round(100.0 * oracle_uniform_leo / n, 2),
                "drop_pp": round(100.0 * (oracle_uniform_true - oracle_uniform_leo) / n, 2),
            },
        },
        "sample_shadowed_cases": sample_shadowed,
    }


def analyze_refined_em_pathologies(items: list[tuple[str, str, list[str]]]) -> dict[str, Any]:
    n = len(items)
    cleaned_items = [(qid, q, [clean_answer(a.strip()) for a in raw_gts]) for qid, q, raw_gts in items]

    # 1. Constant degenerate predictions (scene- and question-agnostic)
    degenerate_preds = ["", "e", "r", "t", "a", "o", "i", "n", "s"]
    degenerate_scores = {}
    for p in degenerate_preds:
        cp = clean_answer(p)
        em_cnt = 0
        ref_cnt = 0
        for _, _, gts in cleaned_items:
            e, r = answer_match_leo_code(cp, gts)
            em_cnt += e
            ref_cnt += r
        degenerate_scores[p] = {
            "em_count": em_cnt,
            "em_pct": round(100.0 * em_cnt / n, 2),
            "em_refined_count": ref_cnt,
            "em_refined_pct": round(100.0 * ref_cnt / n, 2),
        }

    # 2. Negation prefix ("not " + gt[0])
    neg_ref_cnt = sum(
        answer_match_leo_code(clean_answer("not " + gts[0]), gts)[1]
        for _, _, gts in cleaned_items
    )

    # 3. Non-word-boundary substring false positives for plausible short English words
    # (scored refined_em=1 while the word is NOT a standalone token in any cleaned GT)
    probe_words = ["red", "no", "one", "in", "on", "ten", "art", "ear"]
    non_word_boundary_fps = {}
    for w in probe_words:
        cw = clean_answer(w)
        hits = []
        for qid, q, gts in cleaned_items:
            if answer_match_leo_code(cw, gts)[1] == 1:
                if not any(cw in g.split() for g in gts):
                    hits.append({"id": qid, "question": q, "cleaned_gts": gts})
        non_word_boundary_fps[w] = {
            "count": len(hits),
            "pct": round(100.0 * len(hits) / n, 2),
            "examples": hits[:5],
        }

    # 4. Number-word substring collisions caused by digit-to-word conversion in clean_answer
    # e.g., pred="7" ("seven") matches gt="17" ("seventeen")
    teen_pairs = [("4", "14"), ("6", "16"), ("7", "17"), ("8", "18"), ("9", "19"), ("3", "23")]
    number_collisions = []
    for small, big in teen_pairs:
        cs, cb = clean_answer(small), clean_answer(big)
        for qid, q, gts in cleaned_items:
            if cb in gts and cs not in gts and answer_match_leo_code(cs, gts)[1] == 1:
                number_collisions.append({
                    "id": qid,
                    "question": q,
                    "pred_raw": small,
                    "pred_clean": cs,
                    "gt_clean_matched": cb,
                    "cleaned_gts": gts,
                })

    return {
        "n_questions": n,
        "degenerate_constant_baselines": degenerate_scores,
        "negation_prefix_not_gt0": {
            "em_refined_count": neg_ref_cnt,
            "em_refined_pct": round(100.0 * neg_ref_cnt / n, 2),
        },
        "non_word_boundary_false_positives": non_word_boundary_fps,
        "digit_to_word_number_collisions": number_collisions,
    }


def audit_table_a16(scanqa_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows_out = []
    for row_num, q_paper, gt_paper, pred_paper, case_paper in TABLE_A16_ROWS:
        q_norm = q_paper.lower().rstrip("?").strip()
        matches = [x for x in scanqa_items if x["question"].lower().rstrip("?").strip() == q_norm]
        matched_records = []
        for x in matches:
            gts_raw = [a.strip() for a in x["answers"]]
            gts_clean = [clean_answer(a) for a in gts_raw]
            pred_clean = clean_answer(pred_paper)
            paper_em = strict_em_paper(pred_clean, gts_clean)
            leo_em, leo_ref = answer_match_leo_code(pred_clean, gts_clean)
            gt_paper_clean = clean_answer(gt_paper)
            matched_records.append({
                "question_id": x["question_id"],
                "scene_id": x["scene_id"],
                "raw_gts": gts_raw,
                "cleaned_gts": gts_clean,
                "pred_clean": pred_clean,
                "gt_paper_in_cleaned_gts": gt_paper_clean in gts_clean,
                "pred_paper_in_cleaned_gts": pred_clean in gts_clean,
                "paper_strict_em": paper_em,
                "leo_code_em": leo_em,
                "leo_code_em_refined": leo_ref,
                "strict_em_conflict_with_table_a16": (paper_em == 1 and leo_em == 0),
            })
        rows_out.append({
            "table_a16_row": row_num,
            "question_in_paper": q_paper,
            "gt_shown_in_paper": gt_paper,
            "pred_shown_in_paper": pred_paper,
            "case_in_paper": case_paper,
            "matched_scanqa_val_records": matched_records,
        })
    return rows_out


def run_synthetic_unit_checks() -> dict[str, Any]:
    cases = [
        {
            "name": "Table A.16 Row 1 (val-scene0011-0): exact match shadowed by earlier superstring GT",
            "pred": "brown",
            "gts": ["dark brown", "brown"],
        },
        {
            "name": "Table A.16 Row 5 (val-scene0025-30): exact match shadowed by earlier superstring GT",
            "pred": "black",
            "gts": ["it looks black", "black"],
        },
        {
            "name": "Exact match shadowed by earlier substring GT (case 3 early return)",
            "pred": "dark brown",
            "gts": ["brown", "dark brown"],
        },
        {
            "name": "Empty prediction gets refined_em=1",
            "pred": "",
            "gts": ["wooden chair"],
        },
        {
            "name": "Space-stripping cross-word false positive ('no' inside 'brown office')",
            "pred": "no",
            "gts": ["four brown office chairs"],
        },
        {
            "name": "Intra-word color false positive ('red' inside 'grey colored')",
            "pred": "red",
            "gts": ["grey colored"],
        },
        {
            "name": "Digit-to-word counting false positive ('7' -> 'seven' inside '17' -> 'seventeen')",
            "pred": "7",
            "gts": ["17"],
        },
    ]
    results = []
    for c in cases:
        p = clean_answer(c["pred"])
        gs = [clean_answer(g) for g in c["gts"]]
        p_em = strict_em_paper(p, gs)
        p_ref = refined_em_paper(p, gs)
        l_em, l_ref = answer_match_leo_code(p, gs)
        results.append({
            "name": c["name"],
            "pred_raw": c["pred"],
            "gts_raw": c["gts"],
            "pred_clean": p,
            "gts_clean": gs,
            "paper_strict_em": p_em,
            "leo_code_em": l_em,
            "paper_refined_em": p_ref,
            "leo_code_em_refined": l_ref,
        })
    return {"cases": results}


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify LEO (ICML 2024) ScanQAEvaluator.answer_match defects.")
    parser.add_argument("--annotations-zip", type=Path, default=None, help="Path to LEO official annotations.zip")
    parser.add_argument("--data-dir", type=Path, default=None, help="Directory containing extracted ScanQA/SQA3D/3RScanQA JSON files")
    parser.add_argument("--output-json", type=Path, default=None, help="Optional path to write verification_report.json")
    args = parser.parse_args()

    report: dict[str, Any] = {
        "target_paper": {
            "title": "An Embodied Generalist Agent in 3D World",
            "venue": "ICML 2024 (PMLR 235:20413-20451)",
            "arxiv": "arXiv:2311.12871v3",
            "repo": "https://github.com/embodied-generalist/embodied-generalist",
            "commit": "567f2d809cf8b21289d7fb9d3b616ae9c405cba3",
        },
        "synthetic_unit_checks": run_synthetic_unit_checks(),
    }

    if args.annotations_zip is not None or args.data_dir is not None:
        # Load official ScanQA_v1.0_val.json
        scanqa_bytes, scanqa_src = load_dataset_bytes(
            args.annotations_zip, args.data_dir,
            "annotations/instruction/scanqa/ScanQA_v1.0_val.json",
            "ScanQA_v1.0_val.json",
        )
        scanqa_raw = json.loads(scanqa_bytes)
        scanqa_items = [(x["question_id"], x["question"], x["answers"]) for x in scanqa_raw]

        # Load official SQA3D test annotations + questions
        sqa3d_ann_bytes, sqa3d_ann_src = load_dataset_bytes(
            args.annotations_zip, args.data_dir,
            "annotations/instruction/sqa3d/v1_balanced_sqa_annotations_test_scannetv2.json",
            "v1_balanced_sqa_annotations_test_scannetv2.json",
        )
        sqa3d_q_bytes, sqa3d_q_src = load_dataset_bytes(
            args.annotations_zip, args.data_dir,
            "annotations/instruction/sqa3d/v1_balanced_questions_test_scannetv2.json",
            "v1_balanced_questions_test_scannetv2.json",
        )
        sqa3d_anns = json.loads(sqa3d_ann_bytes)["annotations"]
        sqa3d_qmap = {x["question_id"]: x["question"] for x in json.loads(sqa3d_q_bytes)["questions"]}
        sqa3d_items = [
            (str(a["question_id"]), sqa3d_qmap[a["question_id"]], [m["answer"] for m in a["answers"]])
            for a in sqa3d_anns
        ]

        # Load official 3rscan_qa_val.json (matches Leo3RScanQA.load_anno in data/datasets.py L1019-L1039)
        r3_bytes, r3_src = load_dataset_bytes(
            args.annotations_zip, args.data_dir,
            "annotations/instruction/3rscanqa/3rscan_qa_val.json",
            "3rscan_qa_val.json",
        )
        r3_raw = json.loads(r3_bytes)
        r3_items = []
        for scene_id, scene_obj in r3_raw.items():
            for idx, qa in enumerate(scene_obj["response"]):
                r3_items.append((f"{scene_id}#{idx}", qa["Q"], [a.strip() for a in qa["A"]]))

        report["dataset_checksums"] = {
            "scanqa_val": {"source": scanqa_src, "sha256": sha256_bytes(scanqa_bytes), "n_questions": len(scanqa_items)},
            "sqa3d_test_annotations": {"source": sqa3d_ann_src, "sha256": sha256_bytes(sqa3d_ann_bytes), "n_questions": len(sqa3d_items)},
            "sqa3d_test_questions": {"source": sqa3d_q_src, "sha256": sha256_bytes(sqa3d_q_bytes)},
            "r3scan_qa_val": {"source": r3_src, "sha256": sha256_bytes(r3_bytes), "n_questions": len(r3_items)},
        }

        report["table_a16_audit"] = audit_table_a16(scanqa_raw)
        report["shadowing_analysis"] = {
            "scanqa_val_with_clean_answer": analyze_shadowing(scanqa_items, apply_clean=True),
            "scanqa_val_raw_uncleaned": analyze_shadowing(scanqa_items, apply_clean=False),
            "r3scan_qa_val_with_clean_answer": analyze_shadowing(r3_items, apply_clean=True),
            "sqa3d_test_with_clean_answer": analyze_shadowing(sqa3d_items, apply_clean=True),
        }
        report["refined_em_pathologies"] = {
            "scanqa_val": analyze_refined_em_pathologies(scanqa_items),
            "sqa3d_test": analyze_refined_em_pathologies(sqa3d_items),
            "r3scan_qa_val": analyze_refined_em_pathologies(r3_items),
        }

    # Print concise summary to stdout
    print("=== Synthetic Unit Checks ===")
    for r in report["synthetic_unit_checks"]["cases"]:
        print(
            f"- {r['name']}: paper_strict={r['paper_strict_em']} leo_em={r['leo_code_em']} "
            f"paper_ref={r['paper_refined_em']} leo_ref={r['leo_code_em_refined']}"
        )

    if "shadowing_analysis" in report:
        print("\n=== Dataset Shadowing Analysis (Early-Return Bug) ===")
        for ds_key, s in report["shadowing_analysis"].items():
            print(
                f"- {ds_key}: N={s['n_questions']}, multi_unique={s['questions_with_ge2_unique_gts']} "
                f"({s['questions_with_ge2_unique_gts_pct']}%), "
                f"shadowed_q={s['questions_with_shadowed_gt']} ({s['questions_with_shadowed_gt_pct']}%), "
                f"oracle_shortest_drop={s['oracle_strict_em_pct']['shortest_gt']['drop_pp']} pp, "
                f"oracle_last_drop={s['oracle_strict_em_pct']['last_gt']['drop_pp']} pp"
            )

        print("\n=== Table A.16 Audit Highlights ===")
        for row in report["table_a16_audit"]:
            for rec in row["matched_scanqa_val_records"]:
                if rec["strict_em_conflict_with_table_a16"] or not rec["gt_paper_in_cleaned_gts"]:
                    print(
                        f"- Row {row['table_a16_row']} ({rec['question_id']}): "
                        f"raw_gts={rec['raw_gts']}, paper_gt={row['gt_shown_in_paper']!r}, "
                        f"paper_pred={row['pred_shown_in_paper']!r}, "
                        f"paper_strict_em={rec['paper_strict_em']}, leo_code_em={rec['leo_code_em']}"
                    )

        print("\n=== Refined EM Degenerate Baselines ===")
        for ds_key, p in report["refined_em_pathologies"].items():
            e0 = p["degenerate_constant_baselines"][""]["em_refined_pct"]
            ee = p["degenerate_constant_baselines"]["e"]["em_refined_pct"]
            neg = p["negation_prefix_not_gt0"]["em_refined_pct"]
            print(f"- {ds_key} (N={p['n_questions']}): pred='' -> {e0}%, pred='e' -> {ee}%, pred='not '+gt[0] -> {neg}%")

    if args.output_json is not None:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote JSON report to {args.output_json}")


if __name__ == "__main__":
    main()
