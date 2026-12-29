"""Probe the public MATH equivalence function using a verified local source file.

Usage: python3 evidence/reproduce.py PATH_TO_math_equivalence.py
No network, model inference, or MATH dataset is needed.
"""
import argparse
import hashlib
from itertools import combinations
from pathlib import Path
import warnings

DIGEST = "c4101b1f51a2bb65665194aecd9f761d668c0c248a0350f196c2950e87488527"


def load_checked(source):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected file. Verify the pinned commit and LF line endings.")
    namespace = {"__name__": "math_equivalence"}
    # The original module uses a non-raw '\%' literal on line 104.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="invalid escape sequence", category=SyntaxWarning)
        code = compile(raw, str(source), "exec")
    exec(code, namespace)
    return namespace["is_equiv"], namespace["_strip_string"]


def main(source):
    equiv, strip = load_checked(source)
    first, second = "4(x+1)(x-1)", "4(x-1)(x+1)"
    print("Paper example after normalization:", strip(first), strip(second))
    print("Example, both directions:", equiv(first, second), equiv(second, first))
    # The factor swap preserves all coefficients, whereas replacing 4 by 5
    # changes the leading coefficient. Each unordered pair is used once.
    offsets = [k for k in range(-5, 6) if k]
    pairs = list(combinations(offsets, 2))
    formatting = swapped = different = 0
    for a, b in pairs:
        fa, fb = f"(x{a:+d})", f"(x{b:+d})"
        ref = "4" + fa + fb
        latex = rf"4 \left(x{a:+d}\right) \left(x{b:+d}\right)"
        formatting += equiv(latex, ref)
        swapped += equiv("4" + fb + fa, ref)
        different += equiv("5" + fa + fb, ref)
    print("Accepted / total")
    for label, n in [("format only", formatting), ("swap", swapped),
                     ("different leading coefficient", different)]:
        print(label, f"{n}/{len(pairs)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    main(parser.parse_args().source)
