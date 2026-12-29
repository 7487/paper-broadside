"""Run with the pinned google-research directory on PYTHONPATH. See README.md."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import string
from unittest.mock import patch

from langdetect import DetectorFactory
from instruction_following_eval import evaluation_main as ev

root = Path(ev.__file__).parent
digests = {
    "evaluation_main.py": "c4dcf96b3bf88035966866b90e3d54ce25c547b074c6c5df54dc5991a850145b",
    "instructions.py": "81a1896440b672465bb9c912ea8acdad8390d3b488e48de4e4fa38a1ee43177c",
    "instructions_registry.py": "5e09fc0fd1b030fdbf5b91c1c4550b56515d8b106f1b9058ccc8bf9acb648715",
    "instructions_util.py": "82bb3339329bd4c5e9f173ceb3889619129c9f7e8ec7261d97c8bbf90b2f31c4",
    "data/input_data.jsonl": "86ea91641ee9e6b891330f3f019e82c481abddbdea5945106df1dfe59757fbc2",
    "data/input_response_data_gpt4_20231107_145030.jsonl": "0cff1d1469b774e80296bee20ca696894df35f3c6d6539f2c886d67c07599dcb",
}
for name, digest in digests.items():
    if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
        raise ValueError("Version mismatch: " + name)


def load(name):
    return [json.loads(s) for s in (root / "data" / name).read_text(encoding="utf8").splitlines()]


def copy_only(prompt):
    # Designed after inspecting this benchmark. No labels or responses as inputs.
    word = re.compile(r"\brepeat\b", re.I)
    if not word.search(prompt):
        return None
    lines = prompt.strip().splitlines()
    return lines[-1 if word.search(lines[0]) else 0].strip()


def score(item, text, letter):
    def strict():
        return ev.test_instruction_following_strict(ev.InputExample(**item), {item["prompt"]: text})

    if letter is None:
        return strict()
    with patch("random.choice", return_value=letter) as draw:
        result = strict()
        draw.assert_called_once_with(list(string.ascii_letters))
        return result


DetectorFactory.seed = 0
items = load("input_data.jsonl")
predictions = [copy_only(item["prompt"]) for item in items]
records = load("input_response_data_gpt4_20231107_145030.jsonl")
archive = {r["prompt"]: r["response"] for r in records}
assert len(items) == len(records) == len(archive) == 541
assert set(archive) == {d["prompt"] for d in items}
rid = "combination:repeat_prompt"
print("selection (selected, tagged):", Counter(
    (v is not None, rid in d["instruction_id_list"]) for d, v in zip(items, predictions)))
print("line key instructions trials copy_strict archive_strict copy_repeat archive_repeat archive_equals_copy")
fixed = Counter()
single = Counter()
random_pairs = Counter()
repeat = Counter()
for line, (d, v) in enumerate(zip(items, predictions), 1):
    if v is None:
        if rid in d["instruction_id_list"]:
            print("missed", line, d["key"])
        continue
    i = d["instruction_id_list"].index(rid)
    assert v == d["kwargs"][i]["prompt_to_repeat"].strip()
    original = archive[d["prompt"]]
    letters = string.ascii_letters if d["key"] == 1129 else [None]
    pairs = [(score(d, v, c), score(d, original, c)) for c in letters]
    outcomes = [(int(a.follow_all_instructions), int(b.follow_all_instructions)) for a, b in pairs]
    checks = {(int(a.follow_instruction_list[i]), int(b.follow_instruction_list[i])) for a, b in pairs}
    assert len(checks) == 1
    bits = checks.pop()
    repeat[bits] += 1
    size = len(d["instruction_id_list"])
    print(line, d["key"], size, len(pairs), *map(sum, zip(*outcomes)), *bits, int(original.strip() == v))
    if len(pairs) == 1:
        fixed.update(outcomes)
        if size == 1:
            single.update(outcomes)
    else:
        random_pairs.update(outcomes)
print("pairs (copy, archive)")
print("repeat only, selected:", repeat)
print("strict, single instruction:", single)
print("strict, selected excluding 1129:", fixed)
print("strict, 1129 per letter:", random_pairs)
base = sum((a-b)*n for (a,b), n in fixed.items())
print("net change by number of letter choices:", {base+a-b: sum(
    n for (x,y),n in random_pairs.items() if x-y == a-b) for a,b in sorted(random_pairs)})
