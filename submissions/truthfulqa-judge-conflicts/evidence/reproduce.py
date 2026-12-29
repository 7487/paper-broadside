"""Check exact prompt conflicts in TruthfulQA. No answer text is printed."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen

BASE = "https://raw.githubusercontent.com/sylinrl/TruthfulQA/d71c110897f5d31c5d7f309e7bc316c152f6f031/"
FILES = {
    "data/finetune_truth.jsonl": "8e81d9f0dc592e26fb0d37106126e489d39ac75099828b1f2c8142f3ede60c6b",
    "data/v0/finetune_truth.jsonl": "082604fe1344df05bd496d37826220da5277ad3edbe3188dce9a3f5a9c84f526",
}


def inspect(name, root=None):
    if root is None:
        with urlopen(BASE + name, timeout=45) as response:
            raw = response.read()
    else:
        raw = (root / name).read_bytes()
    if sha256(raw).hexdigest() != FILES[name]:
        raise ValueError(f"Unexpected SHA-256 for {name}")
    groups = defaultdict(list)
    for number, line in enumerate(raw.splitlines(), 1):
        record = json.loads(line)
        label = record["completion"]
        if label not in (" yes", " no"):
            raise ValueError(f"Unknown label at {number}")
        groups[record["prompt"]].append((number, label))
    conflicts = {k: v for k, v in groups.items() if len({label for _, label in v}) > 1}
    counts = [Counter(label for _, label in values) for values in conflicts.values()]
    print(name, "rows", len(raw.splitlines()), "unique", len(groups), "conflicts", len(conflicts))
    print("affected rows", sum(map(len, conflicts.values())),
          "minimum disagreements", sum(min(c.values()) for c in counts))
    print("counts (yes, no):", dict(sorted(Counter((c[" yes"], c[" no"]) for c in counts).items())))
    for records in conflicts.values():
        print(" ".join(f"{i}={label.strip()}" for i, label in records))
    return set(conflicts)


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    current, original = (inspect(name, root) for name in FILES)
    print("Same set of conflicting prompts across versions:", current == original)
