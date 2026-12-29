"""Run AFTER audit.py in a fresh interpreter. No imports from audit.py."""

import csv
import hashlib
import random
from pathlib import Path

from instruction_following_eval import evaluation_main as ev
from langdetect import DetectorFactory

from rules import generate

data = Path(ev.__file__).parent / "data"
inputs = ev.read_prompt_list(str(data / "input_data.jsonl"))
archive = ev.read_prompt_to_response_dict(
    str(data / "input_response_data_gpt4_20231107_145030.jsonl")
)
rules = {x.prompt: generate(x.prompt) for x in reversed(inputs)}
expected = list(csv.DictReader(open("questions.csv")))
inst = list(csv.DictReader(open("instructions.csv")))
sensitivity = []
for name, responses in [("gpt4", archive), ("rules", rules)]:
    random.seed(0)
    DetectorFactory.seed = 0
    q = [d for d in expected if d["source"] == name]
    checks = [d for d in inst if d["source"] == name]
    assert len(q) == 541 and len(checks) == 834
    for x, y in zip(inputs, q):
        assert x.key == int(y["key"])
        assert hashlib.sha256(responses[x.prompt].encode()).hexdigest() == y["sha256"]
    for label, fn in [
        ("strict", ev.test_instruction_following_strict),
        ("loose", ev.test_instruction_following_loose),
    ]:
        outputs = [fn(x, responses) for x in inputs]
        assert [int(o.follow_all_instructions) for o in outputs] == [
            int(d["original_" + label]) for d in q
        ]
        assert [int(v) for o in outputs for v in o.follow_instruction_list] == [
            int(d["original_" + label]) for d in checks
        ]
        print(
            name, label, "original OK", sum(o.follow_all_instructions for o in outputs)
        )
    # Rescore only language-dependent items. Hold symbol draws fixed by reseeding each item.
    subset = [
        x
        for x in inputs
        if any(
            t.startswith(("change_case:english_", "language:"))
            for t in x.instruction_id_list
        )
    ]

    def run(seed):
        DetectorFactory.seed = seed
        states = {}
        for x in subset:
            random.seed(0)
            states[x.key] = [
                f(x, responses).follow_instruction_list
                for f in (
                    ev.test_instruction_following_strict,
                    ev.test_instruction_following_loose,
                )
            ]
        return states

    base = run(0)
    for seed in [1, 2, 3, 4, 5, 6, 7, 8, 9]:
        other = run(seed)
        for j in range(2):
            diff = [str(k) for k in base if base[k][j] != other[k][j]]
            change = sum(int(all(other[k][j])) - int(all(base[k][j])) for k in base)
            sensitivity.append(
                [name, seed, ["strict", "loose"][j], len(base), change, " ".join(diff)]
            )
    if name == "rules":
        DetectorFactory.seed = 0
        random.seed(0)
        shifted = {
            x.prompt: responses[inputs[(i + 1) % len(inputs)].prompt]
            for i, x in enumerate(inputs)
        }
        out = [ev.test_instruction_following_strict(x, shifted) for x in inputs]
        print(
            "shifted original strict",
            sum(o.follow_all_instructions for o in out),
            sum(sum(o.follow_instruction_list) for o in out),
        )
with open("language.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "source",
            "seed",
            "metric",
            "n",
            "prompt_delta_vs_seed0",
            "changed_instruction_keys",
        ]
    )
    w.writerows(sensitivity)
