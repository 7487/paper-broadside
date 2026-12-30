#!/usr/bin/env python3
"""Re-run the fixed MultiMedEval VQA evaluator on small standard-library cases.

The upstream file is parsed at runtime.  Only the VQA.evaluate method is
compiled, so this evidence does not redistribute third-party source.  The
small harness supplies the method's two collaborators (clean_str and BLEU)
and a minimal Benchmark-like object.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import pathlib
import sys
from dataclasses import dataclass
from typing import Any


EXPECTED_SHA256 = "730d31bf36e592cee7783804491f081df3718eacc357b890a8c3402e92575ab5"
UPSTREAM_COMMIT = "d9ac283f5ad989d4f78b709f7076f432de4aa69e"
UPSTREAM_RELATIVE_FILE = "multimedeval/task_families.py"
UPSTREAM_URL = (
    "https://github.com/corentin-ryr/MultiMedEval/blob/"
    f"{UPSTREAM_COMMIT}/{UPSTREAM_RELATIVE_FILE}"
)


def clean_str(value: str) -> str:
    """A minimal equivalent for the no-punctuation test strings below."""

    return " ".join(value.lower().split())


class FakeBleuValue:
    def item(self) -> float:
        return 0.0


class FakeBleu:
    def __call__(self, _prediction: Any, _reference: Any) -> FakeBleuValue:
        return FakeBleuValue()


class FakeEvaluationOutput:
    def __init__(self, *, answer_log: Any, metrics: dict[str, float]) -> None:
        self.answer_log = answer_log
        self.metrics = metrics


@dataclass
class Answer:
    text: str


class Harness:
    def __init__(self, answer: str, gold: str) -> None:
        self.bleu = FakeBleu()
        self._sample = {"answer": gold}
        self._answer = answer

    def __getitem__(self, index: int) -> dict[str, dict[str, str]]:
        if index != 0:
            raise IndexError(index)
        return {"sample": self._sample}

    def get_correct_answer(self, sample: dict[str, str], full_text: bool = False) -> str:
        del full_text
        return sample["answer"]

    def _preprocess(self, text: str) -> set[str]:
        tokens = set(text.split())
        tokens.discard("")
        return tokens


def load_upstream_evaluator(path: pathlib.Path):
    raw = path.read_bytes()
    observed = hashlib.sha256(raw).hexdigest()
    if observed != EXPECTED_SHA256:
        raise SystemExit(
            "SHA-256 mismatch for upstream file "
            f"{path.name}: expected {EXPECTED_SHA256}, observed {observed}"
        )

    tree = ast.parse(raw.decode("utf-8"), filename=path.name)
    method = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "VQA":
            for child in node.body:
                if isinstance(child, ast.FunctionDef) and child.name == "evaluate":
                    method = child
                    break
    if method is None:
        raise SystemExit("Could not find VQA.evaluate in the fixed upstream file")

    module = ast.Module(body=[method], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {
        "clean_str": clean_str,
        "EvaluationOutput": FakeEvaluationOutput,
    }
    exec(compile(module, path.name, "exec"), namespace)  # noqa: S102
    return namespace["evaluate"], observed


def paper_closed_correct(gold: str, prediction: str) -> bool | None:
    """Independent reading of the paper's stated VQA threshold rule."""

    gold_tokens = set(clean_str(gold).split())
    predicted_tokens = set(clean_str(prediction).split())
    if clean_str(gold) not in {"yes", "no"}:
        return None
    recall = len(gold_tokens & predicted_tokens) / len(gold_tokens)
    return recall >= 0.5


def paper_open_correct(gold: str, prediction: str) -> bool | None:
    gold_tokens = set(clean_str(gold).split())
    predicted_tokens = set(clean_str(prediction).split())
    if clean_str(gold) in {"yes", "no"}:
        return None
    recall = len(gold_tokens & predicted_tokens) / len(gold_tokens) if gold_tokens else 0.0
    return recall >= 0.75


CASES = [
    {
        "id": "minimal_counterexample_no_vs_not",
        "gold": "no",
        "prediction": "not",
        "kind": "closed",
        "expected_difference": True,
    },
    {
        "id": "normal_no_control",
        "gold": "no",
        "prediction": "no",
        "kind": "closed",
        "expected_difference": False,
    },
    {
        "id": "normal_yes_control",
        "gold": "yes",
        "prediction": "yes",
        "kind": "closed",
        "expected_difference": False,
    },
    {
        "id": "wrong_yes_for_no",
        "gold": "no",
        "prediction": "yes",
        "kind": "closed",
        "expected_difference": False,
    },
    {
        "id": "empty_prediction_boundary",
        "gold": "no",
        "prediction": "",
        "kind": "closed",
        "expected_difference": False,
    },
    {
        "id": "open_exact_three_of_four_threshold",
        "gold": "red blood cell nucleus",
        "prediction": "red blood cell",
        "kind": "open",
        "expected_difference": False,
    },
    {
        "id": "open_below_threshold",
        "gold": "red blood cell nucleus",
        "prediction": "red blood",
        "kind": "open",
        "expected_difference": False,
    },
    {
        "id": "closed_skip_open_metric",
        "gold": "red blood cell nucleus membrane",
        "prediction": "red blood cell nucleus membrane",
        "kind": "open",
        "expected_difference": False,
    },
]


def run_case(evaluate, case: dict[str, Any]) -> dict[str, Any]:
    harness = Harness(case["prediction"], case["gold"])
    output = evaluate(harness, [{"answer": Answer(case["prediction"]), "idx": 0}])
    metrics = output.metrics
    if case["kind"] == "closed":
        upstream_correct = bool(metrics["closedQuestionsAccuracy"] == 1.0)
        reference_correct = bool(paper_closed_correct(case["gold"], case["prediction"]))
    else:
        upstream_correct = bool(metrics["openQuestionsAccuracy"] == 1.0)
        reference_correct = bool(paper_open_correct(case["gold"], case["prediction"]))
    return {
        **case,
        "upstream_metrics": metrics,
        "upstream_correct": upstream_correct,
        "paper_rule_correct": reference_correct,
        "difference": upstream_correct != reference_correct,
        "upstream_answer_log_tail": json_safe(output.answer_log[-1]),
    }


def json_safe(value: Any) -> Any:
    if isinstance(value, set):
        return sorted(value)
    if isinstance(value, tuple):
        return [json_safe(item) for item in value]
    if isinstance(value, list):
        return [json_safe(item) for item in value]
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True, type=pathlib.Path)
    args = parser.parse_args()
    evaluate, observed_sha = load_upstream_evaluator(args.upstream)
    results = [run_case(evaluate, case) for case in CASES]
    counterexamples = [item for item in results if item["difference"]]
    if len(counterexamples) != 1 or counterexamples[0]["id"] != "minimal_counterexample_no_vs_not":
        raise SystemExit("Unexpected counterexample or boundary result")
    if not all(item["difference"] == item["expected_difference"] for item in results):
        raise SystemExit("A normal control or boundary case did not match its expectation")

    payload = {
        "upstream_commit": UPSTREAM_COMMIT,
        "upstream_url": UPSTREAM_URL,
        "upstream_file": UPSTREAM_RELATIVE_FILE,
        "upstream_sha256": observed_sha,
        "execution": "AST-extracted fixed VQA.evaluate with stdlib-only harness",
        "paper_rule": "closed recall >= 0.5; open recall >= 0.75",
        "cases": results,
        "summary": {
            "case_count": len(results),
            "counterexample_count": len(counterexamples),
            "counterexample": counterexamples[0]["id"],
            "all_controls_and_boundaries_passed": True,
        },
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
