# SPDX-License-Identifier: MIT
"""Rescore the released BBH Geometric Shapes outputs. No inference or file writes."""

import argparse
import hashlib
import io
import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path
from urllib.request import urlopen

BBH = "https://raw.githubusercontent.com/suzgunmirac/BIG-Bench-Hard/9ee07bd481feebf959a6b59d61ea57bdcf30964d"
BIG = "https://raw.githubusercontent.com/google/BIG-bench/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench"
LOGS = BBH + "/code-davinci-002-outputs/code-davinci-002-"
FILE = "/geometric_shapes_few_shot_template_0-255000.json"
SOURCES = {
    "bigbench.json": (BIG + "/benchmark_tasks/geometric_shapes/task.json",
                      "39d326b8b77194140b7dce26eda153e33724edec45bc01893046671d35aaf21e"),
    "bbh.json": (BBH + "/bbh/geometric_shapes.json",
                 "07be68a124420caa2ebc0b2c858ad79fc55c5c8806170e496e1e17ebfb11f31c"),
    "ao.json": (LOGS + "direct" + FILE,
                "83fc5530882053092b0972c69ff18880cca1cc35d12a4709a8f2cb6ecb8bc9e2"),
    "cot.json": (LOGS + "cot" + FILE,
                 "560c7b277586839563ef1e00a8d8dae835e0fda39eade75eb499317330808c5a"),
    "acl.pdf": ("https://aclanthology.org/2023.findings-acl.824.pdf",
                "eee9ac2910a34ea5cc81aa62728156993eabd7442341dae29ed2301dfe1316a3"),
}


def load(name, folder):
    url, digest = SOURCES[name]
    if folder is None:
        with urlopen(url, timeout=60) as response:
            data = response.read()
    else:
        data = (folder / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected SHA-256 for {name}")
    return json.loads(data) if name.endswith(".json") else data


def align(big, bbh):
    index = {}
    for i, row in enumerate(big, 1):
        key = row["input"].strip()
        labels = (row["target"], row["target_scores"])
        if key in index:
            if index[key][1] != labels:
                raise ValueError(f"Conflicting upstream labels at {i}")
            print("Identical upstream labels at", index[key][0], "and", i)
        else:
            index[key] = (i, labels)

    groups = Counter()
    seen = set()
    for i, row in enumerate(bbh, 1):
        stem, block = row["input"].split("\nOptions:\n")
        key = stem.strip()
        if key in seen:
            raise ValueError(f"Repeated BBH stem at {i}")
        seen.add(key)
        origin, (primary, scores) = index[key]
        lines = block.splitlines()
        choices = dict(line.split(" ", 1) for line in lines)
        if not (len(lines) == len(choices) == len(scores) and set(choices.values()) == set(scores)):
            raise ValueError(f"Option mismatch at {i}")
        allowed = {letter for letter, name in choices.items() if scores[name] == 1}
        gold = row["target"]
        if gold not in allowed:
            raise ValueError(f"BBH key has no upstream credit at {i}")
        groups[len(lines), "(K)" in choices, gold == "(K)", len(allowed)] += 1
        if len(allowed) > 1:
            print(f"BBH {i} -> BIG {origin}: {primary}, {gold} {choices[gold]}, {sorted(allowed)}")
        yield origin, choices, allowed
    print("Counts by (options, K present, K keyed, full-credit options)", dict(groups))


def rescore(bbh, aligned, logs, mode):
    if len(logs) != len(bbh):
        raise ValueError(f"Wrong {mode} output count")
    suffix = "\nA:" + (" Let's think step by step." if mode == "CoT" else "")
    pattern = r"^(\([A-K]\))$" if mode == "AO" else r"the answer is (\([A-K]\))\.?$"
    hits = extra = 0
    missing = []
    groups = Counter()
    for i, (q, meta, out) in enumerate(zip(bbh, aligned, logs), 1):
        origin, choices, allowed = meta
        if (out["input"].rsplit("\nQ: ", 1)[-1] != q["input"] + suffix
                or out["target"] != q["target"]):
            raise ValueError(f"{mode} input or key mismatch at {i}")
        match = re.search(pattern, out["prediction"].strip(), re.I)
        label = match[1].upper() if match else None
        if label is None:
            missing.append(i)
        exact = label == q["target"]
        hits += exact
        group = choices.get("(K)", "10 options")
        groups[group, "total"] += 1
        groups[group, "BBH"] += exact
        groups[group, "multi"] += label in allowed
        if not exact and label in allowed:
            extra += 1
            print(f"{mode} +1 at BBH {i} / BIG {origin}: {label} {choices[label]}")
    print(mode, "unparsed (retained as misses)", missing)
    print(mode, dict(sorted(groups.items())))
    return hits, hits + extra


def figure9(data, chance):
    """Read line vertices, not marker edges, on the third row of PDF page 16."""
    import pdfplumber

    panels = [("InstructGPT", "a-1 b-1 c-1 d-1 d-2"), ("Codex", "c-1 d-1 d-2"),
              ("PaLM", "8B 62B 540B")]
    modes = {(0.3, 0.3, 0.3): "AO", (0.0, 0.45, 0.73): "CoT"}
    with pdfplumber.open(io.BytesIO(data), pages=[16]) as pdf:
        page = pdf.pages[0]
        lines = [l for l in page.lines if 445 < l["top"] < 565 and l["height"] < 0.01]
        ticks = sorted({l["top"] for l in lines if 2 < l["width"] < 3})
        if len(ticks) != 6:
            raise ValueError("Expected six distinct tick heights")
        y100, y0 = ticks[0], ticks[-1]

        def pct(y):
            return 100 * (y0 - y) / (y0 - y100)

        print(f"PDF tick coordinates: 0%={y0:.4f}, 100%={y100:.4f}")
        refs = sorted((l["x0"], l["top"]) for l in lines
                      if l["stroking_color"] == (0.96, 0.29, 0.54))
        if len(refs) != len(panels):
            raise ValueError("Unexpected random baselines")
        for (x, yref), (model, names) in zip(refs, panels):
            curves = [c for c in page.curves if 445 < c["top"] < 565
                      and x < c["x0"] < x + 45 and c["width"] > 50]
            if len(curves) != 2 or {c["stroking_color"] for c in curves} != set(modes):
                raise ValueError(f"Unexpected lines in {model} panel")
            print(model, "Random", round(pct(yref), 1))
            for curve in curves:
                mode = modes[curve["stroking_color"]]
                if len(names.split()) != len(curve["pts"]):
                    raise ValueError("Unexpected number of markers")
                for name, (_, y) in zip(names.split(), curve["pts"]):
                    mark = "between" if chance < pct(y) < pct(yref) else ""
                    print(f"  {name} {mode} y={y:.4f} score~{pct(y):.1f}% {mark}".rstrip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="read files named in SOURCES from this directory")
    parser.add_argument("--figure9", action="store_true", help="also inspect the ACL PDF using pdfplumber")
    args = parser.parse_args()
    big = load("bigbench.json", args.local)["examples"]
    bbh = load("bbh.json", args.local)["examples"]
    aligned = list(align(big, bbh))
    n = len(bbh)
    ao = rescore(bbh, aligned, load("ao.json", args.local)["outputs"], "AO")
    cot = rescore(bbh, aligned, load("cot.json", args.local)["outputs"], "CoT")
    for k, rule in enumerate(("BBH", "multi")):
        print(f"{rule}: AO {ao[k]}/{n} = {ao[k]/n:.1%}, CoT {cot[k]}/{n} = {cot[k]/n:.1%}, "
              f"gap {100*(cot[k]-ao[k])/n:.1f} pp")
    single = sum(Fraction(1, len(c)) for _, c, _ in aligned) / n
    multi = sum(Fraction(len(a), len(c)) for _, c, a in aligned) / n
    print(f"Uniform guess: BBH {float(single):.4%}, multi {float(multi):.4%}")
    if args.figure9:
        figure9(load("acl.pdf", args.local), float(single) * 100)


if __name__ == "__main__":
    main()
