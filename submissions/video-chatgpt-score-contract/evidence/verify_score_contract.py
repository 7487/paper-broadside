#!/usr/bin/env python3
"""Execute the upstream Video-ChatGPT scoring path without third-party packages.

The witness loads the fixed upstream file from --upstream, verifies its SHA-256,
then runs the real main() with only a standard-library fake for OpenAI and Pool.
No upstream source is copied into this directory.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import io
import json
import runpy
import sys
import tempfile
import types
from pathlib import Path

TARGET = Path("quantitative_evaluation/evaluate_benchmark_1_correctness.py")
EXPECTED_SHA256 = "374052c9c375a1fd158ca101491744cbb4622bdd5855b17809e25333f18a6008"
DISPLAY_TARGET = "<UPSTREAM_ROOT>/" + TARGET.as_posix()


def load_and_check(upstream: Path) -> tuple[Path, str, ast.Module]:
    path = upstream / TARGET
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(
            f"SHA256 mismatch for {DISPLAY_TARGET}: expected {EXPECTED_SHA256}, got {digest}"
        )
    text = data.decode("utf-8")
    return path, text, ast.parse(text, filename=DISPLAY_TARGET)


def find_prompt_example(tree: ast.Module) -> str:
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if "For example, your response should look like this" in node.value:
                marker = "For example, your response should look like this:"
                tail = node.value.split(marker, 1)[1]
                start = tail.find("{")
                end = tail.find("}", start)
                if start >= 0 and end >= 0:
                    return tail[start : end + 1]
                raise AssertionError("prompt example braces not found")
    raise AssertionError("prompt example not found")


def extract_upstream_int(tree: ast.Module):
    """Compile the exact `score = int(score_match)` assignment from upstream."""
    assignment = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            fn = node.value.func
            if (
                isinstance(fn, ast.Name)
                and fn.id == "int"
                and len(node.value.args) == 1
                and isinstance(node.value.args[0], ast.Name)
                and node.value.args[0].id == "score_match"
            ):
                assignment = node
                break
    if assignment is None:
        raise AssertionError("upstream int(score_match) not found")
    fn = ast.FunctionDef(
        name="upstream_score",
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(arg="score_match")],
            kwonlyargs=[],
            kw_defaults=[],
            defaults=[],
        ),
        body=[assignment, ast.Return(value=ast.Name(id="score", ctx=ast.Load()))],
        decorator_list=[],
    )
    module = ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[]))
    namespace: dict[str, object] = {}
    exec(compile(module, DISPLAY_TARGET, "exec"), namespace)
    return namespace["upstream_score"]


class _FakeChatCompletion:
    response = "{'score': 4.8}"

    @classmethod
    def create(cls, **_kwargs):
        return {"choices": [{"message": {"content": cls.response}}]}


class _FakeOpenAI(types.ModuleType):
    def __init__(self):
        super().__init__("openai")
        self.ChatCompletion = _FakeChatCompletion
        self.api_key = None


class _SerialPool:
    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def starmap(self, function, task_args):
        return [function(*args) for args in task_args]


def run_upstream_main(path: Path, score_literal: str) -> tuple[str, list[float]]:
    """Run the real upstream main() against two tiny synthetic records."""
    import multiprocessing.pool as pool_module

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        pred_path = tmp_path / "pred.json"
        out_dir = tmp_path / "out"
        out_json = tmp_path / "combined.json"
        pred_path.write_text(
            json.dumps(
                [
                    {"video_name": "clip-a", "Q": "q1", "A": "a1", "pred": "p1"},
                    {"video_name": "clip-b", "Q": "q2", "A": "a2", "pred": "p2"},
                ]
            ),
            encoding="utf-8",
        )

        old_openai = sys.modules.get("openai")
        old_pool = pool_module.Pool
        old_argv = sys.argv
        _FakeChatCompletion.response = score_literal
        sys.modules["openai"] = _FakeOpenAI()
        pool_module.Pool = _SerialPool
        sys.argv = [
            DISPLAY_TARGET,
            "--pred_path",
            str(pred_path),
            "--output_dir",
            str(out_dir),
            "--output_json",
            str(out_json),
            "--api_key",
            "offline-test-key",
            "--num_tasks",
            "3",
        ]
        capture = io.StringIO()
        try:
            with contextlib.redirect_stdout(capture):
                runpy.run_path(str(path), run_name="__main__")
        finally:
            sys.argv = old_argv
            pool_module.Pool = old_pool
            if old_openai is None:
                sys.modules.pop("openai", None)
            else:
                sys.modules["openai"] = old_openai

        combined = json.loads(out_json.read_text(encoding="utf-8"))
        scores = [float(item[0]["score"]) for item in combined.values()]
        return capture.getvalue(), scores


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True, type=Path)
    args = parser.parse_args()

    path, text, tree = load_and_check(args.upstream)
    prompt_example = find_prompt_example(tree)
    try:
        ast.literal_eval(prompt_example)
    except (SyntaxError, ValueError) as exc:
        prompt_parse = f"ERROR {type(exc).__name__}: {exc}"
    else:
        raise AssertionError("the upstream prompt example unexpectedly parsed")

    valid_response = "{'score': 4.8}"
    parsed = ast.literal_eval(valid_response)
    if parsed != {"score": 4.8}:
        raise AssertionError("valid control response did not parse")

    upstream_score = extract_upstream_int(tree)
    integer_control = upstream_score(4)  # normal integer path
    decimal_counterexample = upstream_score(parsed["score"])
    if integer_control != 4 or decimal_counterexample != 4:
        raise AssertionError("upstream conversion did not match expected behavior")

    run_output, raw_scores = run_upstream_main(path, valid_response)
    if raw_scores != [4.8, 4.8]:
        raise AssertionError(f"upstream did not preserve parsed scores: {raw_scores}")
    expected_average = sum(raw_scores) / len(raw_scores)
    upstream_average = int(raw_scores[0])
    if f"Average score for correctness: {upstream_average}" not in run_output:
        raise AssertionError("full upstream average output not observed")

    print(f"upstream_file={DISPLAY_TARGET}")
    print(f"sha256={EXPECTED_SHA256}")
    print(f"prompt_example={prompt_example}")
    print(f"prompt_example_parse={prompt_parse}")
    print(f"valid_response={valid_response}")
    print(f"literal_eval_score={parsed['score']}")
    print(f"exact_upstream_int(score_match=4)={integer_control}")
    print(f"exact_upstream_int(score_match=4.8)={decimal_counterexample}")
    print("full_pipeline_response_scores=[4.8, 4.8]")
    print("full_pipeline_num_tasks_requested=3 (two records trigger upstream fallback to one task)")
    print(f"expected_average_without_truncation={expected_average:.1f}")
    print(f"upstream_average_output={upstream_average:.1f}")
    print("full_pipeline_stdout=")
    print(run_output.rstrip())
    print("status=PASS")


if __name__ == "__main__":
    main()
