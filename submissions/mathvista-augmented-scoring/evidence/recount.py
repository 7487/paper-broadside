"""Offline MathVista Table 2 audit using Git and the Python standard library."""

import ast
import json
import re
import subprocess
import sys
from collections import Counter

PAPER = "827910f3cad39653816236d6ff60dee29b8a2138"
EXPANDED = "5f6b4deca69ecd1b8a1a4f338cee085e50524e4b"
MODELS = [
    ("Claude-2 CoT", "claude", "solution"),
    ("ChatGPT CoT", "chatgpt", "solution"),
    ("GPT-4 CoT", "gpt4", "solution"),
    ("ChatGPT PoT", "chatgpt", "code"),
    ("GPT-4 PoT", "gpt4", "code"),
]


def blob(repo, revision, name):
    return subprocess.check_output(["git", "-C", repo, "cat-file", "blob", revision + ":" + name])


def read_pattern(repo):
    # Read the pinned regular expression as a string. Never import the scorer.
    tree = ast.parse(blob(repo, EXPANDED, "evaluation/calculate_score.py"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "NON_ANSWER_PATTERN":
            return re.compile(ast.literal_eval(node.value.args[0]), re.IGNORECASE)
    raise ValueError("Missing non-answer pattern")


def edits(a, b):
    costs = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, costs = costs, [i]
        for j, y in enumerate(b, 1):
            costs.append(min(prev[j] + 1, costs[j - 1] + 1, prev[j - 1] + (x != y)))
    return costs[-1]


def multiple_choice(extraction, choices, pattern):
    # Three rules: closest choice, reject blanks, reject broader non-answers.
    text = str(extraction).strip()
    label = re.search(r"\(([a-zA-Z])\)", text)
    key = label[1].upper() if label else text
    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(choices)])
    if key in letters:
        pick = choices[letters.index(key)]
    else:
        pick = min(choices, key=lambda option: edits(key, option))
    value = text.strip('."\'').strip()
    literal = any(c.strip().lower() == value.lower() for c in choices)
    rejected = not value or (not literal and pattern.search(value))
    invalid = len(key) == 1 and key.isalpha() and key.upper() not in letters and key not in choices
    return pick, pick if text else None, None if rejected or invalid else pick


def free_form(value, item, require_whole):
    kind = item["answer_type"]
    try:
        if kind == "integer":
            number = float(value)
            if require_whole and not number.is_integer():
                return None
            return str(int(number))
        if kind == "float":
            return str(round(float(value), int(item["precision"])))
        if kind == "list":
            return str(value)
    except (TypeError, ValueError, OverflowError):
        return None
    raise ValueError("Unexpected answer type")


def recount(data, truth, pattern):
    if set(data) != set(truth) or len(data) != 1000:
        raise ValueError("Different test sets")
    totals = [[0] * 3 for _ in range(3)]
    checks = Counter()
    for qid, row in data.items():
        item = truth[qid]
        fields = ("question", "question_type", "choices", "answer", "answer_type", "precision")
        if any(item[k] != row[k] for k in fields):
            raise ValueError("Test item mismatch")
        saved, gold, x = row["prediction"], item["answer"], row["extraction"]
        if (saved == gold) != row["true_false"] or gold is None:
            raise ValueError("Stored correctness mismatch")
        if item["question_type"] == "multi_choice":
            checks["mc"] += 1
            choices = item["choices"]
            scores = multiple_choice(x, choices, pattern)
            if scores[0] != saved or (x == "") != (str(x).strip() == ""):
                raise ValueError("Choice replay mismatch or whitespace-only extraction")
            if x == "":
                if saved != min(choices, key=len):
                    raise ValueError("Not the first shortest choice")
                checks["empty"] += 1
                checks["credited"] += saved == gold
                checks["nonempty_response"] += bool(row["response"])
                if row.get("execution") == "":
                    checks["both_empty"] += 1
                    checks["both_credited"] += saved == gold
                else:
                    checks["execution_matches_gold"] += row.get("execution") == gold
            for counts in totals:
                for j, answer in enumerate(scores):
                    counts[j] += answer == gold
        else:
            before = free_form(x, item, False)
            after = free_form(x, item, True)
            # Compatibility test only. This does not identify the historical code.
            if item["answer_type"] == "integer":
                checks["integers"] += 1
                try:
                    direct = str(int(x))
                except (TypeError, ValueError, OverflowError):
                    direct = None
                if saved != direct:
                    raise ValueError("Direct integer conversion disagrees with archive")
            if before != saved:
                if item["answer_type"] != "integer" or saved is not None:
                    raise ValueError("Unexpected discrepancy outside integer items")
                checks["integer_diff"] += 1
                checks["integer_gained"] += before == gold
                checks["gained_whole_value"] += after == gold
            for counts, answer in zip(totals, (saved, before, after)):
                for j in range(3):
                    counts[j] += answer == gold
    return totals, checks


def main(repo):
    truth = json.loads(blob(repo, PAPER, "data/testmini.json"))
    pattern = read_pattern(repo)
    print("Correct / 1000. Within each group: default | blank rejected | wider rejection")
    print("Model           Stored free-form    Truncate integer    Whole integer only")
    details = []
    rows = {}
    for label, model, mode in MODELS:
        name = f"results/{model}/output_{model}_2shot_{mode}_use_caption_ocr.json"
        data = json.loads(blob(repo, PAPER, name))
        totals, checks = recount(data, truth, pattern)
        rows[label] = totals
        print(f"{label:14}", "     ".join(" | ".join(map(str, t)) for t in totals))
        details.append((label, checks))
    print("\nMC = multiple choice. Integer differences compare truncation against the archive.")
    for label, checks in details:
        print(label, dict(checks))
    print("Combined:", dict(sum((v for _, v in details), Counter())))
    print("\nHighest counts with the option off / on, and GPT-4 PoT with the option on")
    for version, group, flag in [("c8221f0", 1, 1), ("5f6b4de", 1, 2), ("b531183", 2, 2)]:
        winners = []
        for col in (0, flag):
            scores = {label: t[group][col] for label, t in rows.items()}
            best = max(scores.values())
            winners.append({label: n for label, n in scores.items() if n == best})
        print(version, *winners, rows["GPT-4 PoT"][group][flag])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python recount.py PATH_TO_MATHVISTA_GIT_CLONE")
    main(sys.argv[1])
