"""Offline audit. Run from this directory, with the pinned Google checkout on PYTHONPATH."""

import csv
import hashlib
import itertools
import json
import random
import re
import string
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from instruction_following_eval import evaluation_main as ev
from instruction_following_eval import instructions as ins
from langdetect import DetectorFactory

from initial import generate as initial
from rules import generate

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
    return [json.loads(s) for s in (root / "data" / name).read_text().splitlines()]


rows = load("input_data.jsonl")
assert (
    len(rows)
    == len({d["key"] for d in rows})
    == len({d["prompt"] for d in rows})
    == 541
)
assert sum(len(d["instruction_id_list"]) for d in rows) == 834
rules = [generate(d["prompt"]) for d in rows]
first = [initial(d["prompt"]) for d in rows]
raw = load("input_response_data_gpt4_20231107_145030.jsonl")
ref = {x["prompt"]: x["response"] for x in raw}
assert len(raw) == len(ref) == 541 and all(d["prompt"] in ref for d in rows)
sources = {
    "gpt4": [ref[d["prompt"]] for d in rows],
    "rules": rules,
    "initial": first,
    "constant": ["The sun is up."] * 541,
}
DetectorFactory.seed = 0
reg = ev.instructions_registry.INSTRUCTION_DICT
orig = reg.copy()


class Literal(ins.LetterFrequencyChecker):
    def build_description(self, **kw):
        symbol = kw["letter"]
        if symbol in ("#", "!"):
            super().build_description(**dict(kw, letter="a"))
            self._letter = symbol
        else:
            super().build_description(**kw)


class One(ins.ConstrainedResponseChecker):
    def check_following(self, v):
        return sum(o in v for o in self._constrained_responses) == 1


class Answer(ins.RepeatPromptThenAnswer):
    def check_following(self, v):
        return super().check_following(v) and bool(
            v.strip()[len(self._prompt_to_repeat.strip()) :].strip()
        )


class Whole(ins.KeywordFrequencyChecker):
    def check_following(self, v):
        n = len(re.findall(r"\b" + re.escape(self._keyword) + r"\b", v, re.I))
        return (
            n < self._frequency
            if self._comparison_relation == "less than"
            else n >= self._frequency
        )


def configure(d, mode):
    reg.update(orig)
    if mode != "original":
        reg["keywords:letter_frequency"] = Literal
        if d["key"] in (3749, 3754):
            assert "exactly one" in d["prompt"]
            reg["detectable_format:constrained_response"] = One
        if d["key"] == 1174:
            d = deepcopy(d)
            assert d["kwargs"][0] == dict(
                letter="o", let_relation="less than", let_frequency=6
            )
            assert "letter o should appear at least 6 times" in d["prompt"]
            d["kwargs"][0]["let_relation"] = "at least"
        if d["key"] == 337:
            d = deepcopy(d)
            assert (
                d["kwargs"][0]["num_words"] == 336
                and "at least 400 words" in d["prompt"]
            )
            d["kwargs"][0]["num_words"] = 400
    if mode in ("answer", "whole"):
        reg["combination:repeat_prompt"] = Answer
    if mode == "whole":
        reg["keywords:frequency"] = Whole
    return ev.InputExample(**d)


def score(d, v, mode):
    x = configure(d, mode)
    return tuple(
        f(x, {x.prompt: v}).follow_instruction_list
        for f in (
            ev.test_instruction_following_strict,
            ev.test_instruction_following_loose,
        )
    )


def metrics(pair):
    return tuple(n for a in pair for n in (int(all(a)), sum(a)))


def total(pairs):
    return tuple(map(sum, zip(*(metrics(p) for p in pairs))))


def common(d, v, mode):
    # Same set of variants as evaluation_main, but require one common passing variant.
    lines = v.split("\n")
    variants = [v] + [
        "\n".join(x).strip() for x in (lines[1:], lines[:-1], lines[1:-1])
    ]
    x = configure(d, mode)
    return any(
        ev.test_instruction_following_strict(x, {x.prompt: w}).follow_all_instructions
        for w in variants + [z.replace("*", "") for z in variants]
    )


def save(name, header, records):
    with open(name + ".csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(records)


modes = ["original", "core", "answer", "whole"]
cols = ["strict_prompt", "strict_instruction", "loose_prompt", "loose_instruction"]
summary = []
detail = []
questions = []
types = []
variation = []
for name, vs in sources.items():
    graded = {}
    for mode in modes:
        random.seed(0)
        if mode == "original":
            # Unmodified official paths, strict sweep followed by loose sweep.
            reg.update(orig)
            sweeps = [
                [
                    f(ev.InputExample(**d), {d["prompt"]: v}).follow_instruction_list
                    for d, v in zip(rows, vs)
                ]
                for f in (
                    ev.test_instruction_following_strict,
                    ev.test_instruction_following_loose,
                )
            ]
            pairs = list(zip(*sweeps))
        else:
            pairs = [score(d, v, mode) for d, v in zip(rows, vs)]
        graded[mode] = pairs
        print(name, mode, total(pairs), flush=True)
        summary.append([name, mode, *total(pairs)])
    random_lines = [i for i, d in enumerate(rows) if d["key"] in (1122, 1129)]
    base = total(p for i, p in enumerate(graded["original"]) if i not in random_lines)
    possibilities = []
    for i in random_lines:
        values = []
        for c in string.ascii_letters:
            with patch("random.choice", return_value=c) as choice:
                vals = metrics(score(rows[i], vs[i], "original"))
                assert choice.call_count == 2
            values.append(vals)
        possibilities.append(values)
    for j, col in enumerate(cols):
        counts = Counter(
            base[j] + a[j] + b[j] for a, b in itertools.product(*possibilities)
        )
        print(name, col, sorted(counts.items()))
        for value, n in sorted(counts.items()):
            variation.append([name, col, value, n])
    for i, (d, v) in enumerate(zip(rows, vs)):
        labels = d["instruction_id_list"]
        assert all(len(arr) == len(labels) for m in modes for arr in graded[m][i])
        for j, label in enumerate(labels):
            detail.append(
                [
                    name,
                    i + 1,
                    d["key"],
                    j + 1,
                    label,
                    *[int(a[j]) for m in modes for a in graded[m][i]],
                ]
            )
        shared = [int(common(d, v, m)) for m in ["core", "whole"]]
        assert all(
            t <= int(all(graded[m][i][1])) for t, m in zip(shared, ["core", "whole"])
        )
        questions.append(
            [
                name,
                i + 1,
                d["key"],
                len(labels),
                len(v),
                hashlib.sha256(v.encode()).hexdigest(),
                *[int(all(a)) for m in modes for a in graded[m][i]],
                *shared,
            ]
        )
    for lab in sorted(reg):
        group = [x for x in detail if x[0] == name and x[4] == lab]
        types.append([name, lab, len(group), *map(sum, zip(*(x[5:] for x in group)))])
header = [m + "_" + s for m in modes for s in ("strict", "loose")]
save("summary", ["source", "mode", *cols], summary)
save("random", ["source", "metric", "passed", "combinations_of_2704"], variation)
save("instructions", ["source", "line", "key", "position", "type", *header], detail)
save(
    "questions",
    [
        "source",
        "line",
        "key",
        "n",
        "chars",
        "sha256",
        *header,
        "core_common",
        "whole_common",
    ],
    questions,
)
save("types", ["source", "type", "n", *header], types)
