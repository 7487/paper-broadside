"""Audit BBH Movie Recommendation. Python 3.9+, standard library only.

Run without arguments to read three pinned public files into memory, or pass
a directory with upstream.json, bbh.json and prompt.txt to work offline.
Only aggregate counts and one-based row numbers are printed.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

BBH = "https://raw.githubusercontent.com/suzgunmirac/BIG-Bench-Hard/9ee07bd481feebf959a6b59d61ea57bdcf30964d/"
BIG = "https://raw.githubusercontent.com/google/BIG-bench/092b196c1f8f14a54bbc62f24759d43bde46dd3b/"
SOURCES = {
    "upstream.json": (BIG + "bigbench/benchmark_tasks/movie_recommendation/task.json",
                      "94e9b3bafa38735d5d44bdca5449314cd7241b6ed0bbb83d8d061efb573d2b46"),
    "bbh.json": (BBH + "bbh/movie_recommendation.json",
                 "a8b53a87ee21a865b7248e694f388a9b8f7cf6b839b11d44796a2dd3fc088983"),
    "prompt.txt": (BBH + "cot-prompts/movie_recommendation.txt",
                   "cdf765634713b057091d541b4773dd2c998f81447b0bd8564ae70be4cdf3f5d0"),
}
PREFIX = "Find a movie similar to "


def read(name, directory):
    url, digest = SOURCES[name]
    if directory is None:
        with urlopen(url, timeout=40) as response:
            data = response.read()
    else:
        data = (directory / name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{name}: unexpected SHA-256. Check the source version and line endings.")
    return data.decode("utf-8")


def pieces(line):
    if not line.endswith(":"):
        raise ValueError("Unexpected stem format")
    return tuple(sorted(line[:-1].split(", ")))


def parse_bbh(text):
    question, header, *lines = text.splitlines()
    if not question.startswith(PREFIX) or header != "Options:":
        raise ValueError("Unexpected BBH format")
    options = dict(line.split(" ", 1) for line in lines)
    if len(options) != len(lines):
        raise ValueError("Repeated option key")
    return pieces(question[len(PREFIX):]), options


def pool(rows):
    return {title for row in rows for title in row}


def hits(options, vocabulary):
    return [key for key, text in options.items() if text in vocabulary]


def score(name, matches, targets, show_ids=False):
    if len(matches) != len(targets):
        raise ValueError("Mismatched rows")
    counts = Counter()
    exceptions = []
    for i, (keys, target) in enumerate(zip(matches, targets), 1):
        if not keys:
            counts["none"] += 1
        elif len(keys) > 1:
            counts["multiple"] += 1
        elif keys[0] == target:
            counts["correct"] += 1
        else:
            counts["wrong"] += 1
        if keys != [target]:
            exceptions.append((i, len(keys)))
    print(name, f"{counts['correct']}/{len(targets)}", dict(counts))
    if show_ids:
        print("Exceptions (row, number of hits):", exceptions)


def main(directory):
    upstream = [pieces(r["input"]) for r in json.loads(read("upstream.json", directory))["examples"]]
    test = json.loads(read("bbh.json", directory))["examples"]
    questions = [parse_bbh(r["input"]) for r in test]
    examples = [pieces(line[len("Q: " + PREFIX):])
                for line in read("prompt.txt", directory).splitlines()
                if line.startswith("Q: " + PREFIX)]

    # The test stems are used for exclusion, never as input to hits().
    blocked = {s for s, _ in questions if len(s) == 4}
    usable = [s for s in upstream if len(s) == 4]
    reference = [s for s in usable if s not in blocked]
    vocabulary = pool(reference)
    print("Upstream / four parts / retained / distinct retained / titles:",
          len(upstream), len(usable), len(reference), len(set(reference)), len(vocabulary))
    print("Test / four parts / distinct four-part stems:",
          len(questions), sum(len(s) == 4 for s, _ in questions), len(blocked))
    primary = [hits(options, vocabulary) for _, options in questions]
    strict = [hits(options, pool(r for r in reference if set(r).isdisjoint(stem)))
              for stem, options in questions]
    demo_titles = pool(examples)
    print("Demonstrations / titles:", len(examples), len(demo_titles))
    demo = [hits(options, demo_titles) for _, options in questions]

    # Only now compare with BBH labels. No upstream target_scores are used.
    targets = [r["target"] for r in test]
    score("Fixed vocabulary", primary, targets, show_ids=True)
    score("Disjoint per item", strict, targets)
    score("Demo stems only", demo, targets)
    clean = [i for i, (s, opts) in enumerate(questions) if len(s) == len(opts) == 4]
    score("Four parts and four choices", [primary[i] for i in clean], [targets[i] for i in clean])

    by_role = Counter()
    for i, ((_, options), target) in enumerate(zip(questions, targets), 1):
        if target not in options:
            print("No matching option key at row", i)
            continue
        for key, text in options.items():
            role = "target" if key == target else "distractor"
            by_role[role, text in vocabulary] += 1
    for role in ("target", "distractor"):
        n = by_role[role, True]
        print(f"{role} occurrences in vocabulary: {n}/{n + by_role[role, False]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path)
    main(parser.parse_args().directory)
