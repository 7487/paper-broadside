#!/usr/bin/env python3
"""Compute the exact combinatorial share of push_into_drawer in CALVIN LH-MTLC.

Reads multistep_sequences.py at pinned mees/calvin commit
fa03f01f19c65920e18cf37398a9ce859274af76 (local path via --seq-py or HTTP),
verifies its SHA-256, and enumerates all valid 5-subtask sequences for each of
the 192 initial states defined in get_sequences(). Pure Python stdlib only.

Usage:
  python3 check_multistep_share.py
  python3 check_multistep_share.py --seq-py /path/to/multistep_sequences.py
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import urllib.request
from copy import deepcopy
from itertools import product

PINNED_COMMIT = "fa03f01f19c65920e18cf37398a9ce859274af76"
PINNED_URL = (
    f"https://raw.githubusercontent.com/mees/calvin/{PINNED_COMMIT}/"
    "calvin_models/calvin_agent/evaluation/multistep_sequences.py"
)
EXPECTED_SHA256 = "fbd08f8501b1c96ce564b085881e31a48396e9ab1aebdda1e75570e3387fad29"


def load_source(local_path: str | None) -> tuple[str, str]:
    if local_path:
        with open(local_path, "rb") as f:
            raw = f.read()
        source = local_path
    else:
        with urllib.request.urlopen(PINNED_URL, timeout=30) as resp:
            raw = resp.read()
        source = PINNED_URL
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(f"SHA-256 mismatch for {source}: got {digest}, expected {EXPECTED_SHA256}")
    return raw.decode("utf-8"), digest


def load_task_defs(src: str) -> dict:
    tree = ast.parse(src)
    ns: dict = {"deepcopy": deepcopy}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("task_categories", "tasks"):
                exec(compile(ast.Module([node], type_ignores=[]), "<multistep>", "exec"), ns)
        elif isinstance(node, ast.FunctionDef) and node.name in (
            "check_condition",
            "update_state",
            "valid_task",
            "check_sequence",
        ):
            exec(compile(ast.Module([node], type_ignores=[]), "<multistep>", "exec"), ns)
    return ns


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seq-py", default=None, help="Local path to multistep_sequences.py")
    parser.add_argument("--json-out", default=None, help="Optional path to save JSON results")
    args = parser.parse_args()

    src, sha256 = load_source(args.seq_py)
    ns = load_task_defs(src)
    tasks = ns["tasks"]
    task_categories = ns["task_categories"]
    valid_task = ns["valid_task"]

    possible_conditions = {
        "led": [0, 1],
        "lightbulb": [0, 1],
        "slider": ["right", "left"],
        "drawer": ["closed", "open"],
        "red_block": ["table", "slider_right", "slider_left"],
        "blue_block": ["table", "slider_right", "slider_left"],
        "pink_block": ["table", "slider_right", "slider_left"],
        "grasped": [0],
    }
    valid_init = (
        lambda vals: vals.count("table") in [1, 2]
        and vals.count("slider_right") < 2
        and vals.count("slider_left") < 2
    )
    initial_states = [
        dict(zip(possible_conditions.keys(), vals))
        for vals in filter(valid_init, product(*possible_conditions.values()))
    ]
    task_names = list(tasks.keys())

    # led/lightbulb values are symmetric under swapping turn_on/turn_off,
    # so sequence counts depend only on slider, drawer, and block placements.
    cache: dict[tuple, tuple[int, int, list[int]]] = {}

    def count_valid(state: dict) -> tuple[int, int, list[int]]:
        key = (
            state["slider"],
            state["drawer"],
            state["red_block"],
            state["blue_block"],
            state["pink_block"],
        )
        if key in cache:
            return cache[key]
        total = 0
        with_pid = 0
        by_pos = [0] * 5

        def dfs(st: dict, used_cats: set[int], depth: int, has_pid: bool, pid_pos: int) -> None:
            nonlocal total, with_pid
            if depth == 5:
                total += 1
                if has_pid:
                    with_pid += 1
                    by_pos[pid_pos] += 1
                return
            for tn in task_names:
                cat = task_categories[tn]
                if cat in used_cats:
                    continue
                nexts = valid_task(st, tasks[tn])
                if len(nexts) == 1:
                    is_pid = tn == "push_into_drawer"
                    dfs(
                        nexts[0],
                        used_cats | {cat},
                        depth + 1,
                        has_pid or is_pid,
                        depth if is_pid else pid_pos,
                    )

        dfs(state, set(), 0, False, -1)
        cache[key] = (total, with_pid, by_pos)
        return cache[key]

    # Mirror np.array_split(range(1000), 192): first 40 states get 6 sequences, rest get 5
    q, r = divmod(1000, len(initial_states))
    split_counts = [q + (1 if i < r else 0) for i in range(len(initial_states))]

    total_seqs = 0
    pid_seqs = 0
    by_pos_total = [0] * 5
    equal_state_expected = 0.0
    split_expected = 0.0

    for st, n_sample in zip(initial_states, split_counts):
        t, w, bp = count_valid(st)
        total_seqs += t
        pid_seqs += w
        for k in range(5):
            by_pos_total[k] += bp[k]
        p = w / t
        equal_state_expected += p
        split_expected += n_sample * p

    report = {
        "calvin_commit": PINNED_COMMIT,
        "multistep_sequences_sha256": sha256,
        "num_tasks": len(task_names),
        "push_into_drawer_category": task_categories["push_into_drawer"],
        "tasks_in_category_9": [k for k, v in task_categories.items() if v == 9],
        "num_initial_states": len(initial_states),
        "total_valid_5step_sequences": total_seqs,
        "valid_5step_sequences_with_push_into_drawer": pid_seqs,
        "push_into_drawer_by_position_unweighted": by_pos_total,
        "unweighted_sequence_share": round(pid_seqs / total_seqs, 6),
        "equal_state_expected_sequence_share": round(equal_state_expected / len(initial_states), 6),
        "array_split_1000_expected_sequences": round(split_expected, 2),
        "array_split_1000_expected_subtask_share": round(split_expected / 5000.0, 6),
        "paper_fig_task_dist_pdf_note": (
            "In arXiv:2112.03227v4 figures/eval_task_distribution.pdf, the horizontal bar for "
            "'Push into drawer' corresponds to 138 occurrences: 2.76% of 5,000 subtasks (138/5,000), "
            "distributed across 138 of 1,000 planned 5-step chains (13.8%, as category 9 contains "
            "only push_into_drawer). Earlier subtask failures terminate chains early, so 138 is "
            "the planned count, not the actual execution or false-positive count."
        ),
    }

    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
            f.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
