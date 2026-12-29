"""Recount a local copy of the public ScienceQA run. No API calls or model inference."""

import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path


def read(root, name, digest):
    # Git may check out LF files with CRLF on Windows.
    raw = (root / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected input bytes: {name}")
    return json.loads(raw)


def main(root):
    # lupantech/ScienceQA at 2cbf8318e07b9ece895bb2ae605e71e38d623264
    problems = read(root, "data/scienceqa/problems.json",
                    "4d9b598da966d9736dd79e430a97da861a2216aeb7483a5092350e823ab20ce7")
    splits = read(root, "data/scienceqa/pid_splits.json",
                  "85c7820b9f136e572579a01dab2c77a7f8140b59211e421fa5182491d45ee3a7")
    run = read(root, "results/gpt3/final_test_QCM-ALE_2_seed_3.json",
               "e98a6b15e9690d7e7735598a8a8741a479b713ab7759846d0527a8157f09028b")
    ids = splits["test"]
    pred, out, cfg = run["results"], run["outputs"], run["args"]
    if not (len(ids) == len(set(ids)) == run["count"] == 4241
            and set(ids) == set(pred) == set(out)
            == {q for q, p in problems.items() if p["split"] == "test"}):
        raise ValueError("Test IDs disagree")

    groups = {name: [] for name in ("NAT", "SOC", "LAN", "TXT", "IMG", "NO", "G1-6", "G7-12")}
    subjects = {"natural science": "NAT", "social science": "SOC", "language science": "LAN"}
    correct, empty, fallback = set(), set(), set()
    nonempty_patterns = Counter()
    for q in ids:
        p = problems[q]
        groups[subjects[p["subject"]]].append(q)
        if p["hint"]:
            groups["TXT"].append(q)
        if p["image"]:
            groups["IMG"].append(q)
        if not (p["hint"] or p["image"]):
            groups["NO"].append(q)
        groups["G1-6" if int(p["grade"][5:]) <= 6 else "G7-12"].append(q)

        n = len(p["choices"])
        if not (0 <= pred[q] < n and 0 <= p["answer"] < n):
            raise ValueError("Invalid option index")
        if pred[q] == p["answer"]:
            correct.add(q)
        if out[q] == "":
            empty.add(q)

        # Match the released parser, including its unescaped final dot.
        hits = re.findall(r"The answer is ([A-Z]).", out[q])
        options = cfg["options"][:n]
        if len(hits) == 1 and hits[0] in options:
            if options.index(hits[0]) != pred[q]:
                raise ValueError("Parsed choice disagrees with stored prediction")
        else:
            fallback.add(q)
            if out[q] != "":
                nonempty_patterns[len(hits), len(set(hits))] += 1

    if len(correct) != run["correct"] or abs(len(correct) / len(ids) * 100 - run["acc"]) > 1e-9:
        raise ValueError("Recount disagrees with stored accuracy")
    groups["Avg"] = ids
    print("group      n  hits  empty  credited  stored  empty=0  empty=1/k  nonempty-only (%)")
    for label, members in groups.items():
        size = len(members)
        blanks = empty.intersection(members)
        hits = len(correct.intersection(members))
        credited = len(blanks & correct)
        rest = hits - credited
        chance = sum(1 / len(problems[q]["choices"]) for q in blanks)
        print(f"{label:6} {size:5} {hits:5} {len(blanks):6} {credited:9} "
              f"{100*hits/size:7.2f} {100*rest/size:8.2f} {100*(rest+chance)/size:10.2f} "
              f"{100*rest/(size-len(blanks)):14.2f}")
    print("Options per empty record:", sorted(Counter(len(problems[q]["choices"]) for q in empty).items()))
    print("Parsed and matched:", len(ids) - len(fallback))
    print("Parsed and correct:", len(correct - fallback))
    print("Other fallback records / credited:", len(fallback - empty), len((fallback - empty) & correct))
    print("Nonempty fallback (matches, distinct letters):", dict(nonempty_patterns))

    # Optional compatibility check only. The restart positions were fitted after
    # seeing the data. They are not logs and do not enter any score above.
    for label, restarts in [("continuous", (0,)),
                            ("post hoc", (0, 60, 100, 530, 1240, 1470, 1540, 1810, 2170))]:
        matched = 0
        for pos, q in enumerate(ids):
            if pos in restarts:
                rng = random.Random(cfg["seed"])
                if rng.sample(splits["train"], cfg["shot_number"]) != run["shot_qids"]:
                    raise ValueError("Demonstration IDs disagree on this Python version")
            if q in fallback:
                matched += rng.choice(range(len(problems[q]["choices"]))) == pred[q]
        print(f"Fallback replay ({label}): {matched}/{len(fallback)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python recount.py PATH_TO_SCIENCEQA")
    main(Path(sys.argv[1]))
