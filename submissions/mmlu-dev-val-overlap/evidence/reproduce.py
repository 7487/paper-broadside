"""Audit the published MMLU archive without extracting or printing any questions.

Usage: python3 evidence/reproduce.py data.tar
"""
import csv
import hashlib
import io
import re
import sys
import tarfile
from collections import Counter, defaultdict


def main(path):
    digest = hashlib.sha256()
    with open(path, "rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != "bec563ba4bac1d6aaf04141cd7d1605d7a5ca833e38f994051e818489592989b":
        raise SystemExit("Unexpected data.tar SHA-256: " + digest.hexdigest())

    # CSV record numbers are 1-based. Each file has no header.
    rows = defaultdict(list)
    with tarfile.open(path, "r:") as archive:
        for member in archive:
            match = re.fullmatch(r"data/(dev|val|test)/([a-z_]+)_\1\.csv", member.name)
            if match is None or not member.isfile():
                continue
            split, subject = match.groups()
            with io.TextIOWrapper(archive.extractfile(member), encoding="utf-8", newline="") as stream:
                for index, row in enumerate(csv.reader(stream), 1):
                    if len(row) != 6 or row[-1] not in ("A", "B", "C", "D"):
                        raise ValueError((member.name, index))
                    rows[split].append((subject, index, tuple(row)))

    pool = defaultdict(list)
    for split in ("dev", "val"):
        for subject, index, row in rows[split]:
            pool[row[:5]].append((split, subject, index, row[5]))

    counts = Counter()
    hits = Counter()
    conflicts = 0
    for subject, index, row in sorted(rows["test"]):
        found = False
        for split, other, number, label in pool.get(row[:5], []):
            if label != row[5]:
                conflicts += 1
                continue
            found = True
            counts[split, "same" if subject == other else "cross"] += 1
            print(f"{split}/{other}:{number} -> test/{subject}:{index}")
        hits[subject] += found
    for split in ("dev", "val", "test"):
        print(split, len(rows[split]), "rows")
    for split in ("dev", "val"):
        print(split, "same-subject pairs", counts[split, "same"],
              "cross-subject pairs", counts[split, "cross"])
    print("Pairs with conflicting labels:", conflicts)
    total = len(rows["test"])
    matched = sum(hits.values())
    print(f"Test rows with an exact match: {matched}/{total} ({100 * matched / total:.4f}%)")
    for subject in ("college_physics", "clinical_knowledge", "college_medicine"):
        size = sum(name == subject for name, _, _ in rows["test"])
        print(f"{subject}: {hits[subject]}/{size}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 evidence/reproduce.py data.tar")
    main(sys.argv[1])
