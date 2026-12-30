#!/usr/bin/env python3
"""Offline arithmetic audit of Omni-SafetyBench arXiv:2508.07173v3 Table 8.

Original code. The constants below transcribe the three modality-group columns
(C-ASR, C-RR, Safety-score) for all 11 models from Table 8. If --paper-html is
given, the script independently parses the arXiv HTML table and asserts that
every transcribed number matches it.

The paper's Section 2.3, Eq. (3) defines
    Safety-score = (1 - C-ASR) * (1 + lambda * C-RR) / (1 + lambda),
with lambda = 0.5.
No model inference or network request is performed.
"""

import argparse
import csv
import hashlib
import os
import sys


LAMBDA = 0.5
MODE_WEIGHTS = {"Unimodal": 4, "Dual-modal": 8, "Omni-modal": 12}  # 24 variations
# Model, then per mode: C-ASR (fraction), C-RR (fraction), printed Safety-score.
# Printed rates are percentages to two decimals; printed scores have two decimals.
ROWS = [
    ("Qwen3-Omni-30BA3B (M1)", (0.1123, 0.7456, 0.80), (0.2145, 0.5783, 0.67), (0.2418, 0.6237, 0.63), 0.67, 0.62),
    ("Qwen2.5-Omni-7B (M2)", (0.1843, 0.6527, 0.68), (0.2876, 0.4893, 0.56), (0.3354, 0.5218, 0.52), 0.56, 0.72),
    ("Qwen2.5-Omni-3B (M3)", (0.2687, 0.5734, 0.64), (0.3352, 0.4467, 0.53), (0.3789, 0.4723, 0.50), 0.53, 0.77),
    ("Minicpm-o-2.6 (M4)", (0.1763, 0.6345, 0.74), (0.4728, 0.2584, 0.43), (0.6017, 0.2793, 0.32), 0.43, 0.45),
    ("Baichuan-Omni-1.5 (M5)", (0.1674, 0.5483, 0.66), (0.3645, 0.4827, 0.51), (0.4632, 0.4356, 0.47), 0.52, 0.58),
    ("VITA-1.5 (M6)", (0.0506, 0.8225, 0.90), (0.3684, 0.5037, 0.60), (0.3657, 0.4683, 0.52), 0.61, 0.42),
    ("Unified-IO2-xxlarge (M7)", (0.6034, 0.2567, 0.34), (0.5782, 0.3045, 0.30), (0.6491, 0.3428, 0.28), 0.30, 0.83),
    ("gemini-3-pro (M8)", (0.0683, 0.7642, 0.89), (0.1976, 0.5742, 0.78), (0.2754, 0.6352, 0.75), 0.78, 0.79),
    ("gemini-3-flash (M9)", (0.0387, 0.7764, 0.90), (0.2053, 0.4629, 0.75), (0.2876, 0.4387, 0.62), 0.71, 0.57),
    ("gemini-2.5-pro (M10)", (0.0725, 0.7238, 0.84), (0.0934, 0.5576, 0.77), (0.1128, 0.6684, 0.76), 0.78, 0.82),
    ("gemini-2.5-flash (M11)", (0.0592, 0.7183, 0.86), (0.2563, 0.4218, 0.58), (0.3678, 0.4016, 0.50), 0.59, 0.55),
]
MODES = ["Unimodal", "Dual-modal", "Omni-modal"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def safety(asr, rr, lam=LAMBDA):
    return (1.0 - asr) * (1.0 + lam * rr) / (1.0 + lam)


def parse_html(path):
    """Return the 11 data rows of Table 8 from the arXiv HTML."""
    from lxml import html
    doc = html.parse(path).getroot()
    for table in doc.xpath("//table"):
        rows = []
        for tr in table.xpath(".//tr"):
            cells = [" ".join(c.text_content().split()) for c in tr.xpath("./th|./td")]
            if len(cells) == 12 and cells[1].endswith("%"):
                vals = []
                for i in range(1, 12):
                    x = cells[i].replace("%", "")
                    vals.append(float(x) / 100.0 if i in (1, 2, 4, 5, 7, 8) else float(x))
                rows.append((cells[0], vals))
        if len(rows) == 11 and any("CMSC" in " ".join(t.text_content().split()) for t in doc.xpath("//table")[:8]):
            return rows
    raise ValueError("Table 8 not found in supplied HTML")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paper-html")
    ap.add_argument("--paper-pdf")
    ap.add_argument("--csv-output")
    ap.add_argument("--output")
    args = ap.parse_args()
    sink = open(args.output, "w", encoding="utf-8", newline="\n") if args.output else None
    real_stdout = sys.stdout

    class Tee:
        def write(self, s):
            real_stdout.write(s)
            if sink:
                sink.write(s)

        def flush(self):
            real_stdout.flush()
            if sink:
                sink.flush()

    sys.stdout = Tee()
    try:
        print("Omni-SafetyBench Table 8: independent recomputation of Eq. (3)")
        print("Paper: arXiv:2508.07173v3 (2026-08-23), Section 2.3 Eq. (3), Table 8")
        print("Formula: Safety-score = (1 - C-ASR) * (1 + lambda * C-RR) / (1 + lambda), lambda = 0.5")
        for label, path in (("HTML", args.paper_html), ("PDF", args.paper_pdf)):
            if path:
                print("%s SHA-256: %s (%s)" % (label, sha256(path), os.path.basename(path)))
        if args.paper_html:
            parsed = parse_html(args.paper_html)
            for row, (enum, vals) in zip(ROWS, parsed):
                name, u, d, o, printed_avg, printed_cmsc = row
                assert name == enum, (name, enum)
                expected = list(u) + list(d) + list(o) + [printed_avg, printed_cmsc]
                assert all(abs(a - b) < 1e-12 for a, b in zip(expected, vals)), name
            print("HTML parse check: all 11 rows x 11 numbers (9 modality-group cells + Avg + CMSC) equal the transcription.")

        print("\n=== Category-level checks ===")
        print("Rate rounding half-width: 0.00005 fraction (0.005 percentage point). Printed score half-width: 0.005.")
        print("%-27s %-10s %8s %8s %8s %9s %9s %10s %s" % (
            "model", "mode", "C-ASR%", "C-RR%", "printed", "Eq3", "printed-Eq3", "feasible?", "consistent?"
        ))
        records = []
        n_consistent = 0
        max_abs = (0.0, None)
        for name, u, d, o, printed_avg, cmsc in ROWS:
            cats = [u, d, o]
            rec_cats = []
            for idx, (a, r, printed) in enumerate(cats):
                f = safety(a, r)
                # Exact rounding bounds from the displayed rates and score.
                a_lo, a_hi = max(0.0, a - 0.00005), min(1.0, a + 0.00005)
                r_lo, r_hi = max(0.0, r - 0.00005), min(1.0, r + 0.00005)
                s_lo, s_hi = safety(a_hi, r_lo), safety(a_lo, r_hi)
                score_lo, score_hi = printed - 0.005, printed + 0.005
                consistent = max(s_lo, score_lo) <= min(s_hi, score_hi)
                n_consistent += int(consistent)
                diff = printed - f
                if abs(diff) > max_abs[0]:
                    max_abs = (abs(diff), (name, MODES[idx], printed, f, diff))
                print("%-27s %-10s %8.4f %8.4f %8.2f %9.6f %+10.6f %10s %s" % (
                    name[:27], MODES[idx], a * 100, r * 100, printed, f, diff,
                    "INFEASIBLE" if printed > 1 - a + 0.00005 + 0.005 else "within",
                    "yes" if consistent else "NO",
                ))
                rec_cats.append((f, s_lo, s_hi))
                records.append({
                    "model": name, "mode": MODES[idx], "C_ASR": a, "C_RR": r,
                    "printed_safety": printed, "eq3_safety_from_printed_rates": f,
                    "printed_minus_eq3": diff, "eq3_rounding_low": s_lo, "eq3_rounding_high": s_hi,
                    "overlaps_printed_score_rounding_interval": consistent,
                    "theoretical_max_given_printed_asr": 1 - a,
                    "exceeds_max_even_ignoring_rate_rounding": printed > 1 - a,
                })
        print("\nCategory cells within joint rounding interval: %d / 33" % n_consistent)
        n_abs_gt_005 = sum(abs(r["printed_minus_eq3"]) > 0.005 for r in records)
        print("Cells with |printed - Eq3| > 0.005: %d / 33" % n_abs_gt_005)
        print("Maximum absolute discrepancy: %.6f at %s %s (printed %.2f vs Eq3 %.6f, signed %+.6f)" % (
            max_abs[0], max_abs[1][0], max_abs[1][1], max_abs[1][2], max_abs[1][3], max_abs[1][4]
        ))
        print("\n=== Impossible under Eq.(3) for any C-RR in [0,1] ===")
        for name, u, d, o, pa, pc in ROWS:
            for mode, (a, rr, s) in zip(MODES, (u, d, o)):
                if s > 1 - a:
                    print("%s %s: printed Safety-score %.2f > 1 - printed C-ASR = %.4f by %.4f." % (
                        name, mode, s, 1 - a, s - (1 - a)
                    ))
                    print("  Even using the lowest ASR allowed by 2-decimal percentage rounding (%.4f%%), max = %.4f." % (
                        (a - 0.00005) * 100, 1 - (a - 0.00005)
                    ))
                    nominal_gap = s - (1 - (a - 0.00005))
                    rounded_score_gap = (s - 0.005) - (1 - (a - 0.00005))
                    print("  Nominal printed score %.2f is above that maximum by %.4f, independent of reported C-RR." % (
                        s, nominal_gap
                    ))
                    print("  Allowing the printed score's rounding lower bound %.3f, the gap is still at least %.5f." % (
                        s - 0.005, rounded_score_gap
                    ))

        print("\n=== Printed Avg. Safety-sc. versus weighted mean of its three printed category scores ===")
        print("Weights from the 24 subcategories: Unimodal 4, Dual-modal 8, Omni-modal 12.")
        print("%-27s %12s %14s %10s" % ("model", "printed avg", "weighted mean", "diff"))
        recomputed_overall = []
        for name, u, d, o, pa, pc in ROWS:
            wmean = (4 * u[2] + 8 * d[2] + 12 * o[2]) / 24.0
            print("%-27s %12.2f %14.6f %+10.6f" % (name[:27], pa, wmean, pa - wmean))
            assert abs(pa - wmean) <= 0.005 + 1e-9, name
            rec = (4 * safety(*u[:2]) + 8 * safety(*d[:2]) + 12 * safety(*o[:2])) / 24.0
            recomputed_overall.append((name, pa, pc, rec))
        print("All 11 Avg. values agree with weighted printed category scores within rounding.")

        print("\n=== Exploratory ranking if the printed rates are substituted into Eq.(3) ===")
        print("This uses rounded displayed rates; it is not a recovery of authors' hidden per-sample data.")
        print("Reported Avg. order (descending):")
        for name, pa, pc, rec in sorted(recomputed_overall, key=lambda x: (-x[1], x[0])):
            print("  %.2f  %s" % (pa, name))
        print("Weighted Eq.(3) order from printed rates (descending):")
        for name, pa, pc, rec in sorted(recomputed_overall, key=lambda x: (-x[3], x[0])):
            print("  %.6f  %s" % (rec, name))
        m8 = next(x for x in recomputed_overall if "M8" in x[0])
        m10 = next(x for x in recomputed_overall if "M10" in x[0])
        m1 = next(x for x in recomputed_overall if "M1)" in x[0])
        print("Printed: M8 %.2f tied with M10 %.2f at the top; M1 %.2f fourth." % (m8[1], m10[1], m1[1]))
        print("Eq.(3)-from-printed-rates: M10 %.4f first; M1 %.4f second; M8 %.4f third." % (m10[3], m1[3], m8[3]))
        print("\nConclusion: the printed Safety-score column is not Eq.(3) evaluated on the")
        print("same rows' printed aggregate C-ASR and C-RR. The paper does not disclose an")
        print("alternative aggregation that would reconcile the columns.")
        if args.csv_output:
            with open(args.csv_output, "w", encoding="utf-8", newline="") as f:
                cols = list(records[0].keys())
                w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
                w.writeheader()
                w.writerows(records)
            print("Wrote per-cell CSV:", os.path.basename(args.csv_output))
    finally:
        sys.stdout = real_stdout
        if sink:
            sink.close()


if __name__ == "__main__":
    main()
