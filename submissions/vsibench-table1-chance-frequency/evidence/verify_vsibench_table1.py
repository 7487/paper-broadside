#!/usr/bin/env python3
"""Independent verification script for VSI-Bench (CVPR 2025, arXiv:2412.14171v2) Table 1.

License: MIT
Dependencies: Python 3 standard library only.

This script verifies:
1. Equal-weight 8-task arithmetic mean for all 20 rows with an `Avg.` entry in Table 1
   (`camera_ready.tex`, lines 316-347, SHA-256: 5a00467eb264990ee1bc2ff79595b85651d1f307d337590e29051a974a9fdf08).
2. Sample-weighted mean of the `Chance Level (Frequency)` row using official test set counts.
3. Sensitivity analysis for the `Rel. Dir.` value required to yield `Avg. = 34.0`.
4. (Optional, with `--test-jsonl`) Re-computation of task counts and both letter-frequency
   and semantic-option-frequency baselines on `nyu-visionx/VSI-Bench` `test.jsonl`.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Sequence, Tuple

TASKS: Tuple[str, ...] = (
    "Obj. Count",
    "Abs. Dist.",
    "Obj. Size",
    "Room Size",
    "Rel. Dist.",
    "Rel. Dir.",
    "Route Plan",
    "Appr. Order",
)

# Official task counts from nyu-visionx/VSI-Bench test.jsonl
# (commit 3a6a1cf9ac54c403509b15260897cc6ddc41b408, 5,130 questions total).
DEFAULT_TASK_COUNTS: Dict[str, int] = {
    "Obj. Count": 565,
    "Abs. Dist.": 834,
    "Obj. Size": 953,
    "Room Size": 288,
    "Rel. Dist.": 710,
    "Rel. Dir.": 968,  # 217 (easy) + 378 (medium) + 373 (hard)
    "Route Plan": 194,
    "Appr. Order": 618,
}

# All 20 non-commented rows with a numeric Avg. column in Table 1 of arXiv:2412.14171v2
# (`camera_ready.tex`, lines 316-347).
# Format: (group, method_name, printed_avg, (8 task scores in TASKS order))
TABLE1_ROWS: Tuple[Tuple[str, str, float, Tuple[float, ...]], ...] = (
    ("Baseline", "Chance Level (Frequency)", 34.0, (62.1, 32.0, 29.9, 33.1, 25.1, 47.9, 28.4, 25.2)),
    ("VSI-Bench-tiny", "Human Level", 79.2, (94.3, 47.0, 60.4, 45.9, 94.7, 95.8, 95.8, 100.0)),
    ("VSI-Bench-tiny", "Gemini-1.5 Flash (tiny)", 45.7, (50.8, 33.6, 56.5, 45.2, 48.0, 39.8, 32.7, 59.2)),
    ("VSI-Bench-tiny", "Gemini-1.5 Pro (tiny)", 48.8, (49.6, 28.8, 58.6, 49.4, 46.0, 48.1, 42.0, 68.0)),
    ("VSI-Bench-tiny", "Gemini-2.0 Flash (tiny)", 45.4, (52.4, 30.6, 66.7, 31.8, 56.0, 46.3, 24.5, 55.1)),
    ("Proprietary (API)", "GPT-4o", 34.0, (46.2, 5.3, 43.8, 38.2, 37.0, 41.3, 31.5, 28.5)),
    ("Proprietary (API)", "Gemini-1.5 Flash", 42.1, (49.8, 30.8, 53.5, 54.4, 37.7, 41.0, 31.5, 37.8)),
    ("Proprietary (API)", "Gemini-1.5 Pro", 45.4, (56.2, 30.9, 64.1, 43.6, 51.3, 46.3, 36.0, 34.6)),
    ("Open-source", "InternVL2-2B", 26.5, (25.7, 24.0, 20.0, 29.2, 32.1, 44.1, 30.4, 6.3)),
    ("Open-source", "InternVL2-8B", 37.5, (31.3, 29.0, 48.9, 44.2, 38.0, 33.4, 28.9, 46.4)),
    ("Open-source", "InternVL2-40B", 37.0, (41.3, 26.2, 48.2, 27.5, 47.6, 32.7, 27.8, 44.7)),
    ("Open-source", "LongVILA-8B", 21.6, (29.1, 9.1, 16.7, 0.0, 29.6, 30.7, 32.5, 25.5)),
    ("Open-source", "VILA-1.5-8B", 28.9, (17.4, 21.8, 50.3, 18.8, 32.1, 34.8, 31.0, 24.8)),
    ("Open-source", "VILA-1.5-40B", 31.2, (22.4, 24.8, 48.7, 22.7, 40.5, 25.7, 31.5, 32.9)),
    ("Open-source", "LongVA-7B", 29.2, (38.0, 16.6, 38.9, 22.2, 33.1, 43.3, 25.4, 15.7)),
    ("Open-source", "LLaVA-Video-7B", 35.6, (48.5, 14.0, 47.8, 24.2, 43.5, 42.4, 34.0, 30.6)),
    ("Open-source", "LLaVA-Video-72B", 40.9, (48.9, 22.8, 57.4, 35.3, 42.4, 36.7, 35.0, 48.6)),
    ("Open-source", "LLaVA-OneVision-0.5B", 28.0, (46.1, 28.4, 15.4, 28.3, 28.9, 36.9, 34.5, 5.8)),
    ("Open-source", "LLaVA-OneVision-7B", 32.4, (47.7, 20.2, 47.4, 12.3, 42.5, 35.2, 29.4, 24.4)),
    ("Open-source", "LLaVA-OneVision-72B", 40.2, (43.5, 23.9, 57.6, 37.5, 42.5, 39.9, 32.5, 44.6)),
)

EXPECTED_TEST_JSONL_SHA256 = (
    "aa3ff8cc2010e555f4f865ff96483812ec0b275005b68562f53bb114ad4db9db"
)


def compute_sha256(file_path: Path) -> str:
    """Compute the SHA-256 hex digest of a file.

    Args:
        file_path: Path to the file to hash.

    Returns:
        Lowercase hexadecimal SHA-256 digest string.

    Raises:
        OSError: If the file cannot be opened or read.
    """
    hasher = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def equal_weight_mean(values: Sequence[float]) -> float:
    """Compute the unweighted arithmetic mean of numeric scores.

    Args:
        values: Non-empty sequence of numeric values.

    Returns:
        Arithmetic mean as a float.

    Raises:
        ValueError: If `values` is empty.
    """
    if not values:
        raise ValueError("values must be non-empty")
    return sum(values) / len(values)


def weighted_mean(values: Sequence[float], weights: Sequence[int]) -> float:
    """Compute the weighted arithmetic mean of scores.

    Args:
        values: Sequence of numeric scores.
        weights: Sequence of non-negative integer weights matching `values`.

    Returns:
        Weighted arithmetic mean as a float.

    Raises:
        ValueError: If lengths mismatch or total weight is not positive.
    """
    if len(values) != len(weights):
        raise ValueError("values and weights must have the same length")
    total_weight = sum(weights)
    if total_weight <= 0:
        raise ValueError("total weight must be positive")
    return sum(v * w for v, w in zip(values, weights)) / total_weight


def extract_option_text(options: Sequence[str], letter: str) -> str:
    """Extract the normalized semantic text corresponding to an answer choice letter.

    Args:
        options: Sequence of choice strings such as `"A. left"`.
        letter: Ground-truth choice letter such as `"A"`.

    Returns:
        Lowercased, stripped semantic option text.

    Raises:
        ValueError: If no option matches the given choice letter prefix.
    """
    target = letter.strip()
    prefixes = (f"{target}.", f"{target})", f"{target}:")
    for raw_opt in options:
        opt = str(raw_opt).strip()
        for prefix in prefixes:
            if opt.startswith(prefix):
                return opt[len(prefix) :].strip().lower()
    raise ValueError(f"Choice letter {target!r} not found in options")


def analyze_table1() -> None:
    """Print row-by-row arithmetic verification of all 20 rows in VSI-Bench Table 1.

    Args:
        None.

    Returns:
        None. Prints formatted verification tables and discrepancy metrics to stdout.

    Raises:
        ValueError: If any table row does not contain 8 task scores.
    """
    print("=" * 78)
    print("1. Table 1 Row-by-Row Equal-Weight 8-Task Mean Verification (arXiv:2412.14171v2)")
    print("=" * 78)
    print(f"{'Method':<26} {'Printed':>8} {'EqMean':>9} {'Diff(pp)':>10} {'Status':>10}")
    print("-" * 78)

    other_max_abs_diff = 0.0
    freq_row: Tuple[str, str, float, Tuple[float, ...]] | None = None

    for _group, name, printed_avg, scores in TABLE1_ROWS:
        if len(scores) != len(TASKS):
            raise ValueError(f"Row {name!r} expected {len(TASKS)} scores, got {len(scores)}")
        eq_mean = equal_weight_mean(scores)
        diff = eq_mean - printed_avg
        is_outlier = abs(diff) > 0.0500001
        status = "ANOMALY" if is_outlier else "OK"
        print(f"{name:<26} {printed_avg:>8.1f} {eq_mean:>9.4f} {diff:>+10.4f} {status:>10}")
        if name == "Chance Level (Frequency)":
            freq_row = (_group, name, printed_avg, scores)
        else:
            other_max_abs_diff = max(other_max_abs_diff, abs(diff))

    assert freq_row is not None
    _, _, printed_avg, freq_scores = freq_row
    eq_mean = equal_weight_mean(freq_scores)
    counts_seq = [DEFAULT_TASK_COUNTS[t] for t in TASKS]
    w_mean = weighted_mean(freq_scores, counts_seq)

    sum_other_7 = sum(freq_scores) - freq_scores[5]
    rel_dir_low = 33.95 * 8 - sum_other_7
    rel_dir_high = 34.05 * 8 - sum_other_7
    mean_with_random_reldir = (sum_other_7 + 36.1) / 8.0

    # Open-source count below baseline threshold
    open_rows = [r for r in TABLE1_ROWS if r[0] == "Open-source"]
    below_34 = sum(1 for r in open_rows if r[2] < 34.0)
    below_355 = sum(1 for r in open_rows if r[2] < 35.5)
    gpt4o_avg = next(r[2] for r in TABLE1_ROWS if r[1] == "GPT-4o")
    gpt4o_eq = equal_weight_mean(next(r[3] for r in TABLE1_ROWS if r[1] == "GPT-4o"))

    print("-" * 78)
    print(f"Max |EqMean - Printed| across the other 19 rows : {other_max_abs_diff:.4f} pp (rounding tol: 0.0500 pp)")
    print(f"Chance Level (Frequency) 8-column sum           : {sum(freq_scores):.1f}")
    print(f"Chance Level (Frequency) equal-weight mean      : {eq_mean:.4f} (rounds to {eq_mean:.1f}, diff {eq_mean - printed_avg:+.4f} pp)")
    print(f"Chance Level (Frequency) sample-weighted mean   : {w_mean:.4f} (rounds to {w_mean:.1f}, N={sum(counts_seq)})")
    print(f"Sum of other 7 columns (excluding Rel. Dir.)    : {sum_other_7:.1f}")
    print(f"Rel. Dir. range needed for Avg. in [33.95,34.05): [{rel_dir_low:.2f}, {rel_dir_high:.2f})")
    print(f"Equal-weight mean if Rel. Dir. = 36.1 (Random)  : {mean_with_random_reldir:.4f} (rounds to {mean_with_random_reldir:.1f})")
    print(f"GPT-4o printed Avg. / equal-weight mean         : {gpt4o_avg:.1f} / {gpt4o_eq:.4f}")
    print(f"Open-source models below 34.0 vs below 35.5     : {below_34}/{len(open_rows)} vs {below_355}/{len(open_rows)}")


def analyze_test_jsonl(jsonl_path: Path) -> None:
    """Verify task counts and frequency baselines directly on official `test.jsonl`.

    Args:
        jsonl_path: Path to the `nyu-visionx/VSI-Bench` `test.jsonl` file.

    Returns:
        None. Prints summary statistics and SHA-256 to stdout without reproducing any
        question text or local absolute file paths.

    Raises:
        OSError: If `jsonl_path` cannot be read.
        ValueError: If JSON parsing fails or required fields are missing.
    """
    digest = compute_sha256(jsonl_path)
    by_type: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    total_rows = 0

    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at line {line_no}") from exc
            qtype = record.get("question_type")
            if not isinstance(qtype, str):
                raise ValueError(f"Missing string question_type at line {line_no}")
            by_type[qtype].append(record)
            total_rows += 1

    print()
    print("=" * 78)
    print("2. Official test.jsonl Verification (Aggregate Statistics Only)")
    print("=" * 78)
    print(f"Input filename : {jsonl_path.name}")
    print(f"SHA-256        : {digest}")
    print(f"Matches pinned : {digest == EXPECTED_TEST_JSONL_SHA256}")
    print(f"Total questions: {total_rows}")

    # Recompute 8-task sample counts and sample-weighted mean
    actual_task_counts = {
        "Obj. Count": len(by_type["object_counting"]),
        "Abs. Dist.": len(by_type["object_abs_distance"]),
        "Obj. Size": len(by_type["object_size_estimation"]),
        "Room Size": len(by_type["room_size_estimation"]),
        "Rel. Dist.": len(by_type["object_rel_distance"]),
        "Rel. Dir.": (
            len(by_type["object_rel_direction_easy"])
            + len(by_type["object_rel_direction_medium"])
            + len(by_type["object_rel_direction_hard"])
        ),
        "Route Plan": len(by_type["route_planning"]),
        "Appr. Order": len(by_type["obj_appearance_order"]),
    }

    print()
    print("8-Task Question Counts:")
    for task in TASKS:
        print(f"  {task:<12}: {actual_task_counts[task]}")

    freq_scores = TABLE1_ROWS[0][3]
    actual_w_mean = weighted_mean(freq_scores, [actual_task_counts[t] for t in TASKS])
    print(f"Sample-weighted mean from test.jsonl counts: {actual_w_mean:.4f} (rounds to {actual_w_mean:.1f})")

    # Recompute letter-frequency baseline across all 4 MCA tasks
    print()
    print("MCA Choice-Letter Frequency Baselines:")
    other_mca = [
        ("object_rel_distance", "Rel. Dist.", 25.1),
        ("route_planning", "Route Plan", 28.4),
        ("obj_appearance_order", "Appr. Order", 25.2),
    ]
    for qtype, col_name, printed in other_mca:
        items = by_type[qtype]
        letter_counts = Counter(str(x["ground_truth"]).strip() for x in items)
        top_letter, top_cnt = letter_counts.most_common(1)[0]
        acc = top_cnt / len(items) * 100.0
        print(
            f"  {qtype:<24} ({col_name:<11}): n={len(items):4d}, "
            f"top_letter={top_letter} ({top_cnt}/{len(items)} = {acc:.3f}%), Table 1={printed:.1f}"
        )

    # Recompute both baselines for object_rel_direction sub-tasks
    print()
    print("object_rel_direction Sub-task Frequency Baselines (Letter vs. Semantic Text):")
    dir_subtasks = (
        "object_rel_direction_easy",
        "object_rel_direction_medium",
        "object_rel_direction_hard",
    )
    letter_accs: List[float] = []
    semantic_accs: List[float] = []

    for sub in dir_subtasks:
        items = by_type[sub]
        letter_counts = Counter(str(x["ground_truth"]).strip() for x in items)
        top_letter, top_l_cnt = letter_counts.most_common(1)[0]
        l_acc = top_l_cnt / len(items) * 100.0
        letter_accs.append(l_acc)

        sem_counts = Counter(
            extract_option_text(x["options"], str(x["ground_truth"])) for x in items
        )
        top_sem, top_s_cnt = sem_counts.most_common(1)[0]
        s_acc = top_s_cnt / len(items) * 100.0
        semantic_accs.append(s_acc)

        dist_str = ", ".join(f"{k}: {v}" for k, v in sem_counts.most_common())
        print(
            f"  {sub:<28}: n={len(items):3d} | "
            f"letter {top_letter}={top_l_cnt}/{len(items)} ({l_acc:.3f}%) | "
            f"semantic '{top_sem}'={top_s_cnt}/{len(items)} ({s_acc:.3f}%) | "
            f"dist=[{dist_str}]"
        )

    dir_letter_mean = equal_weight_mean(letter_accs)
    dir_semantic_mean = equal_weight_mean(semantic_accs)
    sum_other_7 = sum(freq_scores) - freq_scores[5]
    avg_with_letter = (sum_other_7 + dir_letter_mean) / 8.0
    avg_with_semantic = (sum_other_7 + dir_semantic_mean) / 8.0

    print("-" * 78)
    print(f"Rel. Dir. 3-subset equal-weight mean (choice letter) : {dir_letter_mean:.4f}% (rounds to {dir_letter_mean:.1f}%)")
    print(f"Rel. Dir. 3-subset equal-weight mean (semantic text) : {dir_semantic_mean:.4f}% (rounds to {dir_semantic_mean:.1f}%)")
    print(f"Table 1 Avg. if Rel. Dir. = {dir_letter_mean:.4f}% (letter)   : {avg_with_letter:.4f}% (rounds to {avg_with_letter:.1f}%)")
    print(f"Table 1 Avg. if Rel. Dir. = {dir_semantic_mean:.4f}% (semantic) : {avg_with_semantic:.4f}% (rounds to {avg_with_semantic:.1f}%)")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for the verification script.

    Args:
        argv: Optional list of CLI argument strings; defaults to `sys.argv[1:]`.

    Returns:
        Parsed `argparse.Namespace` containing optional `test_jsonl` path.

    Raises:
        SystemExit: If invalid CLI arguments are supplied.
    """
    parser = argparse.ArgumentParser(
        description="Verify VSI-Bench Table 1 equal-weight averages and frequency baselines."
    )
    parser.add_argument(
        "--test-jsonl",
        type=Path,
        default=None,
        help="Optional path to official nyu-visionx/VSI-Bench test.jsonl",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for CLI execution.

    Args:
        argv: Optional list of CLI argument strings.

    Returns:
        Exit status code (0 on success).

    Raises:
        OSError: If an input file path cannot be read.
        ValueError: If input data fails structural validation.
    """
    args = parse_args(argv)
    analyze_table1()
    if args.test_jsonl is not None:
        analyze_test_jsonl(args.test_jsonl)
    return 0


if __name__ == "__main__":
    sys.exit(main())
