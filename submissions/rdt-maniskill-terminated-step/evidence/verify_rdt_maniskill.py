#!/usr/bin/env python3
"""Verify the RDT ManiSkill episode-termination branch without third-party packages.

The upstream file is supplied at runtime with --upstream.  This script hashes it,
extracts the published while-loop with the Python AST, and executes that exact
loop against small fake environments.  No upstream source is copied into this
submission.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re


EXPECTED_SHA256 = "6cd11d35d82c6aff6cd4625a2acdb54f8ab1cad0ab954942443450e3b57bb3dd"
UPSTREAM_COMMIT = "cd79363a1387e8f81c7724d070ef7e45fd23150f"
README_LIMITS = {
    "一句话标题": 50,
    "一分钟读懂": 240,
    "原说法": 180,
    "动手核对": 200,
    "核对结果": 180,
    "证据边界": 180,
    "来源定位": 400,
    "调查记录": 0,
}


class FakeNumpy:
    @staticmethod
    def array(value):
        return value


class FakeImage:
    @staticmethod
    def fromarray(value):
        return value


class FakeActions:
    """Mimic the post-step action array, honoring the upstream `actions[::4, :]` slice."""

    def __init__(self, post_slice_batch_size: int):
        self.post_slice_batch_size = post_slice_batch_size
        self.shape = (post_slice_batch_size * 4, 1)

    def __getitem__(self, key):
        if isinstance(key, tuple) and len(key) == 2 and isinstance(key[0], slice):
            step = key[0].step or 1
            length = len(range(0, self.shape[0], step))
            sliced = FakeActions.__new__(FakeActions)
            sliced.post_slice_batch_size = length
            sliced.shape = (length, 1)
            return sliced
        if isinstance(key, slice):
            length = len(range(*key.indices(self.shape[0])))
            sliced = FakeActions.__new__(FakeActions)
            sliced.post_slice_batch_size = length
            sliced.shape = (length, 1)
            return sliced
        return [0.0]


class FakeActionBatch:
    def __init__(self, post_slice_batch_size: int):
        self.post_slice_batch_size = post_slice_batch_size

    def squeeze(self, *_args):
        return self

    def cpu(self):
        return self

    def numpy(self):
        return FakeActions(self.post_slice_batch_size)


class FakePolicy:
    def __init__(self, post_slice_batch_size: int = 1):
        self.post_slice_batch_size = post_slice_batch_size

    def step(self, *_args):
        return FakeActionBatch(self.post_slice_batch_size)


class FakeFrame:
    def squeeze(self, *_args):
        return self

    def detach(self):
        return self

    def cpu(self):
        return self

    def numpy(self):
        return [0]


class FakeQpos:
    def __getitem__(self, _key):
        return [0.0]


class FakeEnv:
    """A tiny episode environment with explicit terminal schedules."""

    def __init__(self, schedule):
        self.schedule = list(schedule)
        self.calls = 0
        self.closed = False

    def step(self, _action):
        if self.closed:
            raise RuntimeError("step called after terminal/truncated episode")
        index = self.calls
        self.calls += 1
        if index >= len(self.schedule):
            status = (False, False, False)
        else:
            status = self.schedule[index]
        terminated, truncated, success = status
        if terminated or truncated:
            self.closed = True
        observation = {"agent": {"qpos": FakeQpos()}}
        return observation, 0.0, terminated, truncated, {"success": success}

    def render(self):
        return FakeFrame()


def extract_upstream_while(upstream: Path):
    source = upstream.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(upstream))
    candidates = []
    for node in ast.walk(tree):
        if isinstance(node, ast.While) and any(
            isinstance(child, ast.Name) and child.id == "terminated" for child in ast.walk(node)
        ):
            candidates.append(node)
    if len(candidates) != 1:
        raise AssertionError(f"expected one termination while-loop, found {len(candidates)}")
    return source, candidates[0]


def compile_upstream_loop(upstream: Path):
    source, loop = extract_upstream_while(upstream)
    argument_names = [
        "env",
        "policy",
        "obs_window",
        "proprio",
        "text_embed",
        "MAX_EPISODE_STEPS",
        "global_steps",
        "video_frames",
        "done",
        "success_count",
    ]
    function = ast.FunctionDef(
        name="upstream_episode_loop",
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(arg=name) for name in argument_names],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[],
        ),
        body=[
            loop,
            ast.Return(
                value=ast.Tuple(
                    elts=[ast.Name(id=name, ctx=ast.Load()) for name in ("global_steps", "done", "success_count")],
                    ctx=ast.Load(),
                )
            ),
        ],
        decorator_list=[],
    )
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    namespace = {"np": FakeNumpy, "Image": FakeImage}
    exec(compile(module, filename=f"upstream:{UPSTREAM_COMMIT}:eval_rdt_maniskill.py", mode="exec"), namespace)
    return namespace["upstream_episode_loop"], source


def run_upstream(loop, schedule, max_steps, post_slice_batch_size: int = 1):
    env = FakeEnv(schedule)
    values = {
        "env": env,
        "policy": FakePolicy(post_slice_batch_size=post_slice_batch_size),
        "obs_window": [None, None],
        "proprio": [0.0],
        "text_embed": None,
        "MAX_EPISODE_STEPS": max_steps,
        "global_steps": 0,
        "video_frames": [],
        "done": False,
        "success_count": 0,
    }
    try:
        global_steps, done, success_count = loop(**values)
        error = None
    except Exception as exc:  # the failure path is the expected observation here
        global_steps, done, success_count = None, None, None
        error = f"{type(exc).__name__}: {exc}"
    return {
        "calls": env.calls,
        "success_count": success_count,
        "global_steps": global_steps,
        "done": done,
        "error": error,
    }


def run_reference(schedule, max_steps):
    env = FakeEnv(schedule)
    success = False
    for _ in range(max_steps):
        _, _, terminated, truncated, info = env.step([0.0])
        if terminated or truncated:
            success = bool(info["success"])
            break
    return {"calls": env.calls, "success": success, "error": None}


def check_readme(readme: Path):
    text = readme.read_text(encoding="utf-8").replace("\r", "")
    headings = re.findall(r"^## +(.+?) *$", text, flags=re.MULTILINE)
    expected = list(README_LIMITS)
    if headings != expected:
        raise AssertionError(f"README headings differ: {headings!r}")
    lengths = {}
    for heading in expected:
        start_marker = f"## {heading}"
        start = text.index(start_marker) + len(start_marker)
        end = text.find("\n## ", start)
        value = text[start:] if end < 0 else text[start:end]
        value = value.strip()
        lengths[heading] = len(value)
        limit = README_LIMITS[heading]
        if limit and len(value) > limit:
            raise AssertionError(f"{heading} has {len(value)} characters, limit {limit}")
    return {"headings": headings, "characters": lengths, "limits": README_LIMITS}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--readme", type=Path, required=True)
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args()

    digest = hashlib.sha256(args.upstream.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(
            f"SHA-256 mismatch: expected {EXPECTED_SHA256}, got {digest}"
        )
    loop, source = compile_upstream_loop(args.upstream)
    readme_check = check_readme(args.readme)
    line_start = source[: source.index("while global_steps")].count("\n") + 1
    line_end = source[: source.index("    print(f\"Trial")].count("\n")

    cases = [
        ("immediate_success", [(True, False, True)], 4, 1),
        ("normal_then_success", [(False, False, False), (True, False, True)], 4, 1),
        ("terminal_failure", [(True, False, False)], 4, 1),
        ("truncated_failure", [(False, True, False)], 4, 1),
        (
            "failure_exactly_at_budget_and_chunk_end",
            [(False, False, False), (False, False, False), (False, False, False), (True, False, False)],
            4,
            1,
        ),
        ("budget_without_terminal", [(False, False, False)], 1, 1),
        (
            "success_exactly_at_budget",
            [(False, False, False), (False, False, False), (False, False, False), (True, False, True)],
            4,
            1,
        ),
        ("synthetic_mid_chunk_failure_at_budget", [(True, False, False)], 1, 2),
        ("synthetic_mid_chunk_success_at_budget", [(True, False, True)], 1, 2),
    ]
    boundary_names = {
        "failure_exactly_at_budget_and_chunk_end",
        "budget_without_terminal",
        "success_exactly_at_budget",
        "synthetic_mid_chunk_failure_at_budget",
        "synthetic_mid_chunk_success_at_budget",
    }
    rows = []
    for name, schedule, max_steps, batch_size in cases:
        upstream = run_upstream(loop, schedule, max_steps, post_slice_batch_size=batch_size)
        reference = run_reference(schedule, max_steps)
        rows.append(
            {
                "case": name,
                "max_steps": max_steps,
                "post_slice_batch_size": batch_size,
                "upstream": upstream,
                "reference": reference,
                "boundary": name in boundary_names,
            }
        )

    result = {
        "upstream_commit": UPSTREAM_COMMIT,
        "upstream_sha256": digest,
        "source_lines": [line_start, line_end],
        "upstream_default_alignment": {
            "raw_chunk_steps": 64,
            "slice_stride": 4,
            "post_slice_batch_size": 16,
            "max_episode_steps": 400,
            "budget_divisible_by_batch": (400 % 16 == 0),
        },
        "readme_check": readme_check,
        "protocol": "terminated or truncated ends an episode (audit control rule); success is read from info at that terminal step",
        "cases": rows,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json_out:
        args.json_out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
