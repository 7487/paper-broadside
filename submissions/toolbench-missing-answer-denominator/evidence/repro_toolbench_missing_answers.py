#!/usr/bin/env python3
"""Execute selected loops from the pinned ToolBench files through AST, without copying source."""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory

PINNED_COMMIT = "d56fdd89faf8c91fa135090b212bb9057ee5cfc2"
EXPECTED = {
    "eval_pass_rate.py": "9ed6f98720af08ae4951a73cbdb4bae837b615aba78db80c3e3eb3baa0c49d73",
    "convert_to_answer_format.py": "fcdd4ccdebe81ef54bbc9326950d84fdc34b84f28a8c4364928d5a6f2551a91f",
}


def read_tree(path: Path, name: str) -> ast.Module:
    raw = path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    expected = EXPECTED[name]
    if actual != expected:
        raise SystemExit(f"SHA-256 mismatch for {name}: {actual} != {expected}")
    print(f"SHA-256 {name} {actual} OK")
    return ast.parse(raw.decode("utf-8"), filename=str(path))


def main_block(tree: ast.Module) -> ast.If:
    for node in tree.body:
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            left = node.test.left
            if isinstance(left, ast.Name) and left.id == "__name__":
                return node
    raise AssertionError("__main__ block not found")


def first_node(root: ast.AST, kind: type[ast.AST], lineno: int) -> ast.AST:
    for node in ast.walk(root):
        if isinstance(node, kind) and getattr(node, "lineno", None) == lineno:
            return node
    raise AssertionError(f"{kind.__name__} at line {lineno} not found")


def execute_converter_files(tree: ast.Module, filenames: list[str]) -> list[str]:
    loop = first_node(main_block(tree), ast.For, 183)
    with TemporaryDirectory() as td:
        directory = Path(td)
        for filename in filenames:
            (directory / filename).write_text(
                json.dumps({"answer_generation": {"valid_data": False}}), encoding="utf-8"
            )
        env = {
            "os": os,
            "json": json,
            "answer_dir": str(directory),
            "method": "CoT",
            "answer_dict": {},
            "process_invalid_data": lambda method, data: {"method": method},
            "process_valid_data": lambda method, data: {"method": method},
        }
        module = ast.Module(body=[copy.deepcopy(loop)], type_ignores=[])
        ast.fix_missing_locations(module)
        exec(compile(module, "<upstream converter loop>", "exec"), env)
        ids = sorted(env["answer_dict"])
        print(f"converter answer ids {ids}")
        return ids


def execute_converter_loop(tree: ast.Module) -> list[str]:
    return execute_converter_files(tree, [f"{i}_CoT.json" for i in range(5)])


class RecordingPool:
    def __init__(self) -> None:
        self.submitted: list[str] = []

    def submit(self, fn, query_id, example):
        self.submitted.append(str(query_id))
        return (query_id, example)


def execute_eval_filter(tree: ast.Module, answered_ids: list[str], test_ids: list[str], existed_ids: list[str] | None = None) -> list[str]:
    loop = first_node(main_block(tree), ast.For, 130)
    pool = RecordingPool()
    env = {
        "test_ids": test_ids,
        "reference_examples": {qid: {"query": qid} for qid in answered_ids},
        "existed_ids": existed_ids or [],
        "args": SimpleNamespace(evaluate_times=1),
        "pool": pool,
        "future": [],
        "compute_pass_rate": lambda query_id, example: None,
    }
    module = ast.Module(body=[copy.deepcopy(loop)], type_ignores=[])
    ast.fix_missing_locations(module)
    exec(compile(module, "<upstream evaluator loop>", "exec"), env)
    print(f"evaluator scheduled ids {pool.submitted}")
    return pool.submitted


def execute_upstream_summary(tree: ast.Module, label_cnt: dict, test_set: str) -> float:
    root = main_block(tree)
    assign = first_node(root, ast.Assign, 171)
    loop = first_node(root, ast.For, 172)
    divide = first_node(root, ast.AugAssign, 175)
    emit = first_node(root, ast.Expr, 176)
    fn = ast.FunctionDef(
        name="upstream_summary",
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(arg="label_cnt"), ast.arg(arg="test_set"), ast.arg(arg="reference_model")],
            kwonlyargs=[], kw_defaults=[], defaults=[]
        ),
        body=[copy.deepcopy(assign), copy.deepcopy(loop), copy.deepcopy(divide), copy.deepcopy(emit),
              ast.Return(value=ast.Name(id="pass_rate", ctx=ast.Load()))],
        decorator_list=[], returns=None,
    )
    module = ast.Module(body=[fn], type_ignores=[])
    ast.fix_missing_locations(module)
    env = {}
    exec(compile(module, "<upstream pass-rate summary>", "exec"), env)
    return float(env["upstream_summary"](label_cnt, test_set, "synthetic"))


def run(upstream: Path) -> None:
    eval_path = upstream / "toolbench" / "tooleval" / "eval_pass_rate.py"
    convert_path = upstream / "toolbench" / "tooleval" / "convert_to_answer_format.py"
    eval_tree = read_tree(eval_path, "eval_pass_rate.py")
    convert_tree = read_tree(convert_path, "convert_to_answer_format.py")

    test_ids = [str(i) for i in range(10)]
    answered = execute_converter_loop(convert_tree)
    scheduled = execute_eval_filter(eval_tree, answered, test_ids)
    no_match = execute_converter_files(convert_tree, ["0_other.json", "1_CoT.txt", "note.txt"])
    if no_match != []:
        raise AssertionError(no_match)
    print("converter no-match ids []")
    no_answer_scheduled = execute_eval_filter(eval_tree, [], test_ids)
    if no_answer_scheduled != []:
        raise AssertionError(no_answer_scheduled)
    print("evaluator no-answer scheduled ids []")
    resumed = execute_eval_filter(eval_tree, ["0"], ["0"], existed_ids=["0"])
    if resumed != []:
        raise AssertionError(resumed)
    print("evaluator resumed-existing scheduled ids []")
    if scheduled != answered:
        raise AssertionError((scheduled, answered))

    labels = {
        qid: {"passed": 1, "failed": 0}
        for qid in answered
    }
    observed = execute_upstream_summary(eval_tree, labels, "synthetic")
    expected = len(answered) / len(test_ids)
    print(f"partial-answer case test_ids={len(test_ids)} answered={len(answered)}")
    print(f"upstream printed pass rate {observed:.6f}")
    print(f"full-test-set rate with missing answers failed {expected:.6f}")
    if observed != 1.0 or expected != 0.5:
        raise AssertionError((observed, expected))
    try:
        execute_upstream_summary(eval_tree, {}, "empty")
    except ZeroDivisionError:
        print("empty-label boundary raises ZeroDivisionError")
    else:
        raise AssertionError("empty label set did not raise")

    controls = []
    for n, passed in ((1, 1), (1, 0), (10, 10)):
        control_labels = {
            str(i): {"passed": int(i < passed), "failed": int(i >= passed)}
            for i in range(n)
        }
        got = execute_upstream_summary(eval_tree, control_labels, "control")
        want = passed / n
        controls.append({"answered": n, "passed": passed, "upstream": got, "expected": want})
        if got != want:
            raise AssertionError((control_labels, got, want))
    print("controls", json.dumps(controls, separators=(",", ":")))
    print("RESULT PASS: missing answer is excluded from both numerator and denominator")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True, help="<UPSTREAM_ROOT> checkout of ToolBench")
    args = parser.parse_args()
    run(Path(args.upstream))
