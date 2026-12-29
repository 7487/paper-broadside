"""Verify MathVista Table 2, Q-only shots. Python 3.10+, standard library.

Use --fetch for the public files, or --root DIR for an extracted snapshot.
No model calls, third-party code execution, or output of questions or answers.
"""

import argparse
import ast
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

REV = "827910f3cad39653816236d6ff60dee29b8a2138"
BASE = f"https://raw.githubusercontent.com/lupantech/MathVista/{REV}/"
# Concatenate the 14 files in sorted POSIX path order, with CRLF changed to LF.
SHA256 = "01095281c932ef5b7e63c1e876e53106edef3b13ab72c92b77076dc32b05482e"
RUNS = [
    ("claude", "solution"), ("chatgpt", "solution"), ("gpt4", "solution"),
    ("chatgpt", "code"), ("gpt4", "code"), ("gpt4", None),
]
TASKS = ["figure question answering", "geometry problem solving", "math word problem",
         "textbook question answering", "visual question answering"]
SKILLS = ["algebraic reasoning", "arithmetic reasoning", "geometry reasoning",
          "logical reasoning", "numeric commonsense", "scientific reasoning",
          "statistical reasoning"]


def require(ok, where):
    if not ok:
        raise ValueError(f"Check failed at {where}")


def path(model, kind, prefix):
    suffix = f"_2shot_{kind}" if kind else ""
    return f"results/{model}/{prefix}_{model}{suffix}.json"


def inputs(root):
    names = ["data/testmini.json", "evaluation/build_query.py"]
    names += [path(m, k, p) for m, k in RUNS for p in ("output", "scores")]
    files = {}
    digest = hashlib.sha256()
    for name in sorted(names):
        if root is not None:
            raw = (root / name).read_bytes()
        else:
            with urlopen(BASE + name, timeout=90) as response:
                raw = response.read()
        files[name] = raw.replace(b"\r\n", b"\n")
        digest.update(files[name])
    require(digest.hexdigest() == SHA256, f"snapshot {REV} / SHA-256")
    return files


def stem(row):
    text = "Question: " + row["question"]
    if row.get("unit"):
        text += f" (Unit: {row['unit']})"
    if row.get("choices"):
        text += "\nChoices:"
        for i, choice in enumerate(row["choices"]):
            text += f"\n({chr(65 + i)}) {choice}"
    return text


def examples(files, data):
    # Treat the Python file as text. Only read the literal list, never run it.
    tree = ast.parse(files["evaluation/build_query.py"])
    node, = [n for n in tree.body if isinstance(n, ast.Assign)
             and getattr(n.targets[0], "id", None) == "shot_examples"]
    found = {}
    for demo in ast.literal_eval(node.value)[:2]:
        pid, = [p for p, row in data.items() if stem(row) == stem(demo)]
        gold = data[pid]["answer"]
        last = demo["solution"].strip().splitlines()[-1]
        if demo.get("choices"):
            letter = chr(65 + demo["choices"].index(gold))
            require(last.endswith(f"{letter} ({gold})."), pid + " choice")
        else:
            amount = re.search(r"\$(\d+\.\d+)\.$", last)
            require(amount and Decimal(amount[1]) == Decimal(gold), pid + " amount")
        found[pid] = demo
    require(list(found) == ["799", "681"], "unique demonstration IDs")
    return found


def scores(rows, report):
    # Use the run's own saved labels for each task and overlapping skill.
    def rate(group, item):
        flags = [r["true_false"] for r in group]
        require((sum(flags), len(flags)) == (item["correct"], item["total"]), "counts")
        return 100 * sum(flags) / len(flags)

    values = [rate(rows.values(), report["average"])]
    for task in TASKS:
        group = [r for r in rows.values() if r["metadata"]["task"] == task]
        values.append(rate(group, report["task"][task]))
    for skill in SKILLS:
        group = [r for r in rows.values() if skill in r["metadata"]["skills"]]
        values.append(rate(group, report["skills"][skill]))
    return " ".join(f"{x:.1f}" for x in values)


def audit(files, data, demos, model, kind):
    name = path(model, kind, "output")
    rows = json.loads(files[name])
    report = json.loads(files[path(model, kind, "scores")])
    require(rows.keys() == data.keys(), name + " ID set")
    fields = ("pid", "question", "unit", "choices", "answer", "image")
    if kind:
        marker = "\nSolution: " if kind == "solution" else "\nPython code: "
        prefix = "".join(stem(d) + marker + d[kind].strip() + "\n\n"
                         for d in demos.values())
    for pid, row in rows.items():
        label = f"{name} / {pid}"
        require(all(row[k] == data[pid][k] for k in fields), label + " identity")
        require(row["metadata"]["split"] == "testmini", label + " split")
        require(row["true_false"] is (row["prediction"] == data[pid]["answer"]), label + " flag")
        query = row["query"]
        if kind:
            require(query.startswith(prefix + stem(data[pid]) + "\nHint: "), label + " prompt")
            require(query.count("Question: ") == 3, label + " question count")
        else:
            require(query.count("Question: ") == 1, label + " zero-shot")
            if pid in demos:
                require(query.endswith(stem(data[pid])), label + " control target")

    hits = sum(row["true_false"] for row in rows.values())
    keep = [r["true_false"] for p, r in rows.items() if p not in demos]
    after = 100 * sum(keep) / len(keep)
    exact = [(p, len(rows[p]["response"])) for p, d in demos.items()
             if kind and rows[p]["response"] == d[kind].strip()]
    print(name, scores(rows, report))
    if kind:
        print(f"  verified {len(rows)} two-shot prompts, {len(demos)} overlapping targets")
    else:
        print(f"  verified {len(rows)} single-question prompts")
    print("  flags", {p: rows[p]["true_false"] for p in demos}, "exact (pid, chars)", exact)
    if kind == "code":
        # Check the normalization caveat separately. Do not change the stored flags.
        row = rows["799"]
        value = row["extraction"]
        require(row["answer_type"] == "integer" and row["prediction"] is None
                and "." in value and Decimal(value) == Decimal(row["answer"])
                and str(int(float(value))) == row["answer"], name + " / 799 decimal")
        print("  PID 799: null prediction, integral decimal extraction matches key")
    print(f"  {hits}/{len(rows)} -> {sum(keep)}/{len(keep)} = {after:.2f}%")
    return hits, sum(keep)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--fetch", action="store_true", help="read pinned GitHub files over HTTPS")
    source.add_argument("--root", type=Path, help="directory containing data, evaluation and results")
    files = inputs(parser.parse_args().root)
    data = json.loads(files["data/testmini.json"])
    require(len(data) == 1000 and all(p == r["pid"] for p, r in data.items()), "testmini")
    demos = examples(files, data)
    print(REV, "demo IDs in order:", *demos)
    print("Table 2 columns: ALL FQA GPS MWP TQA VQA ALG ARI GEO LOG NUM SCI STA")
    results = {(m, k): audit(files, data, demos, m, k) for m, k in RUNS}
    cot, zero = results["gpt4", "solution"], results["gpt4", None]
    print(f"GPT-4 CoT minus zero-shot: {(cot[0]-zero[0])/10:.2f} pp -> "
          f"{100*(cot[1]-zero[1])/998:.2f} pp")


if __name__ == "__main__":
    main()
