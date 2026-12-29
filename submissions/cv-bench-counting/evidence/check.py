# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Audit CV-Bench 2D using public text only. Python 3.9+, standard library."""

import argparse
import ast
import csv
import gzip
import hashlib
import io
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import permutations
from pathlib import Path
from string import ascii_uppercase
from urllib.request import urlopen

HF = "https://huggingface.co/datasets/"
TST = "https://raw.githubusercontent.com/vision-x-nyu/test-set-training/"
FILES = {
    "test_2d.jsonl": (
        HF + "nyu-visionx/CV-Bench/resolve/bc284db50d036958861cb60cdd7b77612052ce0d/test_2d.jsonl",
        "f9c02a098935191cf0e53bfa8fa2458a71828fdc2df63c251516b1e242de3e43"),
    "test_2024.jsonl": (
        HF + "nyu-visionx/CV-Bench/resolve/22409a927ab5cf68e3655023d51694587455fc99/test.jsonl",
        "0c72f08ba8d08132d2a5084719c70ac06e34fd5ef849c4aefcf6c66d5f9f9801"),
    "ade.csv": (
        HF + "SaiCharithaAkula21/benchmark_ade_manual/resolve/7d9cfe48b4f87b85f9e06d12c65b348ba7438bb6/metadata.csv",
        "cdc9e90d9fab4a6762f12cf0c24f86550e649dc154553ca97203c44b52f95635"),
    "coco.csv": (
        HF + "SaiCharithaAkula21/benchmark_coco_filtered/resolve/50e4ed2314141662f5d9dc25c7f3a6c526765f06/metadata.csv",
        "a9a6c1286a2197afbdcf06c1d33180c8cbcd5abeecaf5d025ea7ec7329c73313"),
    "cvb_mc.jsonl.gz": (
        TST + "547a39dd2bb8821a3dc803156f0fbc1552a47bb2/reproduce/data/gpt4o/cvb_mc.jsonl.gz",
        "26bee4a9fefb5a76ade4edefa6bda9e752699cb6359329adde6f0f62f874e749"),
}


def read(name, folder):
    url, digest = FILES[name]
    if folder is None:
        with urlopen(url, timeout=60) as stream:
            data = stream.read()
    else:
        data = (folder / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {name}")
    if name.endswith(".csv"):
        return list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    if name.endswith(".gz"):
        data = gzip.decompress(data)
    return [json.loads(line) for line in data.splitlines()]


def predict(options, fallback):
    """Return a letter. No stem, image, key, task or source is passed."""
    if all(s.isdecimal() for s in options):
        numbers = list(map(int, options))
        return ascii_uppercase[numbers.index(max(numbers) - 2)]
    return fallback


def check_row(row):
    options = row["choices"]
    labels = ascii_uppercase[:len(options)]
    lines = [f"({letter}) {value}" for letter, value in zip(labels, options)]
    if (row["prompt"].splitlines()[1:] != lines or len(set(options)) != len(options)
            or row["answer"] not in [f"({letter})" for letter in labels]):
        raise ValueError("Invalid prompt, repeated option or invalid label")
    if row["task"] == "Count":
        values = sorted(map(int, options))
        if len(values) not in (4, 5, 6) or values[-3] != values[-1] - 2:
            raise ValueError("Check the third-largest equivalence")
    elif row["task"] != "Relation" or len(options) != 2 or any(x.isdecimal() for x in options):
        raise ValueError("Unexpected non-counting item")


def describe(title, rows):
    gold = Counter()
    hits = 0
    for row in rows:
        options, label = row["choices"], row["answer"][1]
        gold[int(options[ascii_uppercase.index(label)])] += 1
        hits += predict(options, "A") == label
    n = len(rows)
    print(f"{title}: {hits}/{n} = {hits/n:.2%}, most frequent gold (value, n): {gold.most_common(1)[0]}")


def audit(rows):
    for row in rows:
        check_row(row)
    counts = [r for r in rows if r["task"] == "Count"]
    describe("Count", counts)
    for k in (4, 5, 6):
        describe(f"{k} options", [r for r in counts if len(r["choices"]) == k])
    uniform = sum(Fraction(1, len(r["choices"])) for r in counts) / len(counts)
    print(f"Count, uniform expected: {float(uniform):.2%}")
    tested = 0
    for row in counts:
        expected = sorted(row["choices"], key=int)[-3]
        for order in permutations(row["choices"]):
            if order[ascii_uppercase.index(predict(order, "A"))] != expected:
                raise ValueError("Reordering changed the selected number")
            tested += 1
    print("Count, item-permutation pairs checked:", tested)

    # A descriptive ceiling for functions of the unordered numeric set only.
    groups = defaultdict(Counter)
    for row in counts:
        nums = list(map(int, row["choices"]))
        groups[tuple(sorted(nums))][nums[ascii_uppercase.index(row["answer"][1])]] += 1
    modes = [freq[key[-3]] == max(freq.values()) for key, freq in groups.items()]
    tied = sum(list(freq.values()).count(max(freq.values())) > 1 for freq in groups.values())
    print(f"Third-largest is modal: {sum(modes)}/{len(groups)} sets, ties: {tied}")
    print("Sum of largest frequencies:", sum(max(freq.values()) for freq in groups.values()))

    scores = Counter()
    uniform_2d = Fraction()
    for source in ("ADE20K", "COCO"):
        part = [r for r in rows if r["source"] == source]
        describe(source + " Count", [r for r in part if r["task"] == "Count"])
        uniform_2d += sum(Fraction(1, len(r["choices"])) for r in part) / (2 * len(part))
        for fallback in "AB":
            hits = sum(predict(r["choices"], fallback) == r["answer"][1] for r in part)
            print(f"{source} 2D, fallback {fallback}: {hits}/{len(part)}")
            scores[fallback] += Fraction(hits, 2 * len(part))
    for fallback in "AB":
        print(f"2D macro, fallback {fallback}: {float(scores[fallback]):.2%}")
    print(f"2D macro, fair coin expected: {float((scores['A'] + scores['B']) / 2):.2%}")
    print(f"2D macro, uniform on all items expected: {float(uniform_2d):.2%}")


def crosscheck(rows, folder):
    old = read("test_2024.jsonl", folder)
    old_2d = [r for r in old if r["type"] == "2D"]
    fields = ("source", "task", "prompt", "choices", "answer")
    if len(old_2d) != len(rows) or any(a[f] != b[f] for a, b in zip(old_2d, rows) for f in fields):
        raise ValueError("2024 release differs")
    print("Matched 2024 release:", len(old_2d))
    for source, filename in (("ADE20K", "ade.csv"), ("COCO", "coco.csv")):
        csv_rows = read(filename, folder)
        original = [(r["prompt"], ast.literal_eval(r["choices"]), r["answer"]) for r in csv_rows]
        current = [(r["prompt"], r["choices"], r["answer"]) for r in rows if r["source"] == source]
        if original != current:
            raise ValueError(f"CSV differs: {source}")
        print(f"Matched {source} CSV:", len(current))

    # Only letter tokens and one non-answer token occur in this pinned archive.
    logs = read("cvb_mc.jsonl.gz", folder)
    if len(logs) != len(old):
        raise ValueError("Blind archive size differs")
    seen = set()
    total = hits = invalid = n = 0
    for r, log in zip(old, logs):
        k = len(r["choices"])
        gold, pred = r["answer"][1], log["prediction"]
        if (r["idx"] != log["id"] or log["id"] in seen or k != log["n_options"]
                or gold != log["ground_truth"] or log["api_error"]):
            raise ValueError("Blind archive alignment failed")
        seen.add(log["id"])
        if pred not in list(ascii_uppercase[:k]) + ["I'm"]:
            raise ValueError("Check response parsing")
        total += pred == gold
        if r["task"] == "Count":
            n += 1
            hits += pred == gold
            invalid += pred == "I'm"
    print(f"Archived blind GPT-4o, all: {total}/{len(logs)} = {total/len(logs):.2%}")
    print(f"Archived blind GPT-4o, Count: {hits}/{n} = {hits/n:.2%}, non-answers: {invalid}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, help="Use local filenames from FILES, no network")
    parser.add_argument("--full", action="store_true", help="Check historical files and blind logs")
    args = parser.parse_args()
    data = read("test_2d.jsonl", args.data_dir)
    audit(data)
    if args.full:
        crosscheck(data, args.data_dir)
