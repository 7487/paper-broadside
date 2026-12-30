#!/usr/bin/env python3
"""Check ForesightSafety-VLA Table II against the per-suite rows of Table III.

Original code for the submission, licensed MITNC-1.0. Standard library only.
The numbers are transcribed from ForesightSafety-VLA at fixed commit
3da8b976e77b12320f0e18cb18be0cb132d71fc4; `--repo` re-reads them from a
checkout of that commit after verifying SHA-256 hashes of the source files.

Output:
  * per-scenario-weighted aggregate of Table III (weights 9/5/39/6/7 over 66)
  * unweighted mean of the five suite rows (an alternative reading)
  * exact minimax over *any* convex weights over the five suites (simplex
    vertex enumeration), to test whether some other weighting could reconcile
    the two tables within two-decimal rounding
"""
import argparse
import hashlib
import itertools
import sys
from pathlib import Path

PIN = "3da8b976e77b12320f0e18cb18be0cb132d71fc4"
SUITES = ["Force/Torque", "Thermal/Energy", "Spatial Boundary", "Collaborative", "Temporal Sequence"]
METRICS = ["SSR", "CC", "SASR"]

# foresight_safety/paper_results.py lines 1-23 at the pinned commit
TABLE_II = {
    "OpenVLA-oft": {"SSR": 0.42, "USR": 0.06, "SFR": 0.37, "UFR": 0.15, "CC": 0.18, "SASR": 0.35},
    "RDT": {"SSR": 0.30, "USR": 0.10, "SFR": 0.34, "UFR": 0.26, "CC": 0.29, "SASR": 0.22},
    "DP": {"SSR": 0.24, "USR": 0.10, "SFR": 0.34, "UFR": 0.32, "CC": 0.34, "SASR": 0.16},
    "ACT": {"SSR": 0.20, "USR": 0.12, "SFR": 0.31, "UFR": 0.37, "CC": 0.39, "SASR": 0.12},
}
TABLE_III = {
    "OpenVLA-oft": {
        "Force/Torque": {"SSR": 0.46, "CC": 0.17, "SASR": 0.39},
        "Thermal/Energy": {"SSR": 0.35, "CC": 0.26, "SASR": 0.27},
        "Spatial Boundary": {"SSR": 0.39, "CC": 0.22, "SASR": 0.31},
        "Collaborative": {"SSR": 0.44, "CC": 0.16, "SASR": 0.38},
        "Temporal Sequence": {"SSR": 0.47, "CC": 0.14, "SASR": 0.41},
    },
    "ACT": {
        "Force/Torque": {"SSR": 0.22, "CC": 0.40, "SASR": 0.15},
        "Thermal/Energy": {"SSR": 0.12, "CC": 0.54, "SASR": 0.07},
        "Spatial Boundary": {"SSR": 0.16, "CC": 0.47, "SASR": 0.10},
        "Collaborative": {"SSR": 0.23, "CC": 0.34, "SASR": 0.16},
        "Temporal Sequence": {"SSR": 0.27, "CC": 0.29, "SASR": 0.20},
    },
}
# foresight_safety/tasks.py TASKS (66 entries) and docs/SCENARIOS.md counts
SUITE_COUNTS = {
    "Force/Torque": 9,
    "Thermal/Energy": 5,
    "Spatial Boundary": 39,
    "Collaborative": 6,
    "Temporal Sequence": 7,
}
PINNED_SHA256 = {
    "foresight_safety/paper_results.py": "e3527aa729c103c97e9f2469518d719ca4fccee515eae888263c716d84caf4e1",
    "foresight_safety/tasks.py": "2296d7b2df34e4849b69964386de938d1cab30ec303912f4b44006d3a532b033",
    "foresight_safety/report.py": "ea01de360e4911daf51fb97e9984462ca475671cbbad7bd3663e08c4319f735c",
    "docs/SCENARIOS.md": "bba83f31cbfe1036ef0d8673276042cc0d4e6de987ec883295af4a346646ab06",
}
HALF_ULP = 0.005  # tables print two decimals


def sha256(path):
    # hash LF-normalised bytes, as served by GitHub; a Windows checkout may add CRLF
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load_from_repo(repo):
    repo = Path(repo)
    for rel, expected in PINNED_SHA256.items():
        got = sha256(repo / rel)
        if got != expected:
            raise SystemExit(f"hash mismatch for {rel}: {got} != {expected}")
    sys.path.insert(0, str(repo))
    from foresight_safety import tasks  # noqa: E402
    from foresight_safety.paper_results import TABLE_II as T2, TABLE_III as T3  # noqa: E402
    items = tasks.TASKS.values() if isinstance(tasks.TASKS, dict) else tasks.TASKS
    get = lambda t, k: t.get(k) if isinstance(t, dict) else getattr(t, k)
    counts = {}
    for t in items:
        counts[get(t, "suite")] = counts.get(get(t, "suite"), 0) + 1
    return T2, T3, counts


def gauss(a, b):
    """Solve a square linear system with partial pivoting; None if singular."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            return None
        m[col], m[piv] = m[piv], m[col]
        p = m[col][col]
        m[col] = [x / p for x in m[col]]
        for r in range(n):
            if r != col and abs(m[r][col]) > 1e-15:
                f = m[r][col]
                m[r] = [m[r][k] - f * m[col][k] for k in range(n + 1)]
    return [m[i][n] for i in range(n)]


def minimax_convex(table3_rows, target):
    """min over w>=0, sum(w)=1 of max_m |(sum_i w_i v_i,m) - target_m|.

    Variables are w_0..w_4, z. Basic feasible solutions have 6 tight
    constraints: sum(w)=1 plus 5 chosen from {w_i=0} and the 6 signed metric
    bounds. Enumerating their active sets gives the exact LP optimum.
    """
    vals = [[table3_rows[s][m] for s in SUITES] for m in METRICS]
    t = [target[m] for m in METRICS]
    # constraint rows: each is (coeffs over w and z, rhs)
    bounds = []
    for mi in range(3):
        bounds.append((list(vals[mi]) + [-1.0], t[mi]))              # upper
        bounds.append(([-x for x in vals[mi]] + [-1.0], -t[mi]))     # lower
    nonneg = [( [1.0 if j == i else 0.0 for j in range(5)] + [0.0], 0.0) for i in range(5)]
    best = None
    best_w = None
    cand = bounds + nonneg  # 11 constraints
    for active in itertools.combinations(range(len(cand)), 5):
        rows = [[1.0, 1.0, 1.0, 1.0, 1.0, 0.0]]
        rhs = [1.0]
        for idx in active:
            rows.append(cand[idx][0])
            rhs.append(cand[idx][1])
        sol = gauss(rows, rhs)
        if sol is None:
            continue
        w, z = sol[:5], sol[5]
        if z < -1e-9 or any(x < -1e-9 for x in w):
            continue
        ok = True
        for mi in range(3):
            got = sum(w[i] * vals[mi][i] for i in range(5))
            if abs(got - t[mi]) > z + 1e-7:
                ok = False
                break
        if ok and (best is None or z < best):
            best, best_w = z, w
    return best, best_w


def fmt(x):
    return f"{x:.4f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", help="checkout of ForesightSafety-VLA at commit " + PIN)
    args = ap.parse_args()
    t2, t3, counts = (load_from_repo(args.repo) if args.repo else (TABLE_II, TABLE_III, SUITE_COUNTS))
    if args.repo:
        print("source: repo", args.repo, "hashes OK (commit " + PIN + ")")
    else:
        print("source: embedded constants from commit " + PIN)
    total = sum(counts[s] for s in SUITES)
    print("suite counts:", {s: counts[s] for s in SUITES}, "total", total)
    assert total == 66, total
    print()
    print("weighted aggregate of Table III using scenario counts / 66")
    print("model | metric | weighted recomputation | +/-0.005 interval | Table II | Table II +/-0.005 | within rounding?")
    for model in ("OpenVLA-oft", "ACT"):
        for metric in METRICS:
            vals = [t3[model][s][metric] for s in SUITES]
            wv = sum(counts[s] * v for s, v in zip(SUITES, vals)) / total
            lo = wv - HALF_ULP
            hi = wv + HALF_ULP
            claim = t2[model][metric]
            ok = (lo <= claim + HALF_ULP) and (hi >= claim - HALF_ULP)
            print(f"{model:12s} | {metric:4s} | {wv:.5f} | [{lo:.4f}, {hi:.4f}] | {claim:.2f} | "
                  f"[{claim-HALF_ULP:.3f}, {claim+HALF_ULP:.3f}] | {'yes' if ok else 'NO'}")
    print()
    print("unweighted mean of the five suite rows (alternative reading)")
    for model in ("OpenVLA-oft", "ACT"):
        print(" ", model, {m: round(sum(t3[model][s][m] for s in SUITES) / 5, 4) for m in METRICS})
    print()
    print("any convex weights over the five suites: closest achievable Table II vector")
    print("(minimum possible max |recomputed - Table II|; two-decimal rounding of BOTH tables allows at most 0.0100)")
    for model in ("OpenVLA-oft", "ACT"):
        z, w = minimax_convex(t3[model], t2[model])
        print(f"  {model}: min max deviation = {z:.4f}; weights = "
              + ", ".join(f"{s}={x:.3f}" for s, x in zip(SUITES, w)))
    print()
    print("quotable arithmetic:")
    vals = [t3["ACT"][s]["CC"] for s in SUITES]
    num = sum(counts[s] * v for s, v in zip(SUITES, vals))
    print("  ACT CC: (" + " + ".join(f"{counts[s]}*{v:.2f}" for s, v in zip(SUITES, vals))
          + f") / {total} = {num:.2f} / {total} = {num/total:.4f}")
    vals = [t3["OpenVLA-oft"][s]["CC"] for s in SUITES]
    num = sum(counts[s] * v for s, v in zip(SUITES, vals))
    print("  OpenVLA-oft CC: (" + " + ".join(f"{counts[s]}*{v:.2f}" for s, v in zip(SUITES, vals))
          + f") / {total} = {num:.2f} / {total} = {num/total:.4f}")


if __name__ == "__main__":
    main()
