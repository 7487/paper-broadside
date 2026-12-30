#!/usr/bin/env python3
"""Deterministic reproducer for OlympiadBench inference/judge.py argument swap (arXiv:2402.14008v2).

Original script created for Paper Broadside (code/docs license target: MITNC-1.0 (No Claude)).
Minimal logic mirror references OpenBMB/OlympiadBench at commit
ba5b26a7e2849940b598a9159c1190daa2b9175f (Copyright (c) 2024 OpenBMB, MIT License).
Dataset metadata in ./affected_items.csv is sourced from Hothan/OlympiadBench (Apache-2.0).

All runtime checks use explicit raise SystemExit(...) instead of assert so every check
still executes under `python3 -O`.

Usage:
    python3 ./evidence/repro_judge_arg_swap.py                  # offline mirror + CSV check
    python3 ./evidence/repro_judge_arg_swap.py --fetch          # isolated numeric path (stubbed sympy)
    python3 ./evidence/repro_judge_arg_swap.py --fetch --real-sympy  # unmodified MathJudger w/ real sympy+antlr4
    python3 ./evidence/repro_judge_arg_swap.py --scan-hf        # re-scan all 5 OE_TO_* splits (2,673 rows)
"""

from __future__ import annotations

import argparse
import csv
import importlib.metadata
import importlib.util
import json
import re
import sys
import time
import types
import urllib.request
from pathlib import Path

PINNED_SHA = "ba5b26a7e2849940b598a9159c1190daa2b9175f"
BASE_RAW = f"https://raw.githubusercontent.com/OpenBMB/OlympiadBench/{PINNED_SHA}"

EXPECTED_HEADER = [
    "source_split",
    "id",
    "final_answer",
    "error",
    "is_multiple_answer",
    "answer_type",
    "unequal_tolerance",
    "dataset_license_or_note",
]

ALL_OE_TO_SPLITS = [
    ("OE_TO_physics_en_COMP", 236),
    ("OE_TO_maths_zh_COMP", 408),
    ("OE_TO_physics_zh_CEE", 115),
    ("OE_TO_maths_en_COMP", 674),
    ("OE_TO_maths_zh_CEE", 1240),
]

ALLOWED_SPLITS = {"OE_TO_physics_en_COMP", "OE_TO_maths_zh_COMP"}

# Exact verified metadata map for the 8 unequal-tolerance items across 5 OE_TO_* splits
EXPECTED_ITEMS: dict[tuple[str, int], tuple[list[str], str]] = {
    ("OE_TO_physics_en_COMP", 1066): (["$x_0=2.27$ , $\\eta(2.27)=0.457$"], "1e-2,1e-3"),
    ("OE_TO_physics_en_COMP", 1073): (
        ["$V_{\\mathrm{Be}}=2.01 \\times 10^{5}$ , $T_{\\mathrm{c}}=1.13 \\times 10^{7}$"],
        "1e3,1e5",
    ),
    ("OE_TO_physics_en_COMP", 1214): (
        [
            "$\\frac{1}{2}\\left(\\frac{m_{e} \\cdot c^{2}}{m_{e} \\cdot c^{2}+V \\cdot e}\\right)^{2}$, $\\Delta=3.63 \\cdot 10^{-11}$",
            "$\\frac{1}{2}\\left(\\frac{m_{e} \\cdot c^{2}}{V \\cdot e}\\right)^{2}$, $\\Delta=3.63 \\cdot 10^{-11}$",
        ],
        ",1e-12",
    ),
    ("OE_TO_physics_en_COMP", 1215): (
        ["$B=\\frac{2 \\pi \\cdot E}{e \\cdot c \\cdot L}$ , $B=5.50$"],
        ",1e-1",
    ),
    ("OE_TO_physics_en_COMP", 1350): (["142, 293.6"], "1e-0,1e-1"),
    ("OE_TO_physics_en_COMP", 1354): (
        ["$n=3$ , $\\alpha=\\frac{G M_{2}^{3}}{(M_{1}+M_{2})^{2}}$"],
        "0,",
    ),
    ("OE_TO_physics_en_COMP", 1482): (
        ["$\\Phi_{c}(a, \\rho) \\approx \\frac{C \\rho a^{2}}{\\epsilon_{0}}$, $C=0.0947$"],
        ",1e-3",
    ),
    ("OE_TO_maths_zh_COMP", 356): (["$\\hat{y}=0.28 x-0.64, 37.29$"], ",1e-2"),
}


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise SystemExit(f"CHECK FAILED: {msg}")


class MinimalMathJudgerMirror:
    """Offline minimal mirror of MathJudger.judge / numerical_equal numeric path (L67-115, L170-189)."""

    def __init__(self) -> None:
        self.precision = 1e-8

    def numerical_equal(
        self, expression1: str, expression2: str, include_percentage: bool = True
    ) -> bool:
        reference = float(expression1)
        prediction = float(expression2)
        gt_result = [reference / 100, reference, reference * 100] if include_percentage else [reference]
        for item in gt_result:
            if abs(item - prediction) <= self.precision * 1.01:
                return True
        return False

    def judge(self, expression1: str, expression2: str, precision=1e-8) -> bool:
        precision = precision if type(precision) is list else [precision]
        e1 = expression1.strip()
        e2 = expression2.strip()
        if e1 == e2:
            return True
        temp_list1 = [p.strip() for p in re.split(r",", e1) if p.strip()]
        temp_list2 = [p.strip() for p in re.split(r",", e2) if p.strip()]
        if len(precision) <= 1:
            precision = precision * len(temp_list1)
        if len(temp_list1) != len(temp_list2):
            return False

        idx = -1
        while len(temp_list1) != 0:
            idx = (idx + 1) % len(temp_list1)
            item1 = temp_list1[idx]
            self.precision = precision[idx]
            for item2 in temp_list2:
                if self.numerical_equal(item1, item2):
                    temp_list1.remove(item1)
                    temp_list2.remove(item2)
                    precision.remove(self.precision)  # mirrors math_judger.py:109 in-place mutation
                    break
            else:
                return False
        return True


def run_cases(label: str, judger) -> None:
    print(f"=== {label} ===")
    gold = "142, 293.6"
    # Synthetic candidate outputs constructed from real annotation id=1350 (NOT historical model outputs)
    cand_reject = "293.0, 142"   # 293.0 differs from 293.6 by 0.6 (> tol 0.1) -> reject under gold tol
    cand_accept = "293.6, 142.5" # 142.5 differs from 142 by 0.5 (<= tol 1.0); 293.6 exact -> accept

    r_swap_reject = judger.judge(cand_reject, gold, [1.0, 0.1])
    r_swap_accept = judger.judge(cand_accept, gold, [1.0, 0.1])
    r_ok_reject = judger.judge(gold, cand_reject, [1.0, 0.1])
    r_ok_accept = judger.judge(gold, cand_accept, [1.0, 0.1])
    r_same_reject = judger.judge(gold, "142, 293.0", [1.0, 0.1])
    r_same_accept = judger.judge(gold, "142.5, 293.6", [1.0, 0.1])

    print(f"- id=1350 synthetic (should reject) swapped {cand_reject!r} vs {gold!r} -> {r_swap_reject}")
    print(f"- id=1350 synthetic (should accept) swapped {cand_accept!r} vs {gold!r} -> {r_swap_accept}")
    print(f"- id=1350 synthetic (should reject) correct {gold!r} vs {cand_reject!r} -> {r_ok_reject}")
    print(f"- id=1350 synthetic (should accept) correct {gold!r} vs {cand_accept!r} -> {r_ok_accept}")
    print(f"- id=1350 same-order controls: should_reject={r_same_reject}, should_accept={r_same_accept}")

    require(r_swap_reject is True, "swapped should-reject case should return True")
    require(r_swap_accept is False, "swapped should-accept case should return False")
    require(r_ok_reject is False, "correct-order should-reject case should return False")
    require(r_ok_accept is True, "correct-order should-accept case should return True")
    require(r_same_reject is False and r_same_accept is True, "same-order controls failed")

    # Single-answer asymmetry counterexample (synthetic; NOT from historical model outputs)
    sa_correct = judger.judge("5", "500.5", 0.1)   # |500 - 500.5| = 0.5 > 0.101 -> False
    sa_swapped = judger.judge("500.5", "5", 0.1)   # |5.005 - 5| = 0.005 <= 0.101 -> True
    print(f"- Synthetic single-answer asymmetry (tol=0.1): judge('5','500.5',0.1)->{sa_correct} | judge('500.5','5',0.1)->{sa_swapped}")
    require(sa_correct is False and sa_swapped is True, "single-answer asymmetry check failed")

    # Bonus 1: in-place mutation of caller's precision list (math_judger.py:109)
    p_mut = [1.0, 0.1]
    res_mut = judger.judge(gold, "142.5, 293.6", p_mut)
    print(f"- Bonus L109 mutation: res={res_mut}, caller precision list after call={p_mut}")
    require(res_mut is True and p_mut == [], f"expected caller list mutated to [], got {p_mut}")

    # Bonus 2: include_percentage=True default (math_judger.py:170-189)
    pct_500 = judger.judge("5", "500", 1e-8)
    pct_005 = judger.judge("5", "0.05", 1e-8)
    pct_50 = judger.judge("5", "50", 1e-8)
    print(f"- Bonus L170-189 include_percentage=True: ('5','500')->{pct_500}, ('5','0.05')->{pct_005}, control ('5','50')->{pct_50}")
    require(pct_500 is True and pct_005 is True and pct_50 is False, "percentage check failed")


def parse_precisions(err_str: str) -> list[float]:
    return [float(x) if x else 1e-8 for x in err_str.split(",")]


def verify_affected_csv(csv_path: Path) -> list[dict[str, str]]:
    require(csv_path.is_file(), f"missing CSV file: {csv_path}")
    with csv_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == EXPECTED_HEADER, f"unexpected CSV header: {reader.fieldnames}")
        rows = list(reader)

    require(len(rows) == 8, f"expected 8 rows in affected_items.csv, got {len(rows)}")
    seen: set[tuple[str, int]] = set()
    for idx, row in enumerate(rows, start=2):
        require(None not in row, f"CSV row {idx} has overflow column(s)")
        for col in EXPECTED_HEADER:
            val = row.get(col)
            require(val is not None and val != "", f"CSV row {idx} column {col!r} missing/empty")
        require(row["source_split"] in ALLOWED_SPLITS, f"CSV row {idx} unexpected source_split")
        require(row["id"].isdigit() and int(row["id"]) > 0, f"CSV row {idx} invalid id")
        key = (row["source_split"], int(row["id"]))
        require(key not in seen, f"CSV row {idx} duplicate key {key}")
        seen.add(key)

        try:
            fa = json.loads(row["final_answer"])
        except json.JSONDecodeError as exc:
            raise SystemExit(f"CHECK FAILED: CSV row {idx} invalid JSON final_answer: {exc}")
        require(
            isinstance(fa, list) and len(fa) > 0 and all(isinstance(s, str) for s in fa),
            f"CSV row {idx} final_answer must be non-empty list[str]",
        )

        require(row["is_multiple_answer"] in {"true", "false"}, f"CSV row {idx} invalid is_multiple_answer")
        require(row["unequal_tolerance"] == "true", f"CSV row {idx} unequal_tolerance != true")
        require("," in row["error"], f"CSV row {idx} error field lacks comma")
        try:
            precs = parse_precisions(row["error"])
        except ValueError as exc:
            raise SystemExit(f"CHECK FAILED: CSV row {idx} invalid precision float: {exc}")
        require(len(set(precs)) > 1, f"CSV row {idx} tolerances are not unequal: {precs}")
        require(row["dataset_license_or_note"].startswith("apache-2.0;"), f"CSV row {idx} unexpected license prefix")

        require(key in EXPECTED_ITEMS, f"CSV row {idx} unexpected key {key}")
        exp_fa, exp_err = EXPECTED_ITEMS[key]
        require(fa == exp_fa, f"CSV row {idx} final_answer mismatch for {key}")
        require(row["error"] == exp_err, f"CSV row {idx} error mismatch for {key}")

    require(seen == set(EXPECTED_ITEMS.keys()), "CSV key set mismatch vs pinned 8-item map")
    print(f"- affected_items.csv check: {len(rows)} rows x {len(EXPECTED_HEADER)} cols, content/uniqueness/tolerance verified, OK.")
    return rows


def fetch_url(url: str, retries: int = 3) -> str:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "python-urllib/repro-olympiadbench"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8")
        except Exception as exc:
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
    raise SystemExit(f"CHECK FAILED: failed fetching {url}: {last_err}")


def fetch_repo_text(rel_path: str) -> str:
    return fetch_url(f"{BASE_RAW}/{rel_path}")


def load_isolated_numeric_math_judger(src: str):
    """Load math_judger.py with stubbed sympy imports; isolate numerical_equal only."""
    fake_sympy = types.ModuleType("sympy")
    fake_sympy.simplify = lambda x: x
    fake_sympy.Eq = lambda a, b: False
    fake_sympy.sympify = lambda x: x
    fake_sympy.evalf = lambda x: x
    fake_sympy.Pow = object
    fake_parsing = types.ModuleType("sympy.parsing")
    fake_latex = types.ModuleType("sympy.parsing.latex")
    fake_latex.parse_latex = lambda x: x
    saved = {k: sys.modules.get(k) for k in ("sympy", "sympy.parsing", "sympy.parsing.latex")}
    sys.modules["sympy"] = fake_sympy
    sys.modules["sympy.parsing"] = fake_parsing
    sys.modules["sympy.parsing.latex"] = fake_latex
    try:
        mod = types.ModuleType("olympiadbench_isolated_math_judger")
        exec(compile(src, "inference/code/math_judger.py", "exec"), mod.__dict__)
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    judger = mod.MathJudger()
    judger.expression_equal = lambda _a, _b: False
    judger.equation_equal = lambda _a, _b: False
    return judger


def load_real_sympy_math_judger(src: str):
    """Load unmodified math_judger.py with REAL sympy and antlr4 (zero monkey-patching)."""
    require(
        importlib.util.find_spec("sympy") is not None
        and importlib.util.find_spec("antlr4") is not None,
        "--real-sympy requires sympy and antlr4-python3-runtime installed in this Python environment",
    )
    import antlr4  # noqa: F401
    import sympy  # noqa: F401

    antlr_ver = importlib.metadata.version("antlr4-python3-runtime")
    print(f"- Real dependencies loaded: sympy={sympy.__version__}, antlr4-python3-runtime={antlr_ver}")
    mod = types.ModuleType("olympiadbench_real_math_judger")
    exec(compile(src, "inference/code/math_judger.py", "exec"), mod.__dict__)
    return mod.MathJudger()


def verify_live(real_sympy: bool) -> None:
    print()
    judge_lines = fetch_repo_text("inference/judge.py").splitlines()
    mj_src = fetch_repo_text("inference/code/math_judger.py")
    mj_lines = mj_src.splitlines()
    asj_lines = fetch_repo_text("eval/auto_scoring_judge.py").splitlines()

    for ln in (78, 84, 87, 89):
        require(
            "judger.judge(model_answer, question['final_answer'][0]" in judge_lines[ln - 1],
            f"inference/judge.py:{ln} did not match reversed-arg pattern",
        )
    require("Ground_Truth" in mj_lines[67], "math_judger.py:68 missing Ground_Truth comment")
    require("self.precision = precision[idx]" in mj_lines[101], "math_judger.py:102 missing precision[idx]")
    require("precision.remove(self.precision)" in mj_lines[108], "math_judger.py:109 missing precision.remove")
    require(
        "include_percentage: bool = True" in mj_lines[169]
        and "reference / 100, reference, reference * 100" in mj_lines[180],
        "math_judger.py:170-181 missing include_percentage logic",
    )
    require(
        "judger.judge(ground_truth, model_output, precision)" in mj_lines[454],
        "math_judger.py:455 missing (ground_truth, model_output, precision)",
    )
    require(
        "scorer.judge(ground_truth, model_output, precision)" in asj_lines[377],
        "eval/auto_scoring_judge.py:378 missing (ground_truth, model_output, precision)",
    )
    print(f"- Live source line checks passed at {PINNED_SHA}.")

    if real_sympy:
        live_judger = load_real_sympy_math_judger(mj_src)
        run_cases(f"LIVE Unmodified MathJudger with real sympy+antlr4 ({PINNED_SHA})", live_judger)
    else:
        live_judger = load_isolated_numeric_math_judger(mj_src)
        run_cases(
            "LIVE MathJudger numeric-path isolated (stubbed sympy & expression/equation branches)",
            live_judger,
        )


def scan_hf_oe_to(csv_rows: list[dict[str, str]]) -> None:
    print()
    print("=== LIVE HF datasets-server scan across all 5 OE_TO_* splits ===")
    found: dict[tuple[str, int], tuple[list[str], str, str, str]] = {}
    total_scanned = 0
    for cfg, expected_count in ALL_OE_TO_SPLITS:
        offset = 0
        split_found = 0
        while True:
            url = (
                "https://datasets-server.huggingface.co/rows"
                f"?dataset=Hothan%2FOlympiadBench&config={cfg}&split=train&offset={offset}&length=100"
            )
            data = json.loads(fetch_url(url))
            rows = data.get("rows", [])
            if not rows:
                break
            for item in rows:
                r = item["row"]
                err = r.get("error")
                if err and "," in str(err):
                    precs = parse_precisions(str(err))
                    if len(set(precs)) > 1:
                        key = (cfg, int(r["id"]))
                        found[key] = (
                            r["final_answer"],
                            str(err),
                            str(r["is_multiple_answer"]).lower(),
                            str(r["answer_type"]),
                        )
                        split_found += 1
            offset += len(rows)
            if offset >= data.get("num_rows_total", 0):
                break
            time.sleep(0.15)
        require(offset == expected_count, f"{cfg}: scanned {offset} != expected {expected_count}")
        total_scanned += offset
        print(f"- {cfg}: scanned={offset}, unequal_tolerance_candidates={split_found}")

    require(total_scanned == 2673, f"expected 2673 total rows, got {total_scanned}")
    csv_map = {
        (r["source_split"], int(r["id"])): (
            json.loads(r["final_answer"]),
            r["error"],
            r["is_multiple_answer"],
            r["answer_type"],
        )
        for r in csv_rows
    }
    require(found == csv_map, f"HF scan mismatch vs affected_items.csv: found={sorted(found)} csv={sorted(csv_map)}")
    print(f"- HF scan total={total_scanned} rows; exact 8-item parity with affected_items.csv OK.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce OlympiadBench judge.py arg swap.")
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Fetch pinned OpenBMB/OlympiadBench files and run MathJudger (numeric path isolated by default).",
    )
    parser.add_argument(
        "--real-sympy",
        action="store_true",
        help="With --fetch, run unmodified MathJudger using real sympy & antlr4 (no monkey-patching).",
    )
    parser.add_argument(
        "--scan-hf",
        action="store_true",
        help="Re-scan all 5 OE_TO_* splits (2,673 rows) on Hothan/OlympiadBench and verify affected_items.csv.",
    )
    args = parser.parse_args()
    if args.real_sympy and not args.fetch:
        raise SystemExit("CHECK FAILED: --real-sympy must be used together with --fetch")

    run_cases(
        "OFFLINE Minimal Mirror Check (internal snapshot only; use --fetch for live GitHub)",
        MinimalMathJudgerMirror(),
    )
    csv_rows = verify_affected_csv(Path(__file__).with_name("affected_items.csv"))

    if args.fetch:
        verify_live(real_sympy=args.real_sympy)
    if args.scan_hf:
        scan_hf_oe_to(csv_rows)

    print("\nALL CHECKS PASSED.")


if __name__ == "__main__":
    main()
