#!/usr/bin/env python3
"""Execute the fixed upstream qlearning_dataset function with stdlib-only stubs.

This file is original evidence code. It never copies the upstream source. The
--upstream file is hashed, parsed, and the selected function is executed from
that external file.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path


EXPECTED_SHA256 = "e9ecb8876c592bd94af05ba206be960b8bf51652215acb47ee5859ef30ceb01a"


class Scalar:
    def __init__(self, value):
        self.value = value

    def astype(self, _dtype):
        return self.value


class TinyArray(list):
    @property
    def shape(self):
        return (len(self),)


class FakeNumpy:
    float32 = object()

    @staticmethod
    def array(values):
        return list(values)


class TinyEnv:
    def __init__(self, max_episode_steps=3):
        self._max_episode_steps = max_episode_steps


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_upstream_function(path):
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    target = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "qlearning_dataset"
    )
    module = ast.Module(body=[target], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {"np": FakeNumpy()}
    exec(compile(module, filename=str(path), mode="exec"), namespace)
    return namespace["qlearning_dataset"]


def make_dataset(terminals, timeouts=None):
    n = len(terminals)
    dataset = {
        "observations": TinyArray(Scalar(i) for i in range(n)),
        "actions": TinyArray(Scalar(10 + i) for i in range(n)),
        "rewards": TinyArray(Scalar(float(i + 1)) for i in range(n)),
        "terminals": TinyArray(terminals),
    }
    if timeouts is not None:
        dataset["timeouts"] = TinyArray(timeouts)
    return dataset


def run_case(function, label, terminals, timeouts, terminate_on_end, expected_terminals,
             expected_count):
    result = function(
        TinyEnv(max_episode_steps=3),
        make_dataset(terminals, timeouts),
        terminate_on_end=terminate_on_end,
    )
    actual = {
        "case": label,
        "terminate_on_end": terminate_on_end,
        "actual_terminals": result["terminals"],
        "actual_count": len(result["terminals"]),
        "expected_by_doc": expected_terminals,
        "expected_count": expected_count,
    }
    if label == "timeout_keep_counterexample":
        actual["verdict"] = (
            "BUG: timeout is kept but not marked done"
            if actual["actual_terminals"] != expected_terminals
            else "NO BUG"
        )
    else:
        actual["verdict"] = (
            "matches expected branch behavior"
            if actual["actual_terminals"] == expected_terminals
            and actual["actual_count"] == expected_count
            else "unexpected branch behavior"
        )
    print(json.dumps(actual, ensure_ascii=False, sort_keys=True))
    return actual


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True)
    parser.add_argument("--expected-sha256", default=EXPECTED_SHA256)
    args = parser.parse_args()
    upstream = Path(args.upstream)
    actual_hash = sha256(upstream)
    if actual_hash != args.expected_sha256:
        raise SystemExit(
            "SHA256_MISMATCH expected=%s actual=%s" % (args.expected_sha256, actual_hash)
        )
    print(json.dumps({"sha256_ok": True, "sha256": actual_hash}, sort_keys=True))
    function = load_upstream_function(upstream)

    # Normal terminal branch, with no explicit timeout field.
    run_case(
        function,
        "terminal_control",
        terminals=[False, True, False, False],
        timeouts=None,
        terminate_on_end=True,
        expected_terminals=[False, True, False],
        expected_count=3,
    )
    # The documented skip branch for an explicit timeout.
    run_case(
        function,
        "timeout_skip",
        terminals=[False, False, False, False],
        timeouts=[False, False, True, False],
        terminate_on_end=False,
        expected_terminals=[False, False],
        expected_count=2,
    )
    # The counterexample: keeping the timeout transition should mark done=True.
    run_case(
        function,
        "timeout_keep_counterexample",
        terminals=[False, False, False, False],
        timeouts=[False, False, True, False],
        terminate_on_end=True,
        expected_terminals=[False, False, True],
        expected_count=3,
    )
    # Fallback branch without a timeouts field, using _max_episode_steps.
    run_case(
        function,
        "implicit_timeout_skip",
        terminals=[False, False, False, False],
        timeouts=None,
        terminate_on_end=False,
        expected_terminals=[False, False],
        expected_count=2,
    )
    # Boundary: the for-range(N-1) loop has no transition for a one-record dataset.
    run_case(
        function,
        "one_record_boundary",
        terminals=[True],
        timeouts=None,
        terminate_on_end=True,
        expected_terminals=[],
        expected_count=0,
    )


if __name__ == "__main__":
    main()
