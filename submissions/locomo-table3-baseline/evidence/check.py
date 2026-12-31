"""Recompute printed LoCoMo F1 comparisons. No network, model calls or file writes.

Without arguments, uses the few published numbers below. Optionally pass the
three pdftotext -layout files (ACL, project, arXiv v1) and locomo10.json.
See the accompanying README for versions, page numbers and assumptions.
"""
import json
import re
import sys
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

# Single, multi, temporal, open domain, adversarial, Overall. Units: F1 points.
COUNTS = (841, 282, 321, 96, 446)
OLD = (2705, 1104, 1547, 285, 1871)
TOL = D("0.10")  # up to 0.05 for weighted inputs and 0.05 for Overall
# Zero-based row positions across Tables 2 and 3 of the ACL paper, human first.
ROWS = {
    4: "23.8 18.0 15.6 20.4 34.8 23.9",  # Table 2, GPT-3.5 Turbo 4K
    7: "52.6 36.7 24.3 24.0 14.8 35.9",  # Table 2, 16K = project None
    11: "29.9 23.3 17.5 29.5 12.8 22.4",  # ACL None
    12: "53.3 31.2 35.4 25.0 21.5 38.8",  # Dialog 5
    14: "59.9 38.7 37.2 25.0 12.8 41.0",  # Dialog 25
    16: "54.3 36.3 40.7 26.5 32.5 43.3",  # Observation, first 5
    17: "54.6 39.2 40.5 24.4 28.5 42.8",  # Observation 10
    22: "36.0 29.9 37.5 22.2 24.0 32.0",  # Summary 10
}
R = {i: tuple(map(D, text.split())) for i, text in ROWS.items()}
SUMMARY = tuple(map(D, ("29.0", "30.9", "32.0")))  # top-k 2, 5, 10


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def weighted(row, counts=COUNTS):
    return sum(x * n for x, n in zip(row[:5], counts)) / sum(counts)


def page_rows(filename, size, table5_page, counts):
    pages = Path(filename).read_text(encoding="utf-8").split("\f")
    require(len(pages) >= table5_page, f"{filename}: supply the full PDF text")
    table = pages[table5_page - 1].partition("QA Benchmark Statistics")[2]
    qa, _, rest = table.partition("Total. # questions.")
    numbers = re.findall(r"\b([\d,]+)\s*\([\d.]+%\)", qa)
    parsed = tuple(int(n.replace(",", "")) for n in numbers)
    require(parsed == counts and rest.lstrip().startswith(f"{sum(counts):,}"),
            f"{filename}: check Table 5 and text extraction")
    page = pages[6]
    block, marker, _ = page.partition("Table 3:")
    rows, labels = [], []
    for line in block.splitlines():
        cells = re.findall(r"(?<!\S)\d{1,3}\.\d(?!\S)", line)
        if len(cells) >= 6:
            rows.append(tuple(map(D, cells[:6])))  # skip the recall columns
            labels.append(line.split())
    require(marker and len(rows) == size and "None" in labels[-12],
            f"{filename}: check the page 7 layout and Table 3 caption")
    return rows


def verify_sources(acl, project, initial, questions):
    a = page_rows(acl, 23, 15, COUNTS)
    b = page_rows(project, 23, 15, COUNTS)
    c = page_rows(initial, 21, 16, OLD)
    require(c[5][-1] == D("24.1"), "check the v1 long-context 4K row")
    changed = [(i, j) for i in range(23) for j in range(6) if a[i][j] != b[i][j]]
    require(changed == [(11, j) for j in range(6)], "unexpected F1 differences")
    require(all(a[i] == row for i, row in R.items()), "check transcribed inputs")
    require(a[11] == c[3] == c[-12] and b[11] == a[7] == b[7], "row match failed")
    data = json.loads(Path(questions).read_text(encoding="utf-8"))
    n = Counter(q["category"] for sample in data for q in sample["qa"])
    require(len(data) == 10 and n == Counter(dict(zip((4, 1, 2, 3, 5), COUNTS))),
            "unexpected question counts")
    controls = [r for i, r in enumerate(a) if i not in (0, 11)]
    require(all(abs(weighted(r) - r[-1]) <= TOL for r in controls), "check controls")
    totals = [r[-1] for r in a[12:]]
    require(tuple(totals[-3:]) == SUMMARY and max(totals) == R[16][-1], "F1 totals")
    wins = [sum(x > t for x in totals) for t in (a[11][-1], b[11][-1])]
    require(wins == [11, 8], "baseline comparison")
    print("PDFs: 132/138 equal, 6 differences in None. Both row matches confirmed.")
    print("Table 5 counts verified in all PDFs. JSON: 1,986 QA. Controls: 21/21 compatible. Above None: 11/11 vs 8/11.")


def check():
    for tag, i, n in (("ACL None", 11, COUNTS), ("None, old counts", 11, OLD),
                      ("4K", 4, COUNTS), ("16K / project None", 7, COUNTS)):
        score = weighted(R[i], n)
        ok = abs(score - R[i][-1]) <= TOL
        print(f"{tag}: {score:.5f} vs {R[i][-1]}, compatible={ok}")
        require(ok == (i != 11), tag)

    # A linear combination of four centered rows bounds *any* common weights.
    # These coefficients are for the inequality, not estimates of the weights.
    coeff = {12: D("-0.4"), 14: D("-0.8"), 17: D(1), 22: D("0.6")}
    v = [R[11][j] + sum(k * (R[i][j] - R[i][-1]) for i, k in coeff.items())
         for j in range(5)]
    lower = min(v) - TOL * sum(map(abs, coeff.values()))
    upper = R[11][-1] + TOL
    print("Certificate:", *(f"{x:.2f}" for x in v))
    print(f"Common weights require at least {lower:.2f}, but at most {upper:.2f}.")
    require(lower > upper, "no contradiction proved by these rows")

    for name, score in zip(("Summary 2", "Summary 5", "Summary 10", "Observation 5"),
                           (*SUMMARY, R[16][-1])):
        print(f"{name}: vs ACL {score - R[11][-1]:+.1f}, "
              f"vs project {score - R[7][-1]:+.1f}")
    print("Observation 5 minus Dialog 5:", R[16][-1] - R[12][-1])


if __name__ == "__main__":
    if len(sys.argv) == 5:
        verify_sources(*sys.argv[1:])
    elif len(sys.argv) != 1:
        raise SystemExit("Usage: check.py [acl.txt project.txt v1.txt locomo10.json]")
    check()
