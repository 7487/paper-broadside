"""Recompute caption-length results and audit archived decisions, without images."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

BASE = ("https://raw.githubusercontent.com/RAIVNLab/sugar-crepe/"
        "0047054b243992f0fad63d6f64f7544862daf846/")
HASHES = {
    "data/add_obj.json": "1b9d76b93139a937b8dc1ada92a4f05ecc821bb3c291d752428bafadd4bb0682",
    "data/add_att.json": "012d88d729693d193760e6f3393b06a1cf874380a9db0062e937201199fe044d",
    "data/replace_obj.json": "9d299600639947e9d15281a9ded1382b376cf4ea088a8d08a1314bfe76e81898",
    "data/replace_att.json": "9fe55fd4c0a9ad1f85d486d9f6d0215b41f867eb025026e7f7b5ce44352545ee",
    "gpt-4v-results/positive-first/gpt4v-add_obj.json":
        "647cf3bbcc0b77f2cda02e536b92bb6f466f8d1085d582ab2d93e1173470ed8a",
    "gpt-4v-results/negative-first/gpt4v-add_obj.json":
        "85911960dc373d45de27b776921be9678219f9065b318d8968b628ed134414e9",
    "gpt-4v-results/positive-first/gpt4v-add_att.json":
        "90561720c6afe02dadc75bf44cf106f9f6952f03a5853e1ccda58c7580d5ca4b",
    "gpt-4v-results/negative-first/gpt4v-add_att.json":
        "958be0d8a92e922dbdca9e18f0cf2213d0547943524bc827373aebca47dca73f",
}


def load(path, root):
    if root is None:
        with urlopen(BASE + path, timeout=60) as response:
            data = response.read()
    else:
        data = (root / path).read_bytes()
    if sha256(data).hexdigest() != HASHES[path]:
        raise ValueError(f"Unexpected SHA-256 for {path}")
    return json.loads(data)


def compare(row, size=len):
    a = size(row["caption"])
    b = size(row["negative_caption"])
    return "shorter" if a < b else "longer" if a > b else "tie"


def correct(rows, archive):
    if rows.keys() != archive.keys():
        raise ValueError("The archive and dataset do not have the same item keys")
    successes = set()
    for key, row in rows.items():
        entry = archive[key]
        if any(entry[k] != row[k] for k in ("caption", "negative_caption", "filename")):
            raise ValueError(f"Unmatched item {key}")
        choice = entry["answer"]["multiple_choice_answer"]
        if (choice == row["caption"]) != entry["correct"]:
            raise ValueError(f"Unmatched recorded score at {key}")
        if entry["correct"]:
            successes.add(key)
    return successes


def main(root):
    totals = Counter()
    for subset in ("add_obj", "add_att", "replace_obj", "replace_att"):
        rows = load(f"data/{subset}.json", root)
        counts = Counter(compare(row) for row in rows.values())
        words = Counter(compare(row, lambda text: len(text.split())) for row in rows.values())
        print(subset, len(rows), "characters:", dict(counts), "words:", dict(words))
        if not subset.startswith("add_"):
            continue
        totals.update(counts)
        totals["word_hits"] += words["shorter"]
        positive, negative = (
            correct(rows, load(f"gpt-4v-results/{order}-first/gpt4v-{subset}.json", root))
            for order in ("positive", "negative")
        )
        print("  Archive hits positive first / negative first / mean accuracy:",
              len(positive), len(negative),
              f"{(len(positive) + len(negative)) / (2 * len(rows)):.2%}")
        for outcome in ("longer", "tie"):
            keys = {key for key, row in rows.items() if compare(row) == outcome}
            print(f"  {outcome}: both orders correct {len(keys & positive & negative)}/{len(keys)}")
            totals[outcome + "_both"] += len(keys & positive & negative)
    print("ADD totals:", dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path,
                        help="Optional local sugar-crepe repository root for offline use.")
    main(parser.parse_args().root)
