#!/usr/bin/env python3
"""Minimal stdlib-only reproduction for ManiSkill StackPyramid-v1 evaluate().

Fetches (or reads via --py) mani_skill/envs/tasks/tabletop/stack_pyramid.py at
pinned commit 62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3, verifies its SHA-256,
AST-extracts StackPyramidEnv.evaluate verbatim, and executes it against a
minimal pure-Python tensor/actor/agent shim (no numpy, torch, or SAPIEN).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import itertools
import json
import math
import platform
import urllib.request
from pathlib import Path
from typing import Any

PINNED_COMMIT = "62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3"
PINNED_URL = (
    f"https://raw.githubusercontent.com/mani-skill/ManiSkill/"
    f"{PINNED_COMMIT}/mani_skill/envs/tasks/tabletop/stack_pyramid.py"
)
EXPECTED_SHA256 = "186605bb746ca19c4a717516b2530bbf70e9a2f897c7e3a2df89ce3b9ec4457e"
HALF_SIZE = 0.02


class _Tensor:
    """Minimal 1D/2D numeric/bool tensor supporting only ops in evaluate()."""

    def __init__(self, data: list[Any]):
        self.data = data

    def __getitem__(self, key: Any) -> "_Tensor":
        if isinstance(key, tuple) and len(key) == 2 and key[0] is Ellipsis:
            col = key[1]
            if isinstance(col, slice):
                return _Tensor([row[col] for row in self.data])
            return _Tensor([row[col] for row in self.data])
        if isinstance(key, slice):
            return _Tensor(self.data[key])
        return _Tensor(self.data[key])

    def __sub__(self, other: "_Tensor") -> "_Tensor":
        if isinstance(self.data[0], list):
            return _Tensor(
                [
                    [a - b for a, b in zip(ra, rb)]
                    for ra, rb in zip(self.data, other.data)
                ]
            )
        return _Tensor([a - b for a, b in zip(self.data, other.data)])

    def __rmul__(self, scalar: float) -> "_Tensor":
        return _Tensor([scalar * x for x in self.data])

    def __le__(self, bound: float) -> "_Tensor":
        return _Tensor([bool(x <= bound) for x in self.data])

    def __gt__(self, bound: float) -> "_Tensor":
        return _Tensor([bool(x > bound) for x in self.data])

    def __and__(self, other: "_Tensor") -> "_Tensor":
        return _Tensor([bool(a and b) for a, b in zip(self.data, other.data)])

    def __invert__(self) -> "_Tensor":
        return _Tensor([not bool(x) for x in self.data])

    def bool(self) -> "_Tensor":
        return _Tensor([bool(x) for x in self.data])

    def item(self) -> Any:
        assert len(self.data) == 1
        return self.data[0]


class _FakeLinalg:
    @staticmethod
    def norm(t: _Tensor, axis: int | None = None) -> _Tensor | float:
        if axis is None:
            return math.sqrt(sum(float(x) * float(x) for x in t.data))
        if axis == 1:
            return _Tensor(
                [math.sqrt(sum(float(x) * float(x) for x in row)) for row in t.data]
            )
        raise ValueError(f"Unsupported axis: {axis}")


class _FakeTorch:
    linalg = _FakeLinalg()

    @staticmethod
    def abs(t: _Tensor) -> _Tensor:
        return _Tensor([abs(x) for x in t.data])

    @staticmethod
    def logical_and(a: _Tensor, b: _Tensor) -> _Tensor:
        return _Tensor([bool(x and y) for x, y in zip(a.data, b.data)])


class _FakePose:
    def __init__(self, xyz: list[float]):
        self.p = _Tensor([xyz])


class _FakeActor:
    def __init__(self, xyz: list[float], static: bool = True, grasped: bool = False):
        self.pose = _FakePose(xyz)
        self._static = static
        self._grasped = grasped

    def is_static(self, lin_thresh: float = 1e-2, ang_thresh: float = 0.5) -> _Tensor:
        assert lin_thresh == 1e-2 and ang_thresh == 0.5
        return _Tensor([self._static])


class _FakeAgent:
    def is_grasping(self, actor: _FakeActor) -> _Tensor:
        return _Tensor([actor._grasped])


class _FakeEnv:
    def __init__(
        self,
        pos_a: list[float],
        pos_b: list[float],
        pos_c: list[float],
        static: tuple[bool, bool, bool] = (True, True, True),
        grasped: tuple[bool, bool, bool] = (False, False, False),
    ):
        self.cube_half_size = _Tensor([HALF_SIZE, HALF_SIZE, HALF_SIZE])
        self.cubeA = _FakeActor(pos_a, static=static[0], grasped=grasped[0])
        self.cubeB = _FakeActor(pos_b, static=static[1], grasped=grasped[1])
        self.cubeC = _FakeActor(pos_c, static=static[2], grasped=grasped[2])
        self.agent = _FakeAgent()


def load_source(local_path: str | None) -> tuple[bytes, str]:
    if local_path:
        raw = Path(local_path).read_bytes()
        src = f"local:{Path(local_path).name}"
    else:
        with urllib.request.urlopen(PINNED_URL, timeout=20) as resp:
            raw = resp.read()
        src = PINNED_URL
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise RuntimeError(f"SHA-256 mismatch: expected {EXPECTED_SHA256}, got {digest}")
    return raw, src


def extract_evaluate(raw: bytes) -> tuple[Any, int, int]:
    tree = ast.parse(raw.decode("utf-8"))
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "StackPyramidEnv":
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == "evaluate":
                    mod = ast.Module(body=[item], type_ignores=[])
                    ast.fix_missing_locations(mod)
                    ns: dict[str, Any] = {"torch": _FakeTorch}
                    exec(compile(mod, "stack_pyramid.py", "exec"), ns)
                    return ns["evaluate"], item.lineno, item.end_lineno or item.lineno
    raise RuntimeError("StackPyramidEnv.evaluate not found")


def reference_check(
    pos_a: list[float],
    pos_b: list[float],
    pos_c: list[float],
    static: tuple[bool, bool, bool],
    grasped: tuple[bool, bool, bool],
) -> dict[str, bool]:
    """Signed reference check consistent with StackCube-v1 and the docstring.

    Checks:
    - Base cubes A and B sit side-by-side at the same height (|dz| <= 0.005,
      0.035 <= d_xy <= sqrt(2)*0.04 + 0.005).
    - Top cube C is strictly above BOTH A and B by one cube edge length
      (0.035 <= z_C - z_base <= 0.045), and horizontally within half-cube
      diagonal + 0.005 of each base cube (matching StackCube-v1 line 118).
    - Docstring release condition: none of A, B, C is grasped.
    - Code symmetry check: all three cubes static (docstring only mandates C).
    """
    edge = 2.0 * HALF_SIZE
    xy_base_max = math.hypot(edge, edge) + 0.005
    xy_top_max = math.hypot(HALF_SIZE, HALF_SIZE) + 0.005

    def xy_dist(p: list[float], q: list[float]) -> float:
        return math.hypot(p[0] - q[0], p[1] - q[1])

    ab_next_to = (
        (edge - 0.005) <= xy_dist(pos_a, pos_b) <= xy_base_max
        and abs(pos_a[2] - pos_b[2]) <= 0.005
    )
    c_on_a = (
        xy_dist(pos_c, pos_a) <= xy_top_max
        and abs((pos_c[2] - pos_a[2]) - edge) <= 0.005
    )
    c_on_b = (
        xy_dist(pos_c, pos_b) <= xy_top_max
        and abs((pos_c[2] - pos_b[2]) - edge) <= 0.005
    )
    none_grasped = not any(grasped)
    c_static = static[2]
    all_static = all(static)
    return {
        "geom_valid": ab_next_to and c_on_a and c_on_b,
        "none_grasped": none_grasped,
        "ref_docstring_strict": ab_next_to and c_on_a and c_on_b and none_grasped and c_static,
        "ref_all_static_and_released": ab_next_to and c_on_a and c_on_b and none_grasped and all_static,
    }


def build_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = [
        {
            "name": "valid_pyramid_released",
            "category": "control",
            "pos_A": [-0.02, 0.0, 0.02],
            "pos_B": [0.02, 0.0, 0.02],
            "pos_C": [0.0, 0.0, 0.06],
            "static": [True, True, True],
            "grasped": [False, False, False],
        },
        {
            "name": "valid_pyramid_rotated_45_touching",
            "category": "control",
            "pos_A": [-0.028284, 0.0, 0.02],
            "pos_B": [0.028284, 0.0, 0.02],
            "pos_C": [0.0, 0.0, 0.06],
            "static": [True, True, True],
            "grasped": [False, False, False],
        },
        {
            "name": "inverted_pyramid_C_on_table",
            "category": "unsigned_z_flag",
            "pos_A": [-0.02, 0.0, 0.06],
            "pos_B": [0.02, 0.0, 0.06],
            "pos_C": [0.0, 0.0, 0.02],
            "static": [True, True, True],
            "grasped": [False, False, False],
        },
        {
            "name": "two_cube_stack_C_only_on_B_touching",
            "category": "loose_xy_flag",
            "pos_A": [0.0, 0.0, 0.02],
            "pos_B": [0.04, 0.0, 0.02],
            "pos_C": [0.04, 0.0, 0.06],
            "static": [True, True, True],
            "grasped": [False, False, False],
        },
        {
            "name": "two_cube_stack_C_only_on_B_with_2cm_gap",
            "category": "loose_xy_flag",
            "pos_A": [0.0, 0.0, 0.02],
            "pos_B": [0.06, 0.0, 0.02],
            "pos_C": [0.06, 0.0, 0.06],
            "static": [True, True, True],
            "grasped": [False, False, False],
        },
        {
            "name": "C_on_table_A_above_B_offset_0p025",
            "category": "unsigned_z_flag",
            "pos_A": [0.0, 0.0, 0.06],
            "pos_B": [0.04, 0.0, 0.045],
            "pos_C": [0.0, 0.0, 0.02],
            "static": [True, True, True],
            "grasped": [False, False, False],
        },
        {
            "name": "C_floating_far_above_algebraic_bound_check",
            "category": "unbounded_z_flag",
            "pos_A": [-0.02, 0.0, 0.02],
            "pos_B": [0.02, 0.0, 0.02],
            "pos_C": [0.0, 0.0, 0.50],
            "static": [True, True, True],
            "grasped": [False, False, False],
        },
        {
            "name": "valid_pyramid_cubeB_grasped_only",
            "category": "unchecked_cubeB",
            "pos_A": [-0.02, 0.0, 0.02],
            "pos_B": [0.02, 0.0, 0.02],
            "pos_C": [0.0, 0.0, 0.06],
            "static": [True, True, True],
            "grasped": [False, True, False],
        },
        {
            "name": "valid_pyramid_cubeB_moving_only",
            "category": "unchecked_cubeB",
            "pos_A": [-0.02, 0.0, 0.02],
            "pos_B": [0.02, 0.0, 0.02],
            "pos_C": [0.0, 0.0, 0.06],
            "static": [True, False, True],
            "grasped": [False, False, False],
        },
        {
            "name": "valid_pyramid_cubeB_moving_and_grasped",
            "category": "unchecked_cubeB",
            "pos_A": [-0.02, 0.0, 0.02],
            "pos_B": [0.02, 0.0, 0.02],
            "pos_C": [0.0, 0.0, 0.06],
            "static": [True, False, True],
            "grasped": [False, True, False],
        },
        {
            "name": "valid_pyramid_cubeA_grasped_control",
            "category": "control",
            "pos_A": [-0.02, 0.0, 0.02],
            "pos_B": [0.02, 0.0, 0.02],
            "pos_C": [0.0, 0.0, 0.06],
            "static": [True, True, True],
            "grasped": [True, False, False],
        },
        {
            "name": "valid_pyramid_cubeC_grasped_control",
            "category": "control",
            "pos_A": [-0.02, 0.0, 0.02],
            "pos_B": [0.02, 0.0, 0.02],
            "pos_C": [0.0, 0.0, 0.06],
            "static": [True, True, True],
            "grasped": [False, False, True],
        },
    ]

    heights = [0.02, 0.06, 0.10]
    for perm in itertools.permutations(["A", "B", "C"]):
        pos = {cube: [0.0, 0.0, h] for cube, h in zip(perm, heights)}
        cases.append(
            {
                "name": f"vertical_tower_bottom_to_top_{''.join(perm)}",
                "category": "vertical_tower_permutation",
                "pos_A": pos["A"],
                "pos_B": pos["B"],
                "pos_C": pos["C"],
                "static": [True, True, True],
                "grasped": [False, False, False],
            }
        )
    return cases


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--py", dest="local_py", default=None, help="Optional local stack_pyramid.py path")
    parser.add_argument("--out", default=None, help="Optional JSON output path")
    args = parser.parse_args()

    raw, src = load_source(args.local_py)
    eval_fn, start_line, end_line = extract_evaluate(raw)

    results = []
    for c in build_cases():
        env = _FakeEnv(
            c["pos_A"],
            c["pos_B"],
            c["pos_C"],
            static=tuple(c["static"]),
            grasped=tuple(c["grasped"]),
        )
        orig_success = bool(eval_fn(env)["success"].item())
        ref = reference_check(
            c["pos_A"],
            c["pos_B"],
            c["pos_C"],
            tuple(c["static"]),
            tuple(c["grasped"]),
        )
        results.append(
            {
                "name": c["name"],
                "category": c["category"],
                "pos_A": c["pos_A"],
                "pos_B": c["pos_B"],
                "pos_C": c["pos_C"],
                "static_ABC": c["static"],
                "grasped_ABC": c["grasped"],
                "original_evaluate_success": orig_success,
                **ref,
            }
        )

    tower_rows = [r for r in results if r["category"] == "vertical_tower_permutation"]
    payload = {
        "python_version": platform.python_version(),
        "pinned_commit": PINNED_COMMIT,
        "source": src,
        "sha256": EXPECTED_SHA256,
        "evaluate_lines": [start_line, end_line],
        "cube_half_size_m": HALF_SIZE,
        "xy_threshold_m": round(math.hypot(2 * HALF_SIZE, 2 * HALF_SIZE) + 0.005, 6),
        "ref_xy_top_threshold_m": round(math.hypot(HALF_SIZE, HALF_SIZE) + 0.005, 6),
        "summary": {
            "total_cases": len(results),
            "vertical_tower_permutations_accepted_original": sum(
                r["original_evaluate_success"] for r in tower_rows
            ),
            "vertical_tower_permutations_total": len(tower_rows),
            "vertical_tower_permutations_accepted_ref": sum(
                r["ref_docstring_strict"] for r in tower_rows
            ),
        },
        "cases": results,
    }

    text = json.dumps(payload, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
