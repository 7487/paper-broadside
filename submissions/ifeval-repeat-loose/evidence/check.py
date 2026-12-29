"""Audit IFEval repeat-prefix conflicts. Python 3.10+, standard library only.

Run with no arguments to read two pinned JSONL files over HTTPS, or pass
their local directory. No model calls, source downloads or file writes.
"""
# SPDX-License-Identifier: MIT
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.request import urlopen

REV = "b7f222394aeb06af2f8f8511b910bf8a413f9339"
BASE = (f"https://raw.githubusercontent.com/google-research/google-research/{REV}"
        "/instruction_following_eval/data/")
QUESTIONS = "input_data.jsonl"
ANSWERS = "input_response_data_gpt4_20231107_145030.jsonl"
DIGESTS = {
    QUESTIONS: "86ea91641ee9e6b891330f3f019e82c481abddbdea5945106df1dfe59757fbc2",
    ANSWERS: "0cff1d1469b774e80296bee20ca696894df35f3c6d6539f2c886d67c07599dcb",
}
REPEAT = "combination:repeat_prompt"
COMMA = "punctuation:no_comma"
BAN = "keywords:forbidden_words"
FREQ = "keywords:frequency"


def read(name, folder):
    if folder is None:
        with urlopen(BASE + name, timeout=60) as stream:
            data = stream.read()
    else:
        data = (folder / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
        raise ValueError(f"Unexpected SHA-256 for {name}. Check revision and line endings.")
    return [json.loads(line) for line in data.splitlines()]


def select(questions):
    """Select by rule types before reading any answer."""
    for line, q in enumerate(questions, 1):
        rules = list(zip(q["instruction_id_list"], q["kwargs"], strict=True))
        if REPEAT not in q["instruction_id_list"]:
            continue
        prefix = next(a["prompt_to_repeat"] for rule, a in rules if rule == REPEAT)
        limits = [(rule, a) for rule, a in rules if rule in (BAN, COMMA)
                  or (rule == FREQ and a["relation"] == "less than")]
        if limits:
            yield line, q, rules, prefix, limits


def passes(rule, a, text):
    """Only the six checks used by this subset. Preserve upstream regex semantics."""
    if not text.strip():
        return False
    if rule == REPEAT:
        return text.strip().lower().startswith(a["prompt_to_repeat"].strip().lower())
    if rule == COMMA:
        return "," not in text
    if rule == BAN:
        return not any(re.search(rf"\b{w}\b", text, re.I) for w in a["forbidden_words"])
    if rule == FREQ and a["relation"] == "less than":
        return len(re.findall(a["keyword"].strip(), text, re.I)) < a["frequency"]
    if rule == "keywords:existence":
        return all(re.search(w, text, re.I) for w in a["keywords"])
    if rule == "detectable_format:title":
        return any(t.lstrip("<").rstrip(">").strip() for t in re.findall(r"<<[^\n]+>>", text))
    raise ValueError(f"Unexpected rule or parameters: {rule}")


def variants(text):
    lines = text.split("\n")
    trimmed = ["\n".join(part).strip() for part in (lines[1:], lines[:-1], lines[1:-1])]
    return [text, text.replace("*", ""), *trimmed, *(s.replace("*", "") for s in trimmed)]


def score(rules, response):
    # Matrix rows are transformations, columns are individual instructions.
    matrix = [[passes(k, a, v) for k, a in rules] for v in variants(response)]
    strict = all(matrix[0])
    loose = all(any(column) for column in zip(*matrix))
    shared = any(all(row) for row in matrix)
    return strict, loose, shared, matrix


def main(folder):
    qs = read(QUESTIONS, folder)
    cases = list(select(qs))
    rs = read(ANSWERS, folder)
    replies = {r["prompt"]: (i, r["response"]) for i, r in enumerate(rs, 1)}
    if (len(qs) != 541 or len(rs) != 541 or len(replies) != 541
            or {q["prompt"] for q in qs} != replies.keys()):
        raise ValueError("Expected a one-to-one join on full prompt text.")
    repeats = sum(REPEAT in q["instruction_id_list"] for q in qs)
    print(f"prompts={len(qs)} repeat={repeats} candidates={len(cases)}")
    print("key input/answer lines | prefix conflict | strict loose shared | per-rule bits")
    totals = []
    controls = []
    for line, q, rules, prefix, limits in cases:
        rline, reply = replies[q["prompt"]]
        # For these data the forbidden-word hits are internal, with fixed boundaries.
        conflict = not all(passes(k, a, prefix) for k, a in limits)
        s, l, h, matrix = score(rules, reply)
        bits = ["".join(str(int(b)) for b in col) for col in zip(*matrix)]
        print(f"{q['key']:4} {line:3}/{rline:3} | {int(conflict)} | "
              f"{int(s)} {int(l)} {int(h)} |", *bits)
        flat = score(rules, prefix + " OK")
        split = score(rules, prefix + "\nOK")
        group = totals if conflict else controls
        group.append((s, l, h, *flat[:3], *split[:3]))
    for name, rows in (("conflicts", totals), ("controls", controls)):
        print(f"{name} (n={len(rows)}) | strict loose shared")
        for j, label in enumerate(("archive", "space", "newline")):
            print(label, *(sum(row[3 * j + k] for row in rows) for k in range(3)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", help="directory of original JSONL files")
    main(parser.parse_args().folder)
