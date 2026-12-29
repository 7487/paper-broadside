"""Find a seed consistent with the four published aggregates. Not an estimate of the authors' seed."""

import random
import string
from pathlib import Path

from langdetect import DetectorFactory
from instruction_following_eval import evaluation_main as ev

DetectorFactory.seed = 0
data = Path(ev.__file__).parent / "data"
items = ev.read_prompt_list(str(data / "input_data.jsonl"))
responses = ev.read_prompt_to_response_dict(
    str(data / "input_response_data_gpt4_20231107_145030.jsonl")
)
special = [x for x in items if x.key in (1122, 1129)]
assert len(special) == 2


# Select a seed giving exactly one strict and zero loose successes on these two items.
def match(seed):
    random.seed(seed)
    hits = []
    for _ in range(2):
        for x in special:
            c = random.choice(list(string.ascii_letters)).lower()
            hits.append(
                responses[x.prompt].lower().count(c)
                >= x.kwargs[x.instruction_id_list.index("keywords:letter_frequency")][
                    "let_frequency"
                ]
            )
    return sum(hits[:2]) == 1 and not any(hits[2:])


seed = next(i for i in range(10000) if match(i))
random.seed(seed)
print("matching seed", seed)
scores = []
for fn in (ev.test_instruction_following_strict, ev.test_instruction_following_loose):
    out = [fn(x, responses) for x in items]
    scores.extend(
        [
            sum(x.follow_all_instructions for x in out),
            sum(sum(x.follow_instruction_list) for x in out),
        ]
    )
print("paper check", scores)
assert scores == [416, 697, 429, 712]
