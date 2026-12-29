"""Run with Python 3.10+ and a directory of five pinned IFEval files."""
import hashlib
import itertools
import json
from pathlib import Path
import sys
from types import SimpleNamespace

root = Path(sys.argv[1])
def read(name, digest):
    data = (root / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected file version: {name}")
    return data.decode("utf-8")

src = read("instructions.py", "81a1896440b672465bb9c912ea8acdad8390d3b488e48de4e4fa38a1ee43177c")
reg = read("instructions_registry.py", "5e09fc0fd1b030fdbf5b91c1c4550b56515d8b106f1b9058ccc8bf9acb648715")
main = read("evaluation_main.py", "c4dcf96b3bf88035966866b90e3d54ce25c547b074c6c5df54dc5991a850145b")
inputs = read("input_data.jsonl", "86ea91641ee9e6b891330f3f019e82c481abddbdea5945106df1dfe59757fbc2")
archive = read("input_response_data_gpt4_20231107_145030.jsonl", "0cff1d1469b774e80296bee20ca696894df35f3c6d6539f2c886d67c07599dcb")

# Only execute the relevant definitions from the digest-checked source.
def lines(source, first, last):
    return "\n".join(source.splitlines()[first-1:last]) + "\n"

ns = dict(OutputExample=SimpleNamespace)
exec(lines(src,47,48) + lines(src,94,112) + lines(src,329,363), ns)
ns["instructions"] = SimpleNamespace(ConstrainedResponseChecker=ns["ConstrainedResponseChecker"])
exec(lines(reg,27,27) + "mapping = {\n" + lines(reg,56,56) + "}\n", ns)
ns["instructions_registry"] = SimpleNamespace(INSTRUCTION_DICT=ns["mapping"])
exec(lines(main,96,125), ns)
options = ns["_CONSTRAINED_RESPONSE_OPTIONS"]
answers = {r["prompt"]: r["response"] for r in map(json.loads, archive.splitlines())}
rows = [SimpleNamespace(**r) for r in map(json.loads, inputs.splitlines())
        if set(ns["mapping"]).intersection(r["instruction_id_list"])]
print("category size", len(rows))
for row in rows:
    if "exactly one" not in row.prompt:
        continue
    assert row.instruction_id_list == list(ns["mapping"])
    def score(value):
        result = ns["test_instruction_following_strict"](row, {row.prompt: value})
        return result.follow_all_instructions
    original = answers[row.prompt]
    print(row.key, "archive distinct options", sum(o in original for o in options),
          "strict", score(original))
    for k in range(4):
        cases = [" ".join(c) or "Undecided." for c in itertools.combinations(options, k)]
        print(k, "options, strict passes", sum(map(score, cases)), "/", len(cases))
