"""Offline audit of RUCAIBox/POPE at 08d957b917e5a378a2f99d35b6293c536a66298b.
Usage: python3 check.py /path/to/POPE  (standard library only, Python 3.9+).
"""

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from itertools import islice
from pathlib import Path
from statistics import median

ANNOTATIONS = "segmentation/coco_ground_truth_segmentation.json"
PAIRS = "POPEv2/dataset/annotations.json"
SPLITS = ("popular", "random", "adversarial")
DIGEST = {  # SHA-256 after normalizing CRLF to LF
    ANNOTATIONS: "026b85c4c8679c1cb144127f88504af30df042fed09fdad56419a335fafe0b2d",
    PAIRS: "321d8dd41a7bd9be5f863c88f40bf50965b6e5f3345db42fe04fcb4c6ba9570e",
    "output/coco/coco_pope_popular.json": "fa3a986eb3d586ceb527371112ad7170f398835cbe0a3f08a7e888771dbd8bd6",
    "output/coco/coco_pope_random.json": "ac25245170b975a5bdf9080b23fd431dfe6be458bc038259c1f4f09a6bef7994",
    "output/coco/coco_pope_adversarial.json": "44bfb0b27f0d438e15164be7fea25addf46d31885be46e15af02fa7ffaa48b60",
}


def read(root, name):
    data = (root / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != DIGEST[name]:
        raise ValueError("Unexpected input version: " + name)
    if name == PAIRS:
        return json.loads(data)
    return [json.loads(line) for line in data.splitlines()]


def noun(text):
    match = re.fullmatch(r"Is there an? (.+) in the image\?", text)
    if not match:
        raise ValueError("Unexpected question template")
    return match[1]


def simulate(pool):
    # Keep the annotation order to break frequency ties, as in POPE utils.py.
    frequency = Counter(obj for objects in pool for obj in objects)
    rank = [obj for obj, _ in frequency.most_common()]
    for objects in pool:
        absent = (obj for obj in rank if obj not in objects)
        yield objects[:3], list(islice(absent, 3))


def fit(pool):
    yes, no = Counter(), Counter()
    for present, absent in simulate(pool):
        yes.update(present)
        no.update(absent)
    return frozenset(obj for obj in no if no[obj] > yes[obj])


def predict(text, no_set):
    return "no" if noun(text) in no_set else "yes"


def score(rows, no_set, name=None):
    counts = Counter((predict(r["text"], no_set), r["label"]) for r in rows)
    tp, fp, tn, fn = [
        counts[key] for key in (("yes", "yes"), ("yes", "no"), ("no", "no"), ("no", "yes"))
    ]
    accuracy = 100 * (tp + tn) / len(rows)
    f1 = 200 * tp / (2 * tp + fp + fn)
    if name:
        print(f"{name:16} {len(rows):4} {tp:4} {fp:4} {tn:4} {fn:4} {accuracy:7.2f} {f1:7.2f}")
    return accuracy, f1


def main(root):
    tests = {s: read(root, f"output/coco/coco_pope_{s}.json") for s in SPLITS}
    pop = tests["popular"]
    held = list(dict.fromkeys(r["image"] for r in pop))
    assert len(held) == 500
    for rows in tests.values():
        assert Counter(r["image"] for r in rows) == dict.fromkeys(held, 6)
        assert Counter(r["label"] for r in rows) == {"yes": 1500, "no": 1500}
        assert len({(r["image"], noun(r["text"])) for r in rows}) == 3000
        assert [r for r in rows if r["label"] == "yes"] == [r for r in pop if r["label"] == "yes"]

    data = read(root, ANNOTATIONS)
    assert all(r["image"] == f"COCO_val2014_{r['image_id']:012d}.jpg" for r in data)
    annotations = {r["image"]: r["objects"] for r in data}
    assert len(data) == len(annotations) == 40504
    assert all(len(v) == len(set(v)) for v in annotations.values())
    assert set(held).issubset(annotations)
    held_set = set(held)
    pool = [v for k, v in annotations.items() if k not in held_set and len(v) >= 3]
    strict = [v for v in pool if len(v) > 3]
    rule = fit(pool)
    print(f"annotations={len(data)} held={len(held)} pool={len(pool)} strict_pool={len(strict)}")
    print(f"no_categories={len(rule)} strict_pool_same_rule={fit(strict) == rule}")
    print("no_set=" + ", ".join(sorted(rule)))

    # Post-fit diagnostics only. Never give the held-out object lists to fit().
    groups = defaultdict(list)
    for row in pop:
        groups[row["image"]].append(row)
    matches = 0
    for key, (ys, ns) in zip(held, simulate([annotations[k] for k in held])):
        actual = [(noun(r["text"]), r["label"]) for r in groups[key]]
        expected = [
            (obj, label) for y, n in zip(ys, ns) for obj, label in ((y, "yes"), (n, "no"))
        ]
        matches += actual == expected
    pos, neg = (
        Counter(noun(r["text"]) for r in pop if r["label"] == label) for label in ("yes", "no")
    )
    print(
        f"popular_reconstructed={matches}/{len(held)} yes_categories={len(pos)} no_categories={len(neg)}"
    )
    print(
        f"yes_only_categories={len(pos.keys() - neg.keys())} yes_only_rows={sum(pos[k] for k in pos if not neg[k])}"
    )
    print(
        f"top3_no_rows={sum(n for _, n in neg.most_common(3))} matched_pairs={sum((pos & neg).values())}"
    )
    print(f"top3_no_categories={', '.join(k for k, _ in neg.most_common(3))}")
    print(f"popular_images_gt3={sum(len(annotations[k]) > 3 for k in held)}")
    print("split               n   TP   FP   TN   FN  acc(%)   F1(%)")
    for split in SPLITS:
        score(tests[split], rule, split)
    score([r for r in pop if len(annotations[r["image"]]) > 3], rule, "popular_gt3")
    quota = pos & neg
    used = Counter()
    balanced = []
    for r in pop:
        k = noun(r["text"])
        if used[k, r["label"]] < quota[k]:
            balanced.append(r)
            used[k, r["label"]] += 1
    score(balanced, rule, "popular_matched")

    # Form non-overlapping blocks in file order. All rules face the same test.
    results = [score(pop, fit(pool[i : i + 500])) for i in range(0, len(pool) - 499, 500)]
    print(f"blocks={len(results)} unused={len(pool) % 500}")
    for name, values in zip(("accuracy", "F1"), zip(*results)):
        print(
            f"block {name} % (min/median/max) {min(values):.2f} {median(values):.2f} {max(values):.2f}"
        )

    paired = defaultdict(list)
    for r in read(root, PAIRS):
        paired[r["image_id"], r["query"]].append(r["label"])
    assert len(paired) == 500 and all(sorted(v) == ["No", "Yes"] for v in paired.values())
    correct = sum(
        predict(q, rule) == y.lower() for (_, q), labels in paired.items() for y in labels
    )
    print(
        f"POPEv2 identical-query opposite-label pairs={len(paired)} correct={correct}/{2 * len(paired)}"
    )


if __name__ == "__main__":
    if len(sys.argv) != 2 or not __debug__:
        sys.exit("Run python3 check.py /path/to/POPE without -O")
    main(Path(sys.argv[1]))
