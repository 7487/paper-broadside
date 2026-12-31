#!/usr/bin/env python3
"""Verify CRUXEval evaluate_score denominator shrinkage and leaderboard impact.

Original script code contributed under MITNC-1.0 (No Claude).

Upstream sources and licenses (referenced via pinned URLs; fetched only with --fetch):
  - facebookresearch/cruxeval @ 190faf16d175b5847b0af05d937872b1fb395942
    - PR #2 commit: 0a800bd45b3d5d81a7567f829f11b9476b1d0d15 (merged 2024-04-17)
    - Pre-PR#2 initial commit: 10d71b4c
    - License: MIT License, Copyright (c) 2023 Meta
  - crux-eval/crux-eval.github.io @ bbca8150320397859dbb3c359fbb6a885b1d9a3f
    - Leaderboard data.csv (2024-12-06 snapshot) and evaluation_results/*.json
    - License: MIT License, Copyright (c) 2023 CRUXEval Team

Usage:
  python verify_cruxeval_denominator.py                     # offline self-contained check (original synthetic examples)
  python verify_cruxeval_denominator.py --fetch             # live audit against pinned GitHub commits
  python verify_cruxeval_denominator.py --fetch --write-csv # regenerate leaderboard_audit.csv
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import pathlib
import urllib.request
import zipfile
from collections import Counter

CODE_SHA = "190faf16d175b5847b0af05d937872b1fb395942"
LB_SHA = "bbca8150320397859dbb3c359fbb6a885b1d9a3f"
CODE_RAW = f"https://raw.githubusercontent.com/facebookresearch/cruxeval/{CODE_SHA}"
LB_RAW = f"https://raw.githubusercontent.com/crux-eval/crux-eval.github.io/{LB_SHA}"

HERE = pathlib.Path(__file__).resolve().parent
CSV_PATH = HERE / "leaderboard_audit.csv"

CSV_COLUMNS = [
    "file",
    "mode",
    "n_gen",
    "total_items",
    "shrunk_items",
    "shrunk_c_ge_1",
    "shrunk_c_eq_0",
    "matched_filter_all",
    "matched_filter_in_shrunk",
    "actual_omitted_entries",
    "all_unmatched_kept_1_false",
    "b_3to1_c1",
    "b_3to2_c2",
    "b_3to2_c1",
    "published_pass_at_1_pct",
    "fixed_pass_at_1_pct",
    "diff_pp",
    "note",
]

POST_PR2_FILES = [
    "gpt-4-turbo-2024-04-09+cot_temp0.2_input.json",
    "gpt-4-turbo-2024-04-09+cot_temp0.2_output.json",
    "gpt-4-turbo-2024-04-09_temp0.2_input.json",
    "gpt-4-turbo-2024-04-09_temp0.2_output.json",
    "gpt-4o+cot_temp0.2_input.json",
    "gpt-4o+cot_temp0.2_output.json",
    "gpt-4o_temp0.2_input.json",
    "gpt-4o_temp0.2_output.json",
    "claude-3-opus-20240229+cot_temp0.2_input.json",
    "claude-3-opus-20240229+cot_temp0.2_output.json",
    "claude-3-opus-20240229_temp0.2_input.json",
    "claude-3-opus-20240229_temp0.2_output.json",
]

BASELINE_INPUT_FILES = [
    "gpt-4-0613+cot_temp0.2_input.json",
    "gpt-4-0613_temp0.2_input.json",
]

# Original self-written offline examples (no verbatim upstream code or model outputs embedded)
SYNTHETIC_EXAMPLES = [
    {
        "label": "n=3 input case (2 valid right + 1 unformatted text)",
        "mode": "input",
        "code": "def f(x):\n    return x + 1",
        "input": "2",
        "output": "3",
        "generations": ["f(2)", "f(2)", "unformatted text without call"],
    },
    {
        "label": "n=10 pass@5 non-strict counterexample (10->9, c=8; both stay 100%)",
        "mode": "input",
        "code": "def f(x):\n    return x * 2",
        "input": "4",
        "output": "8",
        "generations": ["f(4)"] * 8 + ["f(5)", "prose only"],
    },
    {
        "label": "n=10 output guard-branch jump (10->2, c=1; pass@5 guard returns 1.0 when n<5)",
        "mode": "output",
        "code": "def f(x):\n    return x - 1",
        "input": "5",
        "output": "4",
        "generations": ["4", "wrong prose"] + ["error mentioning f(5)"] * 8,
    },
]


def pass_at_k(n: int, c: int, k: int) -> float:
    """Exact match to facebookresearch/cruxeval evaluation/utils_general.py."""
    if n - c < k:
        return 1.0
    prod = 1.0
    for j in range(n - c + 1, n + 1):
        prod *= 1.0 - k / j
    return 1.0 - prod


def format_pass_at_5(n: int, c: int) -> str:
    """Distinguish valid 5-sample estimates (n>=5) from the n<5 guard return of 1.0."""
    val = pass_at_k(n, c, 5) * 100
    if n < 5:
        return f"{val:6.2f}% [guard: n={n}<5, not a valid 5-sample estimate]"
    return f"{val:6.2f}%"


def exec_one(code: str, output: str, gen: str) -> bool:
    ns: dict = {}
    try:
        exec(f"{code}\nassert {output} == {gen}", ns)
        return True
    except Exception:
        return False


def is_skipped_pr2(gen: str, inp: str, mode: str) -> bool:
    if mode == "input" and "f(" not in gen:
        return True
    if mode == "output" and f"f({inp})" in gen:
        return True
    return False


def score_pr2(scored_all: list[bool], gens: list[str], inp: str, mode: str) -> list[bool]:
    kept = [s for g, s in zip(gens, scored_all) if not is_skipped_pr2(g, inp, mode)]
    if True not in kept:
        kept = [False] * len(gens)
    return kept


def check_numpy_agreement() -> str:
    try:
        import numpy as np  # type: ignore

        for n in (1, 2, 3, 5, 10):
            for c in range(n + 1):
                for k in (1, 5):
                    ref = 1.0 if (n - c < k) else float(1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1)))
                    got = pass_at_k(n, c, k)
                    if not math.isclose(got, ref, abs_tol=1e-12):
                        raise AssertionError(f"Mismatch for n={n}, c={c}, k={k}: {got} vs {ref}")
        return f"verified against numpy {np.__version__} (max tol 1e-12)"
    except ImportError:
        return "numpy not installed; used pure-Python formula (math-equivalent)"


def run_offline_checks() -> None:
    print("=== OFFLINE VERIFICATION (self-written synthetic examples; no upstream code/data embedded) ===")
    print(f"pass_at_k check: {check_numpy_agreement()}")

    print("\n--- 1. Self-written Python execution demonstrations ---")
    for ex in SYNTHETIC_EXAMPLES:
        all_exec = [exec_one(ex["code"], ex["output"], g) for g in ex["generations"]]
        pr2_exec = score_pr2(all_exec, ex["generations"], ex["input"], ex["mode"])
        c_fix, n_fix = all_exec.count(True), len(all_exec)
        c_pr2, n_pr2 = pr2_exec.count(True), len(pr2_exec)
        print(f"  {ex['label']}")
        print(f"    fixed (all exec): n={n_fix:2d}, c={c_fix} -> pass@1={pass_at_k(n_fix, c_fix, 1)*100:6.2f}%, pass@5={format_pass_at_5(n_fix, c_fix)}")
        print(f"    PR#2  (omitted) : n={n_pr2:2d}, c={c_pr2} -> pass@1={pass_at_k(n_pr2, c_pr2, 1)*100:6.2f}%, pass@5={format_pass_at_5(n_pr2, c_pr2)}")

    print("\n--- 2. Synthetic monotonicity / cliff paradox (N=10, mode=output) ---")
    scenarios = [
        ("1 right + 9 wrong f(...)", [True] + [False] * 9, ["'ok'"] + ["'wrong'"] * 9),
        ("1 right + 9 cheating f(inp)", [True] + [False] * 9, ["'ok'"] + ["f('x')"] * 9),
        ("0 right + 10 cheating f(inp)", [False] * 10, ["f('x')"] * 10),
    ]
    for name, sc, gs in scenarios:
        pr2 = score_pr2(sc, gs, "'x'", "output")
        print(
            f"  {name:30s} | fixed: n={len(sc):2d} c={sc.count(True)} p@1={pass_at_k(len(sc), sc.count(True), 1)*100:6.2f}% "
            f"p@5={format_pass_at_5(len(sc), sc.count(True))} | "
            f"PR#2: n={len(pr2):2d} c={pr2.count(True)} p@1={pass_at_k(len(pr2), pr2.count(True), 1)*100:6.2f}% "
            f"p@5={format_pass_at_5(len(pr2), pr2.count(True))}"
        )

    print("\n--- 3. Exact bucket arithmetic identities (N_items=800, n_gen=3) ---")
    g4o_delta = (54 * (2 / 3) + 98 * (1 / 3) + 37 * (1 / 6)) / 800 * 100
    g4t_delta = (25 * (2 / 3) + 99 * (1 / 3) + 33 * (1 / 6)) / 800 * 100
    print(f"  gpt-4o+cot_temp0.2_input                : (54*2/3 + 98*1/3 + 37*1/6)/800 = +{g4o_delta:.6f} pp")
    print(f"  gpt-4-turbo-2024-04-09+cot_temp0.2_input: (25*2/3 + 99*1/3 + 33*1/6)/800 = +{g4t_delta:.6f} pp")

    if CSV_PATH.exists():
        print(f"\n--- 4. Checking {CSV_PATH.name} consistency ---")
        with CSV_PATH.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            assert reader.fieldnames == CSV_COLUMNS, f"Unexpected columns: {reader.fieldnames}"
            rows = list(reader)
        assert len(rows) == 14, f"Expected 14 rows, got {len(rows)}"
        for r in rows:
            pub = float(r["published_pass_at_1_pct"])
            fix = float(r["fixed_pass_at_1_pct"])
            diff = float(r["diff_pp"])
            assert math.isclose(pub - fix, diff, abs_tol=0.001), f"Diff mismatch in {r['file']}"
            m_shrunk = int(r["matched_filter_in_shrunk"])
            omitted = int(r["actual_omitted_entries"])
            kept1 = int(r["all_unmatched_kept_1_false"])
            assert m_shrunk - omitted == kept1, f"Matched vs omitted mismatch in {r['file']}: {m_shrunk} - {omitted} != {kept1}"
            if int(r["n_gen"]) == 3 and int(r["shrunk_c_ge_1"]) > 0:
                b1, b2, b3 = int(r["b_3to1_c1"]), int(r["b_3to2_c2"]), int(r["b_3to2_c1"])
                assert b1 + b2 + b3 == int(r["shrunk_c_ge_1"])
                expected = (b1 * (2 / 3) + b2 * (1 / 3) + b3 * (1 / 6)) / int(r["total_items"]) * 100
                assert math.isclose(expected, diff, abs_tol=0.001), f"Bucket mismatch in {r['file']}"
        print(f"  Verified {len(rows)} rows x {len(CSV_COLUMNS)} columns, arithmetic, matched-vs-omitted & bucket sums OK.")
    else:
        print(f"\n  (Note: {CSV_PATH.name} not present yet; run with --fetch --write-csv to generate.)")


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "paper-broadside-verify/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def audit_live_file(fname: str, obj: dict, refs: dict[str, dict], note: str) -> dict:
    raw_gen = obj["raw_generations"]
    raw_sc = obj["raw_scored_generations"]
    mode = "input" if "input" in fname else "output"
    keys = sorted(raw_sc.keys(), key=lambda x: int(x.split("_")[1]))
    n_gens = set()
    shrunk = 0
    shrunk_c_ge_1 = 0
    shrunk_c_eq_0 = 0
    matched_all = 0
    matched_in_shrunk = 0
    actual_omitted = 0
    all_unmatched_kept_1 = 0
    buckets = Counter()
    pub_list = []
    fix_list = []
    for k in keys:
        gs = raw_gen[k]
        sc = raw_sc[k]
        ng, ns, c = len(gs), len(sc), sc.count(True)
        inp = refs[k]["input"]
        m = sum(1 for g in gs if is_skipped_pr2(g, inp, mode))
        matched_all += m
        omitted = ng - ns
        actual_omitted += omitted
        n_gens.add(ng)
        pub_list.append(pass_at_k(ns, c, 1))
        fix_list.append(pass_at_k(ng, c, 1))
        if ns != ng:
            shrunk += 1
            matched_in_shrunk += m
            if c >= 1:
                shrunk_c_ge_1 += 1
                buckets[(ng, ns, c)] += 1
            else:
                shrunk_c_eq_0 += 1
            if m == ng and sc == [False]:
                all_unmatched_kept_1 += 1
            elif m != omitted:
                raise AssertionError(f"Unexpected matched vs omitted delta on {fname} {k}: m={m}, omitted={omitted}, sc={sc}")
    assert len(n_gens) == 1, f"Variable n_gen in {fname}: {n_gens}"
    n_gen = next(iter(n_gens))
    pub_p1 = sum(pub_list) / len(pub_list) * 100
    fix_p1 = sum(fix_list) / len(fix_list) * 100
    json_p1 = float(obj["pass_at_1"])
    assert math.isclose(pub_p1, json_p1, abs_tol=1e-6), f"pass_at_1 mismatch on {fname}: {pub_p1} vs {json_p1}"
    return {
        "file": fname,
        "mode": mode,
        "n_gen": n_gen,
        "total_items": len(keys),
        "shrunk_items": shrunk,
        "shrunk_c_ge_1": shrunk_c_ge_1,
        "shrunk_c_eq_0": shrunk_c_eq_0,
        "matched_filter_all": matched_all,
        "matched_filter_in_shrunk": matched_in_shrunk,
        "actual_omitted_entries": actual_omitted,
        "all_unmatched_kept_1_false": all_unmatched_kept_1,
        "b_3to1_c1": buckets[(3, 1, 1)],
        "b_3to2_c2": buckets[(3, 2, 2)],
        "b_3to2_c1": buckets[(3, 2, 1)],
        "published_pass_at_1_pct": f"{pub_p1:.4f}",
        "fixed_pass_at_1_pct": f"{fix_p1:.4f}",
        "diff_pp": f"{pub_p1 - fix_p1:.4f}",
        "note": note,
    }


def run_fetch_audit(write_csv: bool) -> None:
    print("\n=== LIVE FETCH AUDIT (PINNED GITHUB COMMITS) ===")
    print(f"Code repo : facebookresearch/cruxeval @ {CODE_SHA} (MIT, Copyright (c) 2023 Meta)")
    print(f"LB repo   : crux-eval/crux-eval.github.io @ {LB_SHA} (MIT, Copyright (c) 2023 CRUXEval Team)")

    utils_src = fetch_bytes(f"{CODE_RAW}/evaluation/utils_general.py").decode("utf-8")
    assert 'if mode == "input" and "f(" not in g:\n            pass' in utils_src
    assert 'elif mode == "output" and f"f({i})" in g:\n            pass' in utils_src
    assert "if True not in execution_results:\n        execution_results = [False] * len(gs)" in utils_src
    print("Confirmed HEAD utils_general.py contains PR #2 pass-omission branches.")

    ds = [json.loads(line) for line in fetch_bytes(f"{CODE_RAW}/data/cruxeval.jsonl").decode("utf-8").splitlines()]
    refs = {f"sample_{idx}": d for idx, d in enumerate(ds)}

    data_csv = fetch_bytes(f"{LB_RAW}/data.csv").decode("utf-8")
    lb_rows = list(csv.DictReader(io.StringIO(data_csv)))
    lb_map = {r["Model"].strip(): r for r in lb_rows}

    audit_rows = []
    lb_cache: dict[str, dict] = {}
    print("\n--- 1. Live leaderboard JSON audit (12 July-2024 files + 2 GPT-4-0613 baselines) ---")
    for fname in POST_PR2_FILES + BASELINE_INPUT_FILES:
        obj = json.loads(fetch_bytes(f"{LB_RAW}/evaluation_results/{fname}"))
        lb_cache[fname] = obj
        note = "July 2024 upload" if fname in POST_PR2_FILES else "pre-PR#2 baseline"
        if fname == "gpt-4-turbo-2024-04-09+cot_temp0.2_input.json":
            note = (
                "July 2024 upload; 60 c=0 shrunk rows incl. 8 all-unmatched keeping [False]; "
                "exact historical scoring version unverified (pre-fallback draft is an unconfirmed hypothesis)"
            )
        row = audit_live_file(fname, obj, refs, note)
        audit_rows.append(row)
        print(
            f"  {fname:48s} | n={row['n_gen']:2d} | shrunk={row['shrunk_items']:3d} "
            f"(c>=1:{row['shrunk_c_ge_1']:3d}, c=0:{row['shrunk_c_eq_0']:2d}) | "
            f"match={row['matched_filter_in_shrunk']:3d}/{row['matched_filter_all']:3d} omitted={row['actual_omitted_entries']:3d} kept1={row['all_unmatched_kept_1_false']} | "
            f"pub={row['published_pass_at_1_pct']}% -> fix={row['fixed_pass_at_1_pct']}% ({float(row['diff_pp']):+7.4f} pp)"
        )

    if write_csv:
        with CSV_PATH.open("w", encoding="utf-8", newline="\n") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            writer.writerows(audit_rows)
        print(f"\nWrote {CSV_PATH.name} ({len(audit_rows)} rows x {len(CSV_COLUMNS)} cols).")

    # Live real Python execution check on key samples
    print("\n--- 2. Live Python execution on fetched official samples ---")
    live_targets = [
        ("gpt-4o+cot_temp0.2_input.json", "sample_8", "input"),
        ("gpt-4o+cot_temp0.2_input.json", "sample_18", "input"),
        ("gpt-4-turbo-2024-04-09+cot_temp0.2_input.json", "sample_0", "input"),
        ("gpt-4-turbo-2024-04-09+cot_temp0.2_input.json", "sample_14", "input"),
    ]
    for fn, sid, mode in live_targets:
        d = refs[sid]
        gs = lb_cache[fn]["raw_generations"][sid]
        sc = lb_cache[fn]["raw_scored_generations"][sid]
        all_exec = [exec_one(d["code"], d["output"], g) for g in gs]
        pr2_exec = score_pr2(all_exec, gs, d["input"], mode)
        assert pr2_exec == sc, f"Live exec mismatch on {fn} {sid}: {pr2_exec} != {sc}"
        print(
            f"  {fn} {sid}: all_exec={all_exec} (n={len(all_exec)}, p@1={pass_at_k(len(all_exec), all_exec.count(True), 1)*100:.2f}%) "
            f"| stored={sc} (n={len(sc)}, p@1={pass_at_k(len(sc), sc.count(True), 1)*100:.2f}%)"
        )

    # Compare CRUXEval-I top 7 before vs after
    by_file = {r["file"]: r for r in audit_rows}
    top7_specs = [
        ("gpt-4-turbo-2024-04-09+cot (n=3)", "gpt-4-turbo-2024-04-09+cot_temp0.2_input.json"),
        ("gpt-4o+cot (n=3)", "gpt-4o+cot_temp0.2_input.json"),
        ("gpt-4-0613+cot", "gpt-4-0613+cot_temp0.2_input.json"),
        ("claude-3-opus+cot (n=1)", "claude-3-opus-20240229+cot_temp0.2_input.json"),
        ("gpt-4-0613", "gpt-4-0613_temp0.2_input.json"),
        ("gpt-4-turbo-2024-04-09 (n=3)", "gpt-4-turbo-2024-04-09_temp0.2_input.json"),
        ("gpt-4o (n=3)", "gpt-4o_temp0.2_input.json"),
    ]
    print("\n--- 3. CRUXEval-I Leaderboard Top 7 (bbca8150 data.csv vs counterfactual fixed-denominator) ---")
    entries = []
    for model_label, fn in top7_specs:
        csv_val = float(lb_map[model_label]["i@1"])
        r = by_file[fn]
        entries.append((model_label, csv_val, float(r["published_pass_at_1_pct"]), float(r["fixed_pass_at_1_pct"])))
    for rank_fix, (m, csv_v, pub_v, fix_v) in enumerate(sorted(entries, key=lambda x: x[3], reverse=True), 1):
        rank_pub = sorted(entries, key=lambda x: x[2], reverse=True).index((m, csv_v, pub_v, fix_v)) + 1
        print(f"  fixed #{rank_fix} (was #{rank_pub}) | {m:32s} | data.csv={csv_v:5.1f} | pub={pub_v:7.4f} -> fix={fix_v:7.4f}")

    g4_0613 = lb_cache["gpt-4-0613+cot_temp0.2_input.json"]
    g4_pr2_p1 = []
    g4_pr2_shrunk = 0
    for k, gs in g4_0613["raw_generations"].items():
        sc = g4_0613["raw_scored_generations"][k]
        pr2 = score_pr2(sc, gs, refs[k]["input"], "input")
        if len(pr2) < len(gs):
            g4_pr2_shrunk += 1
        g4_pr2_p1.append(pass_at_k(len(pr2), pr2.count(True), 1))
    print(
        f"\nCounterfactual: gpt-4-0613+cot_temp0.2_input re-scored under PR#2 = "
        f"{sum(g4_pr2_p1)/len(g4_pr2_p1)*100:.4f}% ({g4_pr2_shrunk}/800 shrunk)"
    )

    # Skipped string categories
    print("\n--- 4. Skipped generation breakdown in shrunk items ---")
    for fn in ["gpt-4o+cot_temp0.2_input.json", "gpt-4-turbo-2024-04-09+cot_temp0.2_input.json"]:
        o = lb_cache[fn]
        cats = Counter()
        for k, sc in o["raw_scored_generations"].items():
            gs = o["raw_generations"][k]
            if len(sc) < len(gs):
                for g in gs:
                    if "f(" not in g:
                        if g.strip() == "":
                            cats["empty"] += 1
                        elif "```" in g:
                            cats["markdown_fence"] += 1
                        elif len(g) > 80:
                            cats["long_prose_or_cot"] += 1
                        else:
                            cats["other_short"] += 1
        print(f"  {fn}: {dict(cats)} (matched_in_shrunk={sum(cats.values())})")

    # Audit all 124 archived files from samples/evaluation_results.zip
    print("\n--- 5. Audit of all 124 archived files (samples/evaluation_results.zip) ---")
    zf = zipfile.ZipFile(io.BytesIO(fetch_bytes(f"{CODE_RAW}/samples/evaluation_results.zip")))
    names = sorted(n for n in zf.namelist() if n.endswith(".json") and not n.startswith("__MACOSX"))
    stored_shrunk_files = 0
    total_items = 0
    affected_files = 0
    affected_pairs = 0
    p1_strictly_inc = 0
    p5_already_1 = 0
    p5_strictly_inc = 0
    lt5_pairs = 0
    deltas = []
    sample_784_line = None
    sample_373_line = None
    for name in names:
        obj = json.loads(zf.read(name))
        mode = "input" if "input" in name else "output"
        raw_gen = obj["raw_generations"]
        raw_sc = obj["raw_scored_generations"]
        orig_p1, orig_p5, pr2_p1, pr2_p5 = [], [], [], []
        file_aff = 0
        file_stored_shrunk = 0
        for k, sc in raw_sc.items():
            gs = raw_gen[k]
            total_items += 1
            if len(sc) != len(gs):
                file_stored_shrunk += 1
            pr2 = score_pr2(sc, gs, refs[k]["input"], mode)
            p1_o = pass_at_k(len(sc), sc.count(True), 1)
            p5_o = pass_at_k(len(sc), sc.count(True), 5)
            p1_b = pass_at_k(len(pr2), pr2.count(True), 1)
            p5_b = pass_at_k(len(pr2), pr2.count(True), 5)
            orig_p1.append(p1_o)
            orig_p5.append(p5_o)
            pr2_p1.append(p1_b)
            pr2_p5.append(p5_b)
            if len(pr2) < len(gs):
                file_aff += 1
                affected_pairs += 1
                if p1_b > p1_o + 1e-12:
                    p1_strictly_inc += 1
                if math.isclose(p5_o, 1.0, abs_tol=1e-12):
                    p5_already_1 += 1
                elif p5_b > p5_o + 1e-12:
                    p5_strictly_inc += 1
                if len(pr2) < 5:
                    lt5_pairs += 1
                if name.endswith("gpt-4-0613+cot_temp0.2_output.json") and k == "sample_784":
                    d = refs[k]
                    all_exec = [exec_one(d["code"], d["output"], g) for g in gs]
                    assert all_exec == sc
                    sample_784_line = (
                        f"  {name} {k}: n {len(sc)}->{len(pr2)}, c={pr2.count(True)} | "
                        f"p@1 {p1_o*100:.2f}%->{p1_b*100:.2f}% | "
                        f"p@5 {format_pass_at_5(len(sc), sc.count(True))} -> {format_pass_at_5(len(pr2), pr2.count(True))}"
                    )
                if name.endswith("wizard-34b_temp0.8_input.json") and k == "sample_373":
                    sample_373_line = (
                        f"  {name} {k}: n {len(sc)}->{len(pr2)}, c={pr2.count(True)} | "
                        f"p@1 {p1_o*100:.2f}%->{p1_b*100:.2f}% | "
                        f"p@5 {format_pass_at_5(len(sc), sc.count(True))} -> {format_pass_at_5(len(pr2), pr2.count(True))}"
                    )
        if file_stored_shrunk > 0:
            stored_shrunk_files += 1
        if file_aff > 0:
            affected_files += 1
            dp1 = (sum(pr2_p1) - sum(orig_p1)) / len(orig_p1) * 100
            dp5 = (sum(pr2_p5) - sum(orig_p5)) / len(orig_p5) * 100
            deltas.append((dp1, dp5, file_aff, name, sum(orig_p1)/len(orig_p1)*100, sum(pr2_p1)/len(pr2_p1)*100, sum(orig_p5)/len(orig_p5)*100, sum(pr2_p5)/len(pr2_p5)*100))
    deltas.sort(reverse=True)
    assert total_items == 99200
    assert affected_pairs == p5_already_1 + p5_strictly_inc
    print(f"  Archived JSON files: {len(names)} ({total_items} items), stored_shrunk_files: {stored_shrunk_files}")
    print(
        f"  Under PR#2 main: affected_files={affected_files}/{len(names)}, shrunk_items={affected_pairs}, "
        f"p@1_strictly_inc={p1_strictly_inc}, p@5_already_100%={p5_already_1}, p@5_strictly_inc={p5_strictly_inc}, n_shrunk_lt_5={lt5_pairs}"
    )
    if sample_373_line:
        print(sample_373_line)
    if sample_784_line:
        print(sample_784_line)
    print("  Top 6 archived files by pass@1 inflation:")
    for dp1, dp5, aff, name, op1, bp1, op5, bp5 in deltas[:6]:
        print(f"    {name:56s} | aff={aff:3d} | p1: {op1:5.2f}->{bp1:5.2f} ({dp1:+5.2f}) | p5: {op5:5.2f}->{bp5:5.2f} ({dp5:+5.2f})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify CRUXEval denominator-shrinkage issue.")
    parser.add_argument("--fetch", action="store_true", help="Fetch live data from pinned GitHub commits.")
    parser.add_argument("--write-csv", action="store_true", help="Regenerate leaderboard_audit.csv (requires --fetch).")
    args = parser.parse_args()

    if args.write_csv and not args.fetch:
        parser.error("--write-csv requires --fetch")

    if args.write_csv:
        run_fetch_audit(write_csv=True)
        run_offline_checks()
    else:
        run_offline_checks()
        if args.fetch:
            run_fetch_audit(write_csv=False)
    print("\nALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
