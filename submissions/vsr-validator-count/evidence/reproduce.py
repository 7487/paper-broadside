"""Recount VSR validation records. No IDs or captions are written or printed."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

BASE = ("https://raw.githubusercontent.com/cambridgeltl/visual-spatial-reasoning/"
        "b27a0af0ee1462d2b6b92c8c83e869d9254a241a/data/")
RAW = "data_files/all_vsr_raw_data.jsonl"
FINAL = "data_files/all_vsr_validated_data.jsonl"
TEST = "splits/random/test.jsonl"
HASHES = {
    RAW: "8ffdc9aff1155f996bdb82f114409d9b9fa730fa93e78e9bae864698e3b985ac",
    FINAL: "096251a50060c63b242e074697d835acd0e7d5c97eedaeeccf08301982f1252e",
    TEST: "8ade82a0b93ac9dc1e53f6cf1f11e9d5536776a3715102b6b4d27d4f81d551cc",
}


def load(path, root):
    if root is None:
        with urlopen(BASE + path, timeout=60) as response:
            data = response.read()
    else:
        data = (root / path).read_bytes()
    if sha256(data).hexdigest() != HASHES[path]:
        raise ValueError(f"Unexpected SHA-256 for {path}")
    for line in data.splitlines():
        row = json.loads(line)
        # Raw records use arrays. The other files store JSON-encoded arrays.
        yes, no = (row[f"vote_{vote}_validator_id"] for vote in ("true", "false"))
        yes, no = (tuple(sorted(json.loads(v) if isinstance(v, str) else v))
                   for v in (yes, no))
        agree, oppose = (yes, no) if row["label"] == 1 else (no, yes)
        yield (row["image"], row["caption"], row["label"],
               row["annotator_id"], agree, oppose)


def summarize(rows):
    results = Counter()
    for _, _, _, original, agree, oppose in rows:
        votes = agree + oppose
        unique = set(votes)
        other = unique - {original}
        # Count any agreeing vote for an ID, even if it also voted against.
        support = set(agree) - {original}
        results["<3 entries"] += len(votes) < 3
        results["<2 agreeing entries"] += len(agree) < 2
        results["same ID repeated"] += len(unique) < len(votes)
        results["ID on both sides"] += bool(set(agree) & set(oppose))
        results["original ID present"] += original in unique
        results["<3 unique IDs"] += len(unique) < 3
        results["<2 unique supporting IDs"] += len(set(agree)) < 2
        results["<3 unique other IDs"] += len(other) < 3
        results["<2 unique other supporting IDs"] += len(support) < 2
    print("Rows:", len(rows))
    for key, value in results.items():
        print(f"  {key}: {value}")


def main(root):
    raw = list(load(RAW, root))
    final = list(load(FINAL, root))
    test = list(load(TEST, root))
    writers = {r[3] for r in raw}
    validators = {v for r in raw for v in r[4] + r[5]}
    print("Raw rows / writers / validators / overlap:",
          len(raw), len(writers), len(validators), len(writers & validators))
    kept = Counter(r for r in raw if len(r[4]) >= 2 * len(r[5]))
    if kept != Counter(final) or Counter(test) - kept:
        raise ValueError("Row reconciliation failed")
    print("Raw rows meeting 2/3 match final records. Random test is a subset.")
    for name, records in (("Final", final), ("Random test", test)):
        print(name)
        summarize(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", nargs="?", type=Path,
                        help="Optional path to the VSR data/ directory for offline use.")
    main(parser.parse_args().data_root)
