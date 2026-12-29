"""Check LogiQA test option prefixes and six formalized examples.

Usage: python3 evidence/reproduce.py /path/to/LogiQA-dataset
"""
import hashlib
import re
import sys
from collections import Counter
from itertools import combinations, permutations, product
from pathlib import Path

CHECKSUMS = {
    "Test.txt": "359acb78c37802208f7fde9e2f6574b8526527c63d6a336f90a53f1932cb4701",
    "zh_test.txt": "74883e3f634cc5d5fd24a7218e6094e80d376f296419ba8be7287a1142311d9d",
}


def inspect(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != CHECKSUMS[path.name]:
        raise SystemExit(f"Unexpected SHA-256 for {path.name}")
    lines = data.decode("utf-8").splitlines()
    if len(lines) != 651 * 8:
        raise ValueError("Expected 651 eight-line records")
    orders = Counter()
    swapped = {}
    for n in range(651):
        first, key, _, _, *options = lines[n * 8 : n * 8 + 8]
        if first or key not in ("a", "b", "c", "d"):
            raise ValueError(n + 1)
        if not all(re.match(r"^[A-D][.．]", x) for x in options):
            orders["other"] += 1
            continue
        order = "".join(x[0] for x in options)
        orders[order] += 1
        if order != "ACBD":
            continue
        by_letter = order.index(key.upper())
        by_position = "abcd".index(key)
        if by_letter != by_position and options[by_letter][2:] == options[by_position][2:]:
            raise ValueError("Same text at both positions")
        swapped[n + 1] = by_letter, by_position
    print(path.name, dict(orders))
    print("ACBD by key:", dict(Counter("abcd"[pos] for _, pos in swapped.values())))
    print("Different:", [i for i, (a, b) in swapped.items() if a != b])
    print("Unchanged:", [i for i, (a, b) in swapped.items() if a == b])
    return swapped


def logic_checks():
    # Each row of booleans is one admissible world. The columns follow the
    # four *file positions*, never the answer key. These six translations
    # were encoded individually by Codex. No natural-language parsing is attempted.
    valves = []
    for a, b, c, d, e in product((False, True), repeat=5):
        first = not a or (b and not e)
        second = not (b or e) or not d
        third = c or d
        if a and first and second and third:
            valves.append((b and d, c and e, b and c, d and e))
    yield 109, valves, all

    # A world lists the realized types (Harbin resident, northerner, worker).
    # Only membership and existence matter, so one representative per type suffices.
    types = list(product((False, True), repeat=3))
    worlds = []
    for mask in range(1 << len(types)):
        people = [t for i, t in enumerate(types) if mask & (1 << i)]
        if not all(not h or n for h, n, w in people):
            continue
        if not any(h and not w for h, n, w in people):
            continue
        worlds.append((any(n and w for h, n, w in people),
                       any(w and n for h, n, w in people),
                       any(n and not w for h, n, w in people),
                       any(w and not n for h, n, w in people)))
    yield 115, worlds, all

    schedules = [p for p in permutations("FGJLMN") if p.index("G") < 3
                 and abs(p.index("M") - p.index("N")) == 2 and p.index("F") in (0, 2)]
    yield 193, [tuple(p[1] == x for x in "FLGM") for p in schedules if p[0] == "J"], all
    yield 195, [tuple(p[p.index("M") + 1] == x for x in "FJGN")
                for p in schedules if p.index("L") < 3 and p[-1] != "M"], all

    teams = [set(t) for t in combinations("EFGHJKM", 4)
             if ("E" in t) != ("F" in t) and ("J" in t) != ("K" in t)
             and ("J" not in t or "G" in t) and ("M" not in t or "F" in t)]
    yield 199, [tuple(bool(set(pair) & t) for pair in ("FM", "HJ", "GH", "JM"))
                for t in teams], all
    yield 200, [tuple(set(pair) <= t for pair in ("EJ", "EM", "FG", "FJ"))
                for t in teams], lambda values: not any(values)


def main(folder):
    english, chinese = [inspect(folder / name) for name in CHECKSUMS]
    if english != chinese:
        raise ValueError("The two languages disagree on ACBD rows or keys")
    for i, worlds, criterion in logic_checks():
        solutions = [j for j, column in enumerate(zip(*worlds)) if criterion(column)]
        letter, position = english[i]
        if not worlds or solutions != [letter] or position == letter:
            raise ValueError((i, len(worlds), solutions, letter, position))
        print(f"{i}: {len(worlds)} worlds, solution row {solutions[0] + 1}, "
              f"letter row {letter + 1}, position row {position + 1}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 evidence/reproduce.py /path/to/LogiQA-dataset")
    main(Path(sys.argv[1]))
