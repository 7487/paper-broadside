"""Recompute the published LVBench-Relabel counts and check Table 4 arithmetic.

Paper: "What Does Multiple Choice Actually Measure? Disentangling Video
Understanding from Option Exploitation", arXiv:2611.11062v1, Appendix C / Table 4.

Data (public, CC BY-NC-SA 4.0):
  https://github.com/OnDeckAI/LVBench-Relabel
    lvbench_relabelled.parquet          (1,530 rows, corrected keys)
    lvbench_relabelled_original.parquet  (1,530 rows, published keys, row-aligned)

Usage:
  python recompute_relabel.py PATH_TO_LVBench-Relabel

Part 1 recomputes the counts the paper and README state (313 / 137 / 356 / 466,
94 / 219, 19 excluded). Part 2 checks whether the two "published keys" columns of
Table 4 can both be right given their printed denominators. Part 3 splits the 313
repairs by whether the published option set still contains the new correct answer.
"""
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

OPT = re.compile(r"^\(([A-D])\)\s*(.*)$")


def split(question):
    lines = question.split("\n")
    stem = lines[0].strip()
    options = {m.group(1): m.group(2).strip()
               for ln in lines[1:] if (m := OPT.match(ln.strip()))}
    return stem, options


def norm(text):
    text = unicodedata.normalize("NFKC", text or "").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", text)).strip()


# Table 4, the two columns scored against the published keys.
# (row label, full set n=1,549, answerable only n=1,530)
TABLE4 = [
    ("Direct QA - no video", 40.61, 40.65),
    ("Gaia loop - no video", 38.35, 38.43),
    ("Direct QA - baseline", 84.12, 84.12),
    ("Gaia loop - baseline", 82.31, 82.22),
    ("Replay - halfway", 81.11, 81.31),
    ("Replay - last step", 79.17, 79.15),
    ("Direct QA - OE->match", 67.66, 67.73),
    ("Gaia loop - OE->match", 67.76, 66.87),
]
FULL_N, ANSWERABLE_N = 1549, 1530


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    new = pd.read_parquet(root / "lvbench_relabelled.parquet").set_index("uid").sort_index()
    old = pd.read_parquet(root / "lvbench_relabelled_original.parquet").set_index("uid").sort_index()
    assert (new.index == old.index).all(), "uid misalignment"

    rows = []
    for uid in new.index:
        new_stem, new_opts = split(new.loc[uid, "question"])
        old_stem, old_opts = split(old.loc[uid, "question"])
        new_letter, old_letter = new.loc[uid, "answer"], old.loc[uid, "answer"]
        new_key, old_key = norm(new_opts.get(new_letter)), norm(old_opts.get(old_letter))
        published_options = {norm(v) for v in old_opts.values()}
        rows.append(dict(
            uid=uid,
            key_changed=new_key != old_key,
            letter_changed=new_letter != old_letter,
            stem_changed=norm(new_stem) != norm(old_stem),
            distractors_changed=sorted(norm(v) for k, v in new_opts.items() if k != new_letter)
            != sorted(norm(v) for k, v in old_opts.items() if k != old_letter),
            promoted=new_key in published_options,
        ))
    flags = pd.DataFrame(rows).set_index("uid")
    n = len(flags)

    print("=" * 72)
    print("PART 1  published counts (paper Appendix C and repository README)")
    print("=" * 72)
    print(f"items in both parquets: {n}")
    for column in ("key_changed", "stem_changed", "distractors_changed"):
        k = int(flags[column].sum())
        print(f"  {column:22s} {k:5d}  ({100 * k / n:5.1f}%)")
    any_of = flags[["key_changed", "stem_changed", "distractors_changed"]].any(axis=1)
    print(f"  {'any of the three':22s} {int(any_of.sum()):5d}  ({100 * any_of.mean():5.1f}%)")
    print("  paper: 313 (20.5%) / 137 (9.0%) / 356 (23.3%) / 466 (30.5%)")
    print()
    repairs = flags[flags.key_changed]
    print(f"  of the {len(repairs)} repairs: {int(repairs.promoted.sum())} promoted an existing"
          f" option, {int((~repairs.promoted).sum())} use rewritten text")
    print("  paper: 94 promoted, 219 rewritten")
    print(f"  answer letter differs on {int(flags.letter_changed.sum())} rows"
          " (README: 232)")
    print(f"  repair_decision agrees with key_changed on every row: "
          f"{(new['repair_decision'] == flags.key_changed.map({True: 'repair', False: 'keep'})).all()}")

    print()
    print("=" * 72)
    print("PART 2  Table 4: can both published-key columns be right?")
    print("=" * 72)
    print(f"printed denominators: column 1 n={FULL_N}, column 2 n={ANSWERABLE_N}")
    print("column 2 differs from column 1 only by dropping the 19 unanswerable items,")
    print("so correct1 - correct2 must lie between 0 and 19.")
    print()
    print(f"{'row':24s} {'correct1':>9s} {'correct2':>9s} {'diff':>7s} {'on 19 items':>13s}  verdict")
    inconsistent = []
    for label, c1, c2 in TABLE4:
        k1, k2 = c1 / 100 * FULL_N, c2 / 100 * ANSWERABLE_N
        diff = k1 - k2
        feasible = -0.5 <= diff <= (FULL_N - ANSWERABLE_N) + 0.5
        if not feasible:
            inconsistent.append(label)
        print(f"{label:24s} {k1:9.2f} {k2:9.2f} {diff:7.2f} {100 * diff / 19:12.1f}%"
              f"  {'ok' if feasible else 'IMPOSSIBLE'}")
    print()
    print("inconsistent rows:", inconsistent or "none")
    print()
    print("robustness, smallest possible diff allowing +-0.005 rounding on both cells:")
    for label, c1, c2 in TABLE4:
        if label not in inconsistent:
            continue
        low = (c1 - 0.005) / 100 * FULL_N - (c2 + 0.005) / 100 * ANSWERABLE_N
        print(f"  {label}: {low:.2f} items (still must be <= 19)")
        print(f"  same row with the open-ended denominators 1,477 / 1,458"
              f" (Table 5 caption): {c1 / 100 * 1477 - c2 / 100 * 1458:.2f} items")
        for dropped in range(0, 80):
            if -0.5 <= c1 / 100 * FULL_N - c2 / 100 * (FULL_N - dropped) <= dropped + 0.5:
                print(f"  needs at least {dropped} items absent from column 2"
                      f" (paper states 19)")
                break

    print()
    print("=" * 72)
    print("PART 3  what the 313 repairs consist of")
    print("=" * 72)
    promoted = int(repairs.promoted.sum())
    rewritten = len(repairs) - promoted
    print(f"  promoted to a different published option : {promoted:4d}"
          f"  ({100 * promoted / n:4.1f}% of {n})")
    print(f"  correct option text rewritten by vendor  : {rewritten:4d}"
          f"  ({100 * rewritten / n:4.1f}% of {n})")
    print()
    print("  Only the first group is a key correction that can be checked against the")
    print("  published option set. In the second group the published correct-answer text")
    print("  no longer exists in the released data, so the original key cannot be")
    print("  compared with the new one from these files alone.")


if __name__ == "__main__":
    main()