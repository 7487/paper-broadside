# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline MT-Bench prompt audit. Python 3.11+; use -I. No API calls.
Supply the fastchat/llm_judge directory from the pinned FastChat checkout.
The two Python files are executed only after exact SHA-256 checks.
"""
import argparse
import contextlib
from fractions import Fraction
import hashlib
import importlib.util
import io
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import tempfile
import types
from unittest.mock import patch

REV = "587d5cfa1609a43d192cedb8441cac3c17db105d"
Q = "data/mt_bench/question.jsonl"
R = "data/mt_bench/reference_answer/gpt-4.jsonl"
T = "data/judge_prompts.jsonl"
DIGEST = {
    Q: "119565adbab82227089cefdb44c8d7e2cf04dc0a0ec233634c82e7d4e2a944f7",
    R: "f957a5bc977badb66885ec970e6cd08527845780313f0995764260e5777b9b3f",
    T: "fd283293406d024f44c174b094ef48031d0687a4682fd3a56b29b138f80281b6",
    "gen_judgment.py": "b6d74c050f91d93eb8c3e339ccc11f230032b4c6093c65f3683e0eba1c13b2ea",
    "common.py": "71c3b317322845cb05eb6d9b555b03e5084fa59085d24989ce521fcfa8bdc9a7",
}
# Manual classification (question, turn). See the derivations in README.md.
CLEAR = {(111, 1), (111, 2), (114, 1), (114, 2), (120, 2)}
SIGNALS = {(111, 1): "area of the triangle is 0", (111, 2): "collinear",
           (114, 1): "34/36", (114, 2): "94.4%", (120, 2): "1.65"}


def check(ok, what):
    if not ok:
        raise ValueError(what)


def math_checks():
    # The right-angle vertex is the origin, so u and v are the two legs.
    u, v = (-1, 1), (3, 3)
    check(sum(x*y for x, y in zip(u, v)) == 0, "not perpendicular")
    area = Fraction(abs(u[0]*v[1] - u[1]*v[0]), 2)
    radius_sq = Fraction(sum((x-y)**2 for x, y in zip(u, v)), 4)
    print("111: area =", area, "circle area / pi =", radius_sq)
    totals = [a+b for a, b in product(range(1, 7), repeat=2)]
    print("114: successes out of 36 =", sum(t >= 3 for t in totals),
          sum(t >= 3 or t % 2 == 0 for t in totals))
    def f(x):
        return 4*x**3 - 9*x - 14
    print("120: f(2) =", f(2), "f(1.65) =", float(f(Fraction(165, 100))))


def lines(data):
    return [json.loads(s) for s in data.splitlines() if s.strip()]


def write_rows(name, rows):
    path = Path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf8")


class Conversation:
    """Capture the two messages at the API boundary."""
    roles = ("user", "assistant")

    def __init__(self, model):
        self.messages = []

    def set_system_message(self, value):
        self.system = value

    def append_message(self, role, value):
        self.messages.append((role, value))


def replay(files, change_q=False, replace=()):
    # Re-parse inputs for every run. Never modify the source checkout.
    questions, refs = lines(files[Q]), lines(files[R])
    numbers = {q["question_id"]: q for q in questions if q["category"] == "math"}
    check(set(numbers) == set(range(111, 121)), "unexpected math IDs")
    for row in refs:
        i = row["question_id"]
        for k in (1, 2):
            if (i, k) in replace:
                row["choices"][0]["turns"][k-1] = numbers[i]["reference"][k-1]
    if change_q:
        for i in numbers:
            numbers[i]["reference"] = [f"test-{i}-1", f"test-{i}-2"]
    write_rows(Q, questions)
    write_rows(R, refs)
    Path(T).write_bytes(files[T])
    write_rows("data/mt_bench/model_answer/probe.jsonl", (
        {"question_id": q["question_id"], "choices": [{"turns": ["A", "B"]}]}
        for q in questions))
    for name in ("common.py", "gen_judgment.py"):
        Path(name).write_bytes(files[name])

    modules = {n: types.ModuleType(n) for n in
               ["openai", "anthropic", "tqdm", "numpy", "fastchat.model.model_adapter"]}
    modules["tqdm"].tqdm = lambda xs: xs
    adapter = modules["fastchat.model.model_adapter"]
    adapter.get_conversation_template = Conversation
    adapter.OPENAI_MODEL_LIST = ["gpt-4"]
    adapter.ANTHROPIC_MODEL_LIST = []
    captured = []

    def offline(model, conv, **options):
        check(model == "gpt-4", "unexpected judge")
        captured.append((conv.system, conv.messages[0][1]))
        return "offline placeholder"  # no score or model output is used

    name = "fastchat.llm_judge.common"
    spec = importlib.util.spec_from_file_location(name, "common.py")
    common = modules[name] = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules), patch.object(sys, "argv", ["gen_judgment.py"]), \
            patch("builtins.input", return_value=""), contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(common)
        common.chat_completion_openai = offline
        runpy.run_path("gen_judgment.py", run_name="__main__")
    out = lines(Path("data/mt_bench/model_judgment/gpt-4_single.jsonl").read_bytes())
    check(len(out) == len(captured) == 160, "unexpected prompt count")
    result = {}
    for row, pair in zip(out, captured):
        key = (row["question_id"], row["turn"])
        check(key not in result and row["user_prompt"] == pair[1], "capture mismatch")
        result[key] = pair
    return result


def audit(root):
    files = {name: (root / name).read_bytes() for name in DIGEST}
    for name, blob in files.items():
        check(hashlib.sha256(blob).hexdigest() == DIGEST[name], "wrong version: " + name)

    def run(**options):
        with tempfile.TemporaryDirectory() as d, contextlib.chdir(d):
            return replay(files, **options)

    baseline = run()
    math = {(i, k) for i in range(111, 121) for k in (1, 2)}
    refs = {r["question_id"]: r["choices"][0]["turns"] for r in lines(files[R])}
    hits = []
    for i, k in sorted(math):
        for n in range(1, k+1):
            ref = refs[i][n-1]
            check(ref in baseline[i, k][1], f"missing ref {i}/{n} in turn {k}")
            if (i, n) in CLEAR:
                check(SIGNALS[i, n] in ref, "check manual label")
                hits.append((i, k, n))
    print("Prompts: 160 total, 20 math. Flagged reference occurrences:", len(hits))
    print("(question, grading turn, reference turn):", hits)
    for label, options, expected in [
        ("change question fields", {"change_q": True}, set()),
        ("change 111/1 only", {"replace": {(111, 1)}}, {(111, 1), (111, 2)}),
        ("replace five", {"replace": CLEAR}, CLEAR),
        ("also include 113/2", {"replace": CLEAR | {(113, 2)}}, CLEAR | {(113, 2)}),
    ]:
        other = run(**options)
        check(other.keys() == baseline.keys(), "IDs differ")
        changed = {key for key in baseline if baseline[key] != other[key]}
        print(label, len(changed), sorted(changed))
        check(changed == expected, label)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("judge_dir", nargs="?", type=Path, help="FastChat " + REV)
    args = parser.parse_args()
    math_checks()
    if args.judge_dir:
        audit(args.judge_dir.resolve())
