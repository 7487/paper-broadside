#!/usr/bin/env python
"""Reproduce OpenCabinetDrawer-v1 success threshold from pinned ManiSkill source.

What is *executed*: the real `evaluate` function body of OpenCabinetDrawerEnv,
extracted from the pinned source file with `ast` and run against a pure-Python
stub `self` (torch tensors only; no SAPIEN, no simulator, no assets).

What is *read*: the class attribute `min_open_frac` (source literal) and the
target_qpos formula line `self.target_qpos = qmin + (qmax - qmin) * self.min_open_frac`
(mirrored here; the docstring line claiming 90% is also located and asserted).

Usage: python check_open_cabinet_drawer.py [path-to-ManiSkill-repo]
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import torch

EXPECTED_COMMIT = "62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3"
REL_SOURCE = Path("mani_skill/envs/tasks/mobile_manipulation/open_cabinet_drawer.py")


def main() -> int:
    here = Path(__file__).resolve()
    repo = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parents[3] / "ManiSkill"
    src_path = repo / REL_SOURCE
    text = src_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    commit = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert commit == EXPECTED_COMMIT, f"commit mismatch: {commit} != {EXPECTED_COMMIT}"

    tree = ast.parse(text)
    cls = next(
        n for n in tree.body
        if isinstance(n, ast.ClassDef) and n.name == "OpenCabinetDrawerEnv"
    )
    doc = ast.get_docstring(cls) or ""

    min_open_frac = None
    eval_node = None
    for n in cls.body:
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and t.id == "min_open_frac":
                    min_open_frac = ast.literal_eval(n.value)
        if isinstance(n, ast.FunctionDef) and n.name == "evaluate":
            eval_node = n
    assert min_open_frac is not None and eval_node is not None

    # Locate the literal lines we cite; 1-based line numbers.
    def find(pattern: str) -> int:
        for i, line in enumerate(lines, 1):
            if pattern in line:
                return i
        raise AssertionError(pattern)

    line_doc = find("open at least 90% of the way")
    line_frac = find("min_open_frac = 0.75")
    line_target = find("self.target_qpos = qmin + (qmax - qmin) * self.min_open_frac")
    line_eval = find("def evaluate(self):")
    line_open = find("open_enough = self.handle_link.joint.qpos >= self.target_qpos")
    line_static = find("torch.linalg.norm(self.handle_link.angular_velocity, axis=1) <= 1")
    assert "at least 90% of the way" in doc
    assert min_open_frac == 0.75

    # Compile the REAL evaluate() function body from the pinned file.
    mod = ast.Module(body=[eval_node], type_ignores=[])
    ast.fix_missing_locations(mod)
    ns = {"torch": torch}
    exec(compile(mod, str(src_path), "exec"), ns)
    evaluate = ns["evaluate"]

    # Example prismatic drawer joint limits [0, 0.4] m (asset-independent fractions).
    qmin = torch.tensor([[0.0]])
    qmax = torch.tensor([[0.4]])
    target_qpos = qmin + (qmax - qmin) * min_open_frac  # mirrors line 219
    doc90_target = qmin + (qmax - qmin) * 0.90          # what the docstring says

    class StubLink:
        def __init__(self, qpos, ang, lin):
            self.joint = SimpleNamespace(qpos=qpos)
            self.angular_velocity = ang
            self.linear_velocity = lin

    class StubSelf:
        def __init__(self, qpos, ang_vel, lin_vel):
            b = qpos.shape[0]
            self.handle_link = StubLink(
                qpos,
                torch.full((b, 3), ang_vel, dtype=torch.float32),
                torch.full((b, 3), lin_vel, dtype=torch.float32),
            )
            self.target_qpos = target_qpos.clone()

        def handle_link_positions(self):
            return torch.zeros((self.handle_link.joint.qpos.shape[0], 3))

    cases = []
    for frac, ang_vel, lin_vel in [
        (0.725, 0.0, 0.0),    # normal control: clearly not open enough
        (0.74975, 0.0, 0.0),  # just below code threshold
        (0.750, 0.0, 0.0),    # minimal counterexample: exactly 75%, code accepts
        (0.875, 0.0, 0.0),    # mid band: 87.5%, code accepts, doc 90% rejects
        (0.900, 0.0, 0.0),    # exactly 90%: both accept (>=)
        (0.925, 0.0, 0.0),    # normal control: clearly open, both accept
        (0.925, 2.0, 0.0),    # static gate control: each angular component 2.0 (norm 3.464) > 1
        (0.925, 0.0, 0.2),    # static gate control: each linear component 0.2 (norm 0.346) > 0.1
    ]:
        qpos_val = float((qmin + (qmax - qmin) * frac).item())
        qpos = torch.tensor([[qpos_val]])
        out = evaluate(StubSelf(qpos, ang_vel, lin_vel))
        ang_norm = float(torch.linalg.norm(torch.full((1, 3), ang_vel, dtype=torch.float32), axis=1).item())
        lin_norm = float(torch.linalg.norm(torch.full((1, 3), lin_vel, dtype=torch.float32), axis=1).item())
        doc90_open_enough = qpos_val >= float(doc90_target.item())
        link_is_static = ang_norm <= 1.0 and lin_norm <= 0.1
        cases.append({
            "open_fraction": frac,
            "qpos": round(qpos_val, 5),
            "impl_target_qpos": float(target_qpos.item()),
            "doc90_target_qpos": float(doc90_target.item()),
            "impl_success": bool(out["success"].item()),
            "impl_open_enough": bool(out["open_enough"].item()),
            "doc90_open_enough": bool(doc90_open_enough),
            "doc90_success": bool(doc90_open_enough and link_is_static),
            "ang_vel_component": ang_vel,
            "ang_vel_norm": round(ang_norm, 6),
            "lin_vel_component": lin_vel,
            "lin_vel_norm": round(lin_norm, 6),
        })

    result = {
        "repo": repo.name,
        "commit": commit,
        "source": str(src_path.relative_to(repo)),
        "source_lines": {
            "docstring_90pct": line_doc,
            "min_open_frac": line_frac,
            "target_qpos_formula": line_target,
            "evaluate_def": line_eval,
            "open_enough": line_open,
            "static_ang": line_static,
        },
        "min_open_frac_from_ast": min_open_frac,
        "docstring_sentence": lines[line_doc - 1].strip(),
        "target_qpos_formula_source": lines[line_target - 1].strip(),
        "evaluate_executed_from_source": True,
        "simulator_used": False,
        "stub": "torch tensors + handle_link_positions()=zeros; no SAPIEN/assets",
        "joint_limits_example": {"qmin": 0.0, "qmax": 0.4},
        "implemented_fraction": min_open_frac,
        "documented_fraction": 0.90,
        "documented_speed_gate": {"angular_norm_max": 1.0, "linear_norm_max": 0.1},
        "doc90_fields": "doc90_open_enough is position-only; doc90_success adds the same speed gate as evaluate()",
        "diff_band_fraction": [min_open_frac, 0.90],
        "cases": cases,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    out_path = here.parent / "output.json"
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nwrote {out_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
