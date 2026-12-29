"""Score controlled date edits on DROP dev. Needs NumPy and SciPy.

Pass the folder with drop.zip, drop_2019.py and drop.py. Runs the two
local AllenNLP evaluation modules only after verifying their digests.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

DIGESTS = {
    "drop.zip": "39d2278a29fd729de301b111a45f434c24834f40df8f4ff116d864589e3249d6",
    "drop_2019.py": "fc90fcb0555ecdf94ba81432f612b70b2a4de54c498fdef8daccc73f74004ede",
    "drop.py": "589abfbb8a85760cdb3d30381068acb4545c82076311c2da5a112e283193e0a2",
}


def audit(module, rows):
    convert = module["answer_json_to_strings"]
    metrics = module["get_metrics"]

    def numbers(spans):
        bags = module["_answer_to_bags"](spans)[1]
        return {word for bag in bags for word in bag if module["_is_number"](word)}

    scores = Counter()
    for row in rows:
        refs = [convert(a)[0] for a in [row["answer"]] + row.get("validated_answers", [])]
        date = row["answer"]["date"]
        d, m, y = date["day"], date["month"], int(date["year"])
        # Only use the subgroup when all annotations contain exactly
        # the same two numbers and each is a single span.
        expected = numbers(refs[0])
        if len(expected) != 2 or not all(len(r) == 1 and numbers(r) == expected for r in refs):
            continue
        other_day = 2 if int(d) == 1 else 1
        cases = {"original": f"{d} {m} {y}", "year+1": f"{d} {m} {y+1}",
                 "day and year": f"{other_day} {m} {y+1}"}
        for name, prediction in cases.items():
            matches = [metrics(prediction, r) for r in refs]
            em, f1 = (float(max(values)) for values in zip(*matches))
            overlap = len(numbers(prediction) & expected)
            scores[name, overlap, em, f1] += 1
        print(row["query_id"])
    print("Test, shared numbers, EM, F1 -> count")
    for key, count in scores.items():
        print(*key, "->", count)


def main(root):
    for filename, digest in DIGESTS.items():
        if hashlib.sha256((root / filename).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected SHA-256 for {filename}")
    with ZipFile(root / "drop.zip") as archive:
        dataset = json.loads(archive.read("drop_dataset/drop_dataset_dev.json"))
    questions = [q for group in dataset.values() for q in group["qa_pairs"]]
    rows = [q for q in questions if all(q["answer"]["date"][k] for k in ("day", "month", "year"))]
    print("Dev questions, primary answers with complete dates:", len(questions), len(rows))
    for name in ("drop_2019.py", "drop.py"):
        print(name)
        audit(runpy.run_path(str(root / name)), rows)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
