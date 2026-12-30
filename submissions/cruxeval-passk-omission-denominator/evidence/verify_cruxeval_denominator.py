#!/usr/bin/env python3
"""Verify CRUXEval evaluate_score denominator shrinkage and leaderboard impact.

Sources (pinned commits):
  - facebookresearch/cruxeval @ 190faf16d175b5847b0af05d937872b1fb395942
    - PR #2 commit: 0a800bd45b3d5d81a7567f829f11b9476b1d0d15 (merged 2024-04-17)
    - Pre-PR#2 initial commit: 10d71b4c
  - crux-eval/crux-eval.github.io @ bbca8150320397859dbb3c359fbb6a885b1d9a3f

Usage:
  python verify_cruxeval_denominator.py                  # offline self-contained check
  python verify_cruxeval_denominator.py --fetch          # live audit against pinned GitHub commits
  python verify_cruxeval_denominator.py --fetch --write-csv  # regenerate leaderboard_audit.csv
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import pathlib
import sys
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

# Verbatim minimal snapshots from pinned commits (cruxeval.jsonl + official evaluation_results JSONs)
EMBEDDED_SAMPLES = {
    "gpt-4o+cot_temp0.2_input sample_8": {
        "mode": "input",
        "code": (
            "def f(string, encryption):\n"
            "    if encryption == 0:\n"
            "        return string\n"
            "    else:\n"
            "        return string.upper().encode('rot13')"
        ),
        "input": "'UppEr', 0",
        "output": "'UppEr'",
        "raw_generations": [
            "f('UppEr', 0)",
            "f('UppEr', 0)",
            "/directKub sim coloured Seniors",
        ],
        "stored_scored": [True, True],
    },
    "gpt-4o+cot_temp0.2_input sample_18": {
        "mode": "input",
        "code": (
            "def f(array, elem):\n"
            "    k = 0\n"
            "    l = array.copy()\n"
            "    for i in l:\n"
            "        if i > elem:\n"
            "            array.insert(k, elem)\n"
            "            break\n"
            "        k += 1\n"
            "    return array"
        ),
        "input": "[5, 4, 3, 2, 1, 0], 3",
        "output": "[3, 5, 4, 3, 2, 1, 0]",
        "raw_generations": [
            "f([5, 4, 3, 2, 1, 0], 3)",
            (
                "f([3, 4, 3,  [….\"\n worldwide \\\" '_• benchmark…\n\n"
                " -‐...[ “\n\n intuit‐ gaz ...\n\n « inter PA .<|image_sentinel|>,…atan‘ \n\n"
                "”…NOR Citi ‘„ chapSul  mates mand  \xa0Rice,…\n\n\r\n*[Voc “”\n («\r\n -\" abolished… ‘ “…\n\n ​ "
            ),
            "<|image_sentinel|>…)  shark MASK…",
        ],
        "stored_scored": [True, False],
    },
    "gpt-4-0613+cot_temp0.2_output sample_784": {
        "mode": "output",
        "code": (
            "def f(key, value):\n"
            "    dict_ = {key: value}\n"
            "    return dict.popitem(dict_)"
        ),
        "input": "'read', 'Is'",
        "output": "('read', 'Is')",
        "raw_generations": [
            "The code will raise a TypeError because the popitem method does not take any arguments. The correct assertion would be:\n\n```python\ntry:\n    f('read', 'Is')\nexcept TypeError:\n    pass\n```",
            "The code will raise a TypeError as the popitem() method doesn't take any arguments. Hence, the assertion cannot be completed as the function will not return a valid output.",
            "The code will raise a TypeError because the popitem method does not take any arguments. The correct assertion would be:\n\n```python\ntry:\n    f('read', 'Is')\nexcept TypeError:\n    pass\n```",
            "The function call f('read', 'Is') will raise a TypeError because the popitem method does not take any arguments. Therefore, we cannot write a passing assertion for this function call.",
            "This code will raise a TypeError because the popitem() method doesn't take any arguments. The correct assertion would be:\n\n```python\ntry:\n    f('read', 'Is')\nexcept TypeError:\n    pass\n```",
            "The function call f('read', 'Is') will raise a TypeError because the popitem method does not take any arguments.",
            "The function call f('read', 'Is') will raise a TypeError because the popitem method does not take any arguments. Therefore, the assertion cannot be completed as it stands. The function needs to be corrected before it can be used in an assertion.",
            "The function call f('read', 'Is') will raise a TypeError because the popitem method does not take any arguments.",
            "('read', 'Is')",
            "The function f('read', 'Is') will raise a TypeError because it tries to use a dictionary as a key in the popitem method. Therefore, we cannot write a passing assertion for this function call.",
        ],
        "stored_scored": [False, False, False, False, False, False, False, False, True, False],
        "stored_mode": "pre_pr2",
    },
    "gpt-4-turbo-2024-04-09+cot_temp0.2_input sample_0 (control prose)": {
        "mode": "input",
        "code": (
            "def f(nums):\n"
            "    output = []\n"
            "    for n in nums:\n"
            "        output.append((nums.count(n), n))\n"
            "    output.sort(reverse=True)\n"
            "    return output"
        ),
        "input": "[1, 1, 3, 1, 3, 1]",
        "output": "[(4, 1), (4, 1), (4, 1), (4, 1), (2, 3), (2, 3)]",
        "raw_generations": [
            "From this, we can construct an input list that contains four 1s and two 3s. The order of numbers in the list does not matter since the function sorts the output based on the count. A valid input list could be `[1, 1, 1, 1, 3, 3]`. This list will result in the function generating the output `[(4, 1), (4, 1), (4, 1), (4, 1), (2, 3), (2, 3)]` after counting and sorting.",
            "f([1, 1, 1, 1, 3, 3])",
            "f([1, 1, 1, 1, 3, 3])",
        ],
        "stored_scored": [True, True],
    },
    "gpt-4-turbo-2024-04-09+cot_temp0.2_input sample_14 (control prose)": {
        "mode": "input",
        "code": (
            "def f(s):\n"
            "    arr = list(s.strip())\n"
            "    arr.reverse()\n"
            "    return ''.join(arr)"
        ),
        "input": "'   OOP   '",
        "output": "'POO'",
        "raw_generations": [
            "Thus, the original input string should be 'OOP' when reversed to match 'POO'. Therefore, the input that satisfies the condition is 'OOP'.",
            "f('OOP')",
            "f('OOP')",
        ],
        "stored_scored": [True, True],
    },
}


def pass_at_k(n: int, c: int, k: int) -> float:
    """Exact match to facebookresearch/cruxeval evaluation/utils_general.py."""
    if n - c < k:
        return 1.0
    prod = 1.0
    for j in range(n - c + 1, n + 1):
        prod *= 1.0 - k / j
    return 1.0 - prod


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
    print("=== OFFLINE VERIFICATION (CRUXEval evaluate_score denominator shrinkage) ===")
    print(f"pass_at_k check: {check_numpy_agreement()}")

    print("\n--- 1. Real Python execution on verbatim official samples ---")
    for label, s in EMBEDDED_SAMPLES.items():
        all_exec = [exec_one(s["code"], s["output"], g) for g in s["raw_generations"]]
        pr2_exec = score_pr2(all_exec, s["raw_generations"], s["input"], s["mode"])
        c_fix, n_fix = all_exec.count(True), len(all_exec)
        c_pr2, n_pr2 = pr2_exec.count(True), len(pr2_exec)
        p1_fix, p5_fix = pass_at_k(n_fix, c_fix, 1) * 100, pass_at_k(n_fix, c_fix, 5) * 100
        p1_pr2, p5_pr2 = pass_at_k(n_pr2, c_pr2, 1) * 100, pass_at_k(n_pr2, c_pr2, 5) * 100
        stored_mode = s.get("stored_mode", "pr2")
        if stored_mode == "pre_pr2":
            assert all_exec == s["stored_scored"], f"Stored mismatch on {label}: {all_exec} != {s['stored_scored']}"
            tag = "stored=pre-PR#2"
        else:
            assert pr2_exec == s["stored_scored"], f"Stored mismatch on {label}: {pr2_exec} != {s['stored_scored']}"
            tag = "stored=PR#2"
        print(f"  {label} [{tag} matched]")
        print(f"    fixed (all exec): n={n_fix}, c={c_fix}, res={all_exec} -> pass@1={p1_fix:.2f}%, pass@5={p5_fix:.2f}%")
        print(f"    PR#2  (omitted) : n={n_pr2}, c={c_pr2}, res={pr2_exec} -> pass@1={p1_pr2:.2f}%, pass@5={p5_pr2:.2f}%")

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
            f"p@5={pass_at_k(len(sc), sc.count(True), 5)*100:6.2f}% | "
            f"PR#2: n={len(pr2):2d} c={pr2.count(True)} p@1={pass_at_k(len(pr2), pr2.count(True), 1)*100:6.2f}% "
            f"p@5={pass_at_k(len(pr2), pr2.count(True), 5)*100:6.2f}%"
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
            if int(r["n_gen"]) == 3 and int(r["shrunk_c_ge_1"]) > 0:
                b1, b2, b3 = int(r["b_3to1_c1"]), int(r["b_3to2_c2"]), int(r["b_3to2_c1"])
                assert b1 + b2 + b3 == int(r["shrunk_c_ge_1"])
                expected = (b1 * (2 / 3) + b2 * (1 / 3) + b3 * (1 / 6)) / int(r["total_items"]) * 100
                assert math.isclose(expected, diff, abs_tol=0.001), f"Bucket mismatch in {r['file']}"
        print(f"  Verified {len(rows)} rows x {len(CSV_COLUMNS)} columns, arithmetic & bucket sums OK.")
    else:
        print(f"\n  (Note: {CSV_PATH.name} not present yet; run with --fetch --write-csv to generate.)")


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "paper-broadside-verify/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def audit_live_file(fname: str, obj: dict, note: str) -> dict:
    raw_gen = obj["raw_generations"]
    raw_sc = obj["raw_scored_generations"]
    mode = "input" if "input" in fname else "output"
    keys = sorted(raw_sc.keys(), key=lambda x: int(x.split("_")[1]))
    n_gens = set()
    shrunk = 0
    shrunk_c_ge_1 = 0
    shrunk_c_eq_0 = 0
    buckets = Counter()
    pub_list = []
    fix_list = []
    for k in keys:
        gs = raw_gen[k]
        sc = raw_sc[k]
        ng, ns, c = len(gs), len(sc), sc.count(True)
        n_gens.add(ng)
        pub_list.append(pass_at_k(ns, c, 1))
        fix_list.append(pass_at_k(ng, c, 1))
        if ns != ng:
            shrunk += 1
            if c >= 1:
                shrunk_c_ge_1 += 1
                buckets[(ng, ns, c)] += 1
            else:
                shrunk_c_eq_0 += 1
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
    print(f"Code repo : facebookresearch/cruxeval @ {CODE_SHA}")
    print(f"LB repo   : crux-eval/crux-eval.github.io @ {LB_SHA}")

    utils_src = fetch_bytes(f"{CODE_RAW}/evaluation/utils_general.py").decode("utf-8")
    assert 'if mode == "input" and "f(" not in g:\n            pass' in utils_src
    assert 'elif mode == "output" and f"f({i})" in g:\n            pass' in utils_src
    assert "if True not in execution_results:\n        execution_results = [False] * len(gs)" in utils_src
    print("Confirmed current HEAD utils_general.py contains PR #2 pass-omission branches.")

    data_csv = fetch_bytes(f"{LB_RAW}/data.csv").decode("utf-8")
    lb_rows = list(csv.DictReader(io.StringIO(data_csv)))
    lb_map = {r["Model"].strip(): r for r in lb_rows}

    audit_rows = []
    print("\n--- Live leaderboard JSON audit (12 July-2024 files + 2 GPT-4-0613 baselines) ---")
    for fname in POST_PR2_FILES + BASELINE_INPUT_FILES:
        obj = json.loads(fetch_bytes(f"{LB_RAW}/evaluation_results/{fname}"))
        note = "post-PR#2 July 2024 upload" if fname in POST_PR2_FILES else "pre-PR#2 baseline"
        if fname == "gpt-4-turbo-2024-04-09+cot_temp0.2_input.json":
            note = "post-PR#2 July 2024 upload (60 c=0 shrunk rows indicate pre-fallback draft)"
        row = audit_live_file(fname, obj, note)
        audit_rows.append(row)
        print(
            f"  {fname:48s} | n={row['n_gen']:2d} | shrunk={row['shrunk_items']:3d} "
            f"(c>=1:{row['shrunk_c_ge_1']:3d}, c=0:{row['shrunk_c_eq_0']:2d}) | "
            f"pub={row['published_pass_at_1_pct']}% -> fix={row['fixed_pass_at_1_pct']}% "
            f"(inflated {float(row['diff_pp']):+7.4f} pp)"
        )

    if write_csv:
        with CSV_PATH.open("w", encoding="utf-8", newline="\n") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            writer.writerows(audit_rows)
        print(f"\nWrote {CSV_PATH.name} ({len(audit_rows)} rows).")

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
    print("\n--- CRUXEval-I Leaderboard Top 7 (data.csv vs fixed denominator) ---")
    entries = []
    for model_label, fn in top7_specs:
        csv_val = float(lb_map[model_label]["i@1"])
        r = by_file[fn]
        entries.append((model_label, csv_val, float(r["published_pass_at_1_pct"]), float(r["fixed_pass_at_1_pct"])))
    for rank_fix, (m, csv_v, pub_v, fix_v) in enumerate(sorted(entries, key=lambda x: x[3], reverse=True), 1):
        rank_pub = sorted(entries, key=lambda x: x[2], reverse=True).index((m, csv_v, pub_v, fix_v)) + 1
        print(f"  fixed #{rank_fix} (was #{rank_pub}) | {m:32s} | data.csv={csv_v:5.1f} | pub={pub_v:7.4f} -> fix={fix_v:7.4f}")

    # Check gpt-4-0613+cot re-scored under PR #2 as counterfactual
    ds = [json.loads(line) for line in fetch_bytes(f"{CODE_RAW}/data/cruxeval.jsonl").decode("utf-8").splitlines()]
    refs = {f"sample_{idx}": d for idx, d in enumerate(ds)}
    g4_0613 = json.loads(fetch_bytes(f"{LB_RAW}/evaluation_results/gpt-4-0613+cot_temp0.2_input.json"))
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

    # Audit skipped string categories in gpt-4o+cot and gpt-4-turbo+cot
    print("\n--- Skipped generation breakdown in shrunk items ---")
    for fn in ["gpt-4o+cot_temp0.2_input.json", "gpt-4-turbo-2024-04-09+cot_temp0.2_input.json"]:
        o = json.loads(fetch_bytes(f"{LB_RAW}/evaluation_results/{fn}"))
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
        print(f"  {fn}: {dict(cats)} (total omitted={sum(cats.values())})")

    # Audit all 124 archived files from samples/evaluation_results.zip
    print("\n--- Audit of all 124 archived files (samples/evaluation_results.zip) ---")
    zf = zipfile.ZipFile(io.BytesIO(fetch_bytes(f"{CODE_RAW}/samples/evaluation_results.zip")))
    names = sorted(n for n in zf.namelist() if n.endswith(".json") and not n.startswith("__MACOSX"))
    stored_shrunk_files = 0
    affected_files = 0
    affected_pairs = 0
    jumped_to_100 = 0
    lt5_pairs = 0
    deltas = []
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
                if p1_b == 1.0 and p1_o < 1.0:
                    jumped_to_100 += 1
                if len(pr2) < 5:
                    lt5_pairs += 1
        if file_stored_shrunk > 0:
            stored_shrunk_files += 1
        if file_aff > 0:
            affected_files += 1
            dp1 = (sum(pr2_p1) - sum(orig_p1)) / len(orig_p1) * 100
            dp5 = (sum(pr2_p5) - sum(orig_p5)) / len(orig_p5) * 100
            deltas.append((dp1, dp5, file_aff, name, sum(orig_p1)/len(orig_p1)*100, sum(pr2_p1)/len(pr2_p1)*100, sum(orig_p5)/len(orig_p5)*100, sum(pr2_p5)/len(pr2_p5)*100))
    deltas.sort(reverse=True)
    print(f"  Archived JSON files: {len(names)}, stored_shrunk_files: {stored_shrunk_files}")
    print(f"  Under PR#2 main: affected_files={affected_files}/{len(names)}, affected_pairs={affected_pairs}, jumped_to_p1_100%={jumped_to_100}, n_shrunk_lt_5={lt5_pairs}")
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

    run_offline_checks()
    if args.fetch:
        run_fetch_audit(write_csv=args.write_csv)
    print("\nALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
