"""Rescore the two specified GSM8K items, holding archive predictions fixed.

Run without arguments for two pinned public downloads. Alternatively supply
a directory containing the unmodified test.jsonl and example_model_solutions.jsonl.
"""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

BASE = ("https://raw.githubusercontent.com/openai/grade-school-math/"
        "3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/")
DIGESTS = {
    "test.jsonl": "3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14",
    "example_model_solutions.jsonl": "4bc62db838f8418365d51c627bd66294cbdca9fb7f01519cb13f0dce8c51580b",
}
SYSTEMS = ("6b_finetuning", "6b_verification", "175b_finetuning", "175b_verification")
# One-based lines. The second change assumes only the group count is asked.
PROPOSED = {455: str(2 * 4 * 30), 750: str(12 - 6)}


def load(name, directory):
    if directory is None:
        with urlopen(BASE + name, timeout=60) as response:
            raw = response.read()
    else:
        raw = (directory / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGESTS[name]:
        raise ValueError("Check file version and line endings: " + name)
    return [json.loads(line) for line in raw.splitlines()]


def final(text, marker="A: "):
    _, found, suffix = text.rpartition(marker)
    return suffix.strip().replace(",", "") if found else None


def main(directory):
    test = load("test.jsonl", directory)
    archive = load("example_model_solutions.jsonl", directory)
    if len(test) != len(archive):
        raise ValueError("Different archive and test lengths")
    labels = {}
    for row, (item, entry) in enumerate(zip(test, archive), 1):
        label = final(item["answer"], "#### ")
        if (not label or label != final(entry["ground_truth"])
                or item["question"] != entry["question"]):
            raise ValueError(f"Archive/test mismatch at row {row}")
        labels[row] = label
    print("Aligned rows:", len(test))
    print("Original to proposed:", [(i, labels[i], v) for i, v in PROPOSED.items()])

    for name in SYSTEMS:
        predictions = {i: final(r[name]["solution"]) for i, r in enumerate(archive, 1)}
        old = {i for i, v in predictions.items() if v == labels[i]}
        saved = {i for i, r in enumerate(archive, 1) if r[name]["is_correct"]}
        if old != saved:
            raise ValueError(f"Archive flags differ at {sorted(old ^ saved)}")
        new = {i for i, v in predictions.items() if v == PROPOSED.get(i, labels[i])}
        print(name, "answers:", [predictions[i] for i in PROPOSED],
              "correct:", len(old), "->", len(new),
              "gains:", sorted(new - old), "losses:", sorted(old - new),
              "455 only:", len(old) + int(455 in new) - int(455 in old),
              "omit 750 after changing 455:", f"{len(new - {750})}/{len(test) - 1}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path)
    main(parser.parse_args().directory)
