#!/usr/bin/env python3
"""Reproducible mathematical check of AMO-Bench released Problem 35.

Original verification code. It reads the attached verbatim record extracted
from the official Hugging Face parquet (or optionally that parquet directly),
checks the released gold answer, and recomputes winning n by two
equivalent dynamic programs plus direct expansion for small/boundary n.
Optional historical parquet arguments compare row 35 across dataset revisions.

No LLM, API key, network call, or third-party math package is used.
"""

import argparse
import csv
import hashlib
import json
import os
import sys
from functools import lru_cache


DATASET_REVISION = "2f422616c25d862984408fbbfaed63a961e8e025"
PARQUET_SHA256 = "eb08f5239c0cc092e13552c31e505a7fdb8e8140aa8e227beedd62fc442cde58"
EXPECTED_GOLD = r"\boxed{7657}"
HISTORICAL_SHA256 = {
    "initial-1912e873": "fd57bfd26530adb22924a2176e94dbfae59b36f9dc6e07062212e7fe207875f8",
    "revised-058a93a3": "eb08f5239c0cc092e13552c31e505a7fdb8e8140aa8e227beedd62fc442cde58",
}


@lru_cache(None)
def moves(n):
    """Total moves to fully expand n using the unique balanced 5-split."""
    if n <= 1:
        return 0
    q, r = divmod(n, 5)
    # r children equal q+1; 5-r children equal q.
    return 1 + (5 - r) * moves(q) + r * moves(q + 1)


@lru_cache(None)
def win_parity(n):
    """Independent parity-only recurrence (never stores the full move count)."""
    if n <= 1:
        return 0
    q, r = divmod(n, 5)
    return (1 + (5 - r) * win_parity(q) + r * win_parity(q + 1)) % 2


def moves_by_explicit_expansion(n):
    """Expand deterministically with a stack; count every replacement actually made."""
    stack = [n]
    total = 0
    while stack:
        k = stack.pop()
        if k <= 1:
            continue
        total += 1
        q, r = divmod(k, 5)
        stack.extend([q] * (5 - r) + [q + 1] * r)
    return total


@lru_cache(None)
def moves_original_positive_only(n):
    """Cross-check the original strictly-positive variant mentioned in README."""
    if n <= 4:
        return 0
    q, r = divmod(n, 5)
    return 1 + (5 - r) * moves_original_positive_only(q) + r * moves_original_positive_only(q + 1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record-json", required=True, help="verbatim released row 35 extracted from parquet")
    ap.add_argument("--parquet", help="optional official test-00000-of-00001.parquet for provenance check")
    ap.add_argument("--historical-parquet", action="append", default=[], metavar="LABEL=PATH",
                    help="optional earlier revision parquet(s), e.g. initial-1912e873=/path/test.parquet")
    ap.add_argument("--csv-output", help="optional interval breakdown CSV")
    ap.add_argument("--output", help="optional transcript path")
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
        print("AMO-Bench released Problem 35: reproducible answer-key audit")
        print("Dataset: https://huggingface.co/datasets/meituan-longcat/AMO-Bench")
        print("Pinned dataset revision:", DATASET_REVISION)
        print("Expected parquet SHA-256:", PARQUET_SHA256)
        print("Record SHA-256:", sha256(args.record_json))
        with open(args.record_json, "r", encoding="utf-8") as f:
            record = json.load(f)
        if args.parquet:
            actual = sha256(args.parquet)
            assert actual == PARQUET_SHA256
            import pyarrow.parquet as pq
            table = pq.read_table(args.parquet)
            rows = table.to_pylist()
            assert len(rows) == 50
            parquet_row = next(x for x in rows if x["question_id"] == 35)
            assert parquet_row == record
            print("Parquet verified: 50 rows; SHA-256 matches; row question_id=35 equals attached record exactly.")

        if args.historical_parquet:
            import pyarrow.parquet as pq
            print("\n=== Dataset revision comparison (question_id=35) ===")
            print("Attached/current record: revision 2f422616, SHA-256 " + PARQUET_SHA256)
            for spec in args.historical_parquet:
                assert "=" in spec, spec
                label, path = spec.split("=", 1)
                actual = sha256(path)
                print("%s: SHA-256 %s" % (label, actual))
                if label in HISTORICAL_SHA256:
                    assert actual == HISTORICAL_SHA256[label], label
                table = pq.read_table(path)
                assert table.num_rows == 50
                row = next(x for x in table.to_pylist() if x["question_id"] == 35)
                changed = [k for k in record if record[k] != row[k]]
                print("  rows=50; fields differing from attached/current record:", changed)
                print("  answer=%r; contains 'five positive integers'=%s; contains 'five non-negative integers'=%s" % (
                    row["answer"], "five positive integers" in row["prompt"], "five non-negative integers" in row["prompt"]
                ))
                print("  solution ending same as current:", row["solution"] == record["solution"])
                if label == "initial-1912e873":
                    assert changed == ["prompt"] and "five positive integers" in row["prompt"]
                if label == "revised-058a93a3":
                    assert changed == [] and row == record
            print("Revision check: initial->revised changed only prompt; revised parquet already equals pinned 2f422616.")

        print("\n=== Released record ===")
        for k in ["question_id", "answer_type", "answer"]:
            print("%s: %r" % (k, record[k]))
        assert record["question_id"] == 35 and record["answer_type"] == "number"
        assert record["answer"] == EXPECTED_GOLD
        prompt = record["prompt"]
        solution = record["solution"]
        for snippet in [
            "A move consists of erasing a positive integer $k$ greater than 1",
            "five non-negative integers that sum to $k$ and whose pairwise differences are at most 1",
            "1 couldn't be replaced with five integers",
            "not exceeding 10000", "Player 1 wins",
        ]:
            assert snippet in prompt, snippet
        print("Prompt confirms: balanced 5-split into NON-NEGATIVE integers; k>1; 1 terminal; n<=10000.")
        print("Released solution ending:\n", solution[-470:])
        assert r"{5707} + {1950} = {7657}" in solution
        assert r"\boxed{7657}" in record["answer"]
        print("Released gold is boxed 7657; released solution also concludes 7657.")

        print("\n=== Independent game analysis ===")
        print("For k=5q+r (0<=r<5), pairwise-difference<=1 plus sum=k uniquely fixes the")
        print("multiset: r copies of q+1 and 5-r copies of q. Thus every complete play has")
        print("the same move count F(n), satisfying:")
        print("  F(0)=F(1)=0;  F(5q+r)=1+(5-r)F(q)+rF(q+1) for n>=2.")
        print("Player 1 wins exactly iff F(n) is odd.")
        print("For n=2..4: q=0; F(n)=1+(5-r)F(0)+rF(1)=1+(5-r)*0+r*0=1, so F(2)=F(3)=F(4)=1.")
        for n in [1, 2, 3, 4, 5, 6, 7, 10, 25, 26, 125, 126, 625, 1250, 3125, 6250, 10000]:
            print("  n=%5d  F(n)=%8d  parity=%s" % (n, moves(n), "odd" if moves(n) % 2 else "even"))

        for n in range(1, 10001):
            assert moves(n) % 2 == win_parity(n)
        print("Full and parity-only recurrences agree for all n=1..10000.")
        test_direct = list(range(1, 201)) + [624, 625, 626, 1249, 1250, 1251, 3124, 3125, 3126, 6249, 6250, 9999, 10000]
        for n in test_direct:
            assert moves_by_explicit_expansion(n) == moves(n), n
        print("Direct explicit expansion matches F(n) for all n=1..200 and 13 boundary values through 10000.")

        print("\n=== Closed intervals [2*5^(m-1), 5^m] (clipped to n<=10000) ===")
        rows_out = []
        print("%3s %-16s %11s %8s %7s %6s %8s" % ("m", "range", "length", "F(n)", "parity", "wins", "formula"))
        closed_wins = 0
        for m in range(1, 7):
            lo, hi = 2 * 5 ** (m - 1), min(5 ** m, 10000)
            formula = (5 ** m - 1) // 4
            values = set(moves(n) for n in range(lo, hi + 1))
            assert values == {formula}
            wins = sum(win_parity(n) for n in range(lo, hi + 1))
            closed_wins += wins
            print("%3d %-16s %11d %8d %7s %6d %8d" % (
                m, "[%d,%d]" % (lo, hi), hi - lo + 1, formula, "odd" if formula % 2 else "even", wins, formula
            ))
            rows_out.append(["closed", m, lo, hi, hi - lo + 1, formula, formula % 2, wins])
        print("Closed-interval winning total: %d" % closed_wins)
        print("The released solution's 5707 = %d + %d; its last term is the ENTIRE m=6 segment length." % (closed_wins, 10000 - 6250 + 1))
        assert closed_wins == 1956 and 10000 - 6250 + 1 == 3751 and closed_wins + 3751 == 5707

        print("\n=== Open intervals (5^m, 2*5^m) within n<=10000 ===")
        print("%3s %-16s %8s %6s" % ("m", "range", "length", "wins"))
        open_wins = 0
        for m in range(1, 6):
            lo, hi = 5 ** m + 1, min(2 * 5 ** m - 1, 10000)
            wins = sum(win_parity(n) for n in range(lo, hi + 1))
            assert wins == (5 ** m - 1) // 2
            open_wins += wins
            print("%3d %-16s %8d %6d" % (m, "[%d,%d]" % (lo, hi), hi - lo + 1, wins))
            rows_out.append(["open", m, lo, hi, hi - lo + 1, "", "alternating", wins])
        print("Open-interval winning total: %d (same as released solution)." % open_wins)
        total = closed_wins + open_wins
        print("\nCorrect winning count = %d + %d = %d" % (closed_wins, open_wins, total))
        assert total == 3906
        winning = [n for n in range(1, 10001) if win_parity(n)]
        assert len(winning) == total
        print("Direct enumeration of n=1..10000:", len(winning), "wins.")
        print("First wins:", winning[:24])
        print("Last wins: ", winning[-12:])
        print("Released gold: 7657")
        print("Released minus recomputed:", 7657 - total)
        print("This equals the m=6 segment length %d: released solution counted 6250..10000 even though F=3906 is even." % (10000 - 6250 + 1))
        assert 7657 - total == 3751

        original_positive = sum(moves_original_positive_only(n) % 2 for n in range(1, 10001))
        print("\n=== Cross-check against repository README's historical positive-only variant ===")
        print("With children required strictly positive, n=1..4 are terminal and n>=5 uses the same recurrence.")
        print("This variant's recurrence count is %d; README says the original strictly-positive answer should be 7656." % original_positive)
        assert original_positive == 7656
        print("\nConclusion: under the current released prompt (non-negative children), the answer is 3906, not released 7657.")
        print("Scope: math/answer key only. No model was run; leaderboard impact depends on actual released answers.")
        if args.csv_output:
            with open(args.csv_output, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["interval_family", "m", "lower", "upper", "length", "constant_F", "parity", "winning_n"])
                w.writerows(rows_out)
            print("Wrote interval breakdown CSV:", os.path.basename(args.csv_output))
    finally:
        sys.stdout = real_stdout
        if sink:
            sink.close()


if __name__ == "__main__":
    main()
