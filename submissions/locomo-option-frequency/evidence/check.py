"""LoCoMo option-frequency check, Python 3.10+ standard library. Local reads only.

python3 -I -B check.py INPUT_DIR [--archives]
File names, source revisions and interpretation are in ../README.md.
No upstream code is imported. All item numbers are one-based within a conversation.
"""
import argparse
import ast
import copy
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

SHA = {
    "gpt_utils.py": "5fc977375878199735acd28fba5ae6f4d657fa0e000c0d2918a90c07b6035793",
    "hf_llm_utils.py": "c996959297c896fe8b87f162773796732241db47b44831b74ddaa45b03e0bf99",
    "honcho_full.json": "303e62b7870e38ee86b9fe66ace33ace531a06282ca2ca45038e21436b868fc0",
    "locomo10.json": "79fa87e90f04081343b8c8debecb80a9a6842b76a7aa537dc9fdf651ea698ff4",
    "lu10.json": "967310e63be7677f562dd01aec9b726338aa598d73fda508846836cdcef0df05",
    "lu2.json": "4bc7146d59028e03850d83ed7c56f8131ef7fef007e5b442a98625cd841889cd",
    "lu3.json": "0d1d2a0f13745a19a8dcc1715206b5d81634442145d51abffc07fa1052b4c959",
    "lu4.json": "df48e361319b17ca2ff581ae34d3d4723e33e317ebad0326ff480b24e2682af1",
}
LETTERS = ("(a)", "(b)")


def read(folder, name):
    raw = (folder / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA[name]:
        raise ValueError(f"Unexpected bytes for {name}. Check the source and line endings.")
    return raw.decode("utf-8")


# Decision rule. Its only inputs are the displayed option strings.
def options(text):
    m = re.search(r"\(a\) (.+?) \(b\) (.+?)\.(?: Select .*)?\s*$", text, re.S)
    return m.groups() if m else ()


def learn(pairs):
    counts = Counter(x for pair in pairs for x in pair)
    top = counts.most_common(2)
    best = top[0][0] if len(top) == 2 and top[0][1] > top[1][1] else None
    return best, counts


def choose(pair, best):
    if best is None or pair.count(best) != 1:
        return None  # Leave the saved prediction untouched.
    return LETTERS[pair.index(best)]


# Fixture and evaluation code. Only these parts see the labels and answer keys.
def template(source):
    nodes = list(ast.walk(ast.parse(source)))
    strings = [e.value for e in nodes if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    suffix, = [s for s in strings if "(a) {} (b) {}" in s]
    temporal, = [s for s in strings if s.startswith(" Use DATE")]
    # Read the option literal in question.format(...) in both ordering branches.
    fixed, = {arg.value for call in nodes if isinstance(call, ast.Call)
              and isinstance(call.func, ast.Attribute) and call.func.attr == "format"
              and isinstance(call.func.value, ast.Name) and call.func.value.id == "question"
              and len(call.args) == 2 for arg in call.args if isinstance(arg, ast.Constant)}
    return suffix, temporal, fixed


def render(q, spec, position):
    suffix, temporal, fixed = spec
    text = q["question"]
    if q["category"] != 5:
        return text + (temporal if q["category"] == 2 else "")
    pair = [str(q["answer"])]
    pair.insert(position, fixed)
    return (text + suffix).format(*pair)


def coded(pair):
    # Equal strings get equal opaque IDs. No lookup of the intended answer.
    return tuple(hashlib.sha256(x.encode()).hexdigest() for x in pair)


def binary(text):
    # Archive check only. The primary test never uses substring scoring.
    return int("not mentioned" in text.lower() or "no information available" in text.lower())


def check(data, spec, show):
    # One occurrence per question for learning. Swapping a pair leaves counts unchanged.
    groups = {sid: [options(render(q, spec, j % 2)) for j, q in enumerate(qs)]
              for sid, qs in data.items()}
    decisions = {}
    strict = masked = off = first = opposite = uniform = raw = 0
    if show:
        print("held_out  top  next  cat5  other  strict_both_orders  other_triggered")
    for sid, qs in data.items():
        train = [pair for s, pairs in groups.items() if s != sid for pair in pairs]
        best, counts = learn(train)
        anonymous, _ = learn(map(coded, train))
        assert best is not None and anonymous is not None
        # Give every appearance a distinct ID. Now all frequencies tie.
        unique = [(2*i, 2*i+1) for i, pair in enumerate(train) if pair]
        no_repeat, _ = learn(unique)
        assert no_repeat is None
        top, second = [n for _, n in counts.most_common(2)]
        hits = mistakes = 0
        for j, q in enumerate(qs, 1):
            raw += int(choose(options(q["question"]), best) is not None)
            outputs = []
            for pos in (0, 1):
                pair = options(render(q, spec, pos))
                letter = choose(pair, best)
                hidden = choose(coded(pair), anonymous)
                if q["category"] == 5:
                    hits += int(letter == LETTERS[pos])
                    masked += int(hidden == LETTERS[pos])
                    first += int(LETTERS[0] == LETTERS[pos])
                    opposite += binary(pair[1 - pos])
                else:
                    mistakes += int(letter is not None or hidden is not None)
                    # Synthetic failure control: add a known answer and the same foil.
                    fake = dict(q, category=5)
                    alt = options(render(fake, spec, pos))
                    uniform += int(choose(alt, best) == LETTERS[pos])
                outputs.append(None if letter is None else pair[LETTERS.index(letter)])
            assert outputs[0] == outputs[1]
            decisions[sid, j] = outputs[0]
        n = sum(q["category"] == 5 for q in qs)
        if show:
            print(f"{sid:<9} {top:3d}  {second:4d}  {n:4d}  {len(qs)-n:5d}  {hits:18d}  {mistakes:15d}")
        if sid == "conv-30" and show:
            print("  held-out item 96: counts for fixed and alternative =",
                  counts[spec[2]], counts[qs[95]["answer"]])
        assert hits == 2*n and mistakes == 0
        strict += hits
        off += mistakes
    chosen = sum(x is not None for x in decisions.values())
    assert len(decisions) == 1986 and chosen == 446
    assert strict == masked == 892 and off == raw == 0
    assert first == 446 and opposite == 4 and uniform == 3080
    print(f"Selected={chosen}/446  other triggers={off}/1540  strict={strict}/892  coded={masked}/892")
    print("Distinct ID per appearance: no frequency winner in any fold.")
    print(f"Always A={first}/892  raw-stem triggers={raw}/1986  opposite passes phrase check={opposite}/892")
    print(f"Synthetic same-format control: refusal chosen on ordinary questions={uniform}/3080")
    assert decisions["conv-30", 62] is None and decisions["conv-30", 96] == spec[2]
    return decisions


def normalize(raw, prefer_alternative):
    data = copy.deepcopy(raw)
    for d in data:
        for q in d["qa"]:
            if q["category"] == 5:
                alternative = q.pop("adversarial_answer")
                if prefer_alternative or "answer" not in q:
                    q["answer"] = alternative
    return data


def archived(folder, filled, decisions):
    # Preserve stored F1 on other items. Recheck category 5 from the saved predictions.
    assert json.loads(read(folder, "lu10.json")) == filled
    ref = {d["sample_id"]: d["qa"] for d in filled}
    print("\nCounterfactual, holding other saved responses and scores fixed (0-100)")
    print("file                n    hits5   before    after    delta  other_changed")
    for file in ("lu2.json", "lu3.json", "lu4.json", "honcho_full.json"):
        key = "honcho" if file.startswith("honcho") else "gpt-3.5-turbo-4k"
        records = json.loads(read(folder, file))
        expected = set(ref) if key == "honcho" else {"conv-26", "conv-30", "conv-41"}
        assert len(records) == len(expected) and {d["sample_id"] for d in records} == expected
        before, after = [], []
        n5 = hits = changed = 0
        for d in records:
            sid = d["sample_id"]
            for j, (q, a) in enumerate(zip(ref[sid], d["qa"], strict=True), 1):
                assert all(a[k] == v for k, v in q.items()), (file, sid, j)
                pred, value = a[key+"_prediction"], a[key+"_f1"]
                assert isinstance(pred, str) and 0 <= value <= 1
                before.append(value)
                chosen = decisions[sid, j]
                if q["category"] == 5:
                    assert value == binary(pred) and binary(chosen) == 1
                    n5 += 1
                    hits += int(value)
                    after.append(binary(chosen))
                else:
                    changed += int(chosen is not None)
                    assert chosen is None
                    after.append(value)
        if key == "honcho":
            sample, = (d for d in records if d["sample_id"] == "conv-30")
            a, b = (sample["qa"][j-1] for j in (62, 96))
            assert a["honcho_prediction"].lower() == a["answer"]
            assert binary(b["honcho_prediction"]) == 1
            assert a["honcho_f1"] == b["honcho_f1"] == 1
        n = len(before)
        b, t = (100 * math.fsum(x) / n for x in (before, after))
        assert math.isclose(t-b, 100 * (n5-hits) / n)
        print(f"{file:<17} {n:4d}  {hits:3d}/{n5}  {b:7.3f}  {t:7.3f}  {t-b:7.3f}  {changed:13d}")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--archives", action="store_true")
    args = parser.parse_args()
    raw = json.loads(read(args.folder, "locomo10.json"))
    rows = [q for d in raw for q in d["qa"]]
    assert Counter(q["category"] for q in rows) == {1: 282, 2: 321, 3: 96, 4: 841, 5: 446}
    assert len(raw) == len({d["sample_id"] for d in raw}) == 10
    assert sum("answer" not in q for q in rows) == 444
    print("10 conversations, 1986 questions. Missing answer: 444. Dual fields: 2.")
    case, = (d for d in raw if d["sample_id"] == "conv-30")
    left, right = (case["qa"][i-1] for i in (62, 96))
    assert left["question"] == right["question"]
    assert left["evidence"] == right["evidence"] == ["D9:10"]
    assert (left["category"], right["category"]) == (4, 5)
    assert left["answer"] == right["adversarial_answer"]
    print("conv-30 #62 and #96: identical stem, same D9:10, categories 4 and 5.")
    primary = normalize(raw, False)
    for source in ("hf_llm_utils.py", "gpt_utils.py"):
        spec = template(read(args.folder, source))
        for mode, data in (("fill_missing", primary), ("prefer_alternative", normalize(raw, True))):
            print(f"\n{source} | {mode}")
            result = check({d["sample_id"]: d["qa"] for d in data}, spec, mode == "fill_missing")
            if args.archives and source == "gpt_utils.py" and mode == "fill_missing":
                archived(args.folder, data, result)


if __name__ == "__main__":
    main()
