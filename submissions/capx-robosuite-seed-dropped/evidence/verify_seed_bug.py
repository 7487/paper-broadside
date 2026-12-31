#!/usr/bin/env python3
"""Minimal, read-only reproduction for CaP-X (repo commit 0743b9c).

Claim under test
----------------
CaP-X's trial runner seeds every trial with ``seed=trial`` so that trial t of
each model/human reference is the same task instance.  For the seven Robosuite
tasks used by CaP-Bench (all 7 core tasks), ``env.reset(seed=seed)`` stores the
seed in ``self._rng`` and then calls the underlying ``robosuite_env.reset()``
with no seed.  ``self._rng`` is never read anywhere in the module, and the
underlying robosuite env is constructed without ``seed=``.  Pinned robosuite
(97292732) creates its RNG as ``np.random.default_rng(seed)`` with ``seed=None``
and resamples object placements from that RNG on every reset.  Therefore
``seed=trial`` never reaches object placement.

The script has two layers:
  STATIC  - AST checks over the actual repository files.
  EXECUTED- the actual ``reset`` methods (extracted from the fixed commit's
            files, unmodified) are run against a faithful stub of the pinned
            robosuite RNG/reset behaviour; a minimal in-memory patch
            (``robosuite_env.reset(seed=seed)``) is the normal control.

No file in the clone is written.  Run:  python verify_seed_bug.py
"""
from __future__ import annotations

import ast
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("CAPX_REPO", HERE / "repo")).expanduser().resolve()
EXPECTED_COMMIT = "0743b9c"

# CaP-X files that implement the seven CaP-Bench Robosuite tasks.
ROBOSUITE_FILES = [
    "capx/envs/simulators/robosuite_cube_lift.py",       # Cube Lift
    "capx/envs/simulators/robosuite_cubes.py",           # Cube Stack
    "capx/envs/simulators/robosuite_spill_wipe.py",      # Spill Wipe
    "capx/envs/simulators/robosuite_nut_assembly.py",    # Peg Insertion
    "capx/envs/simulators/robosuite_cubes_restack.py",   # Cube Restack
    "capx/envs/simulators/robosuite_two_arm_lift.py",    # Two-Arm Lift
    "capx/envs/simulators/robosuite_handover.py",        # Two-Arm Handover
]
ENV_CTORS = {"Stack", "Lift", "Wipe", "NutAssemblySquare", "TwoArmHandover"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.strip()


def find_class_reset(path: Path) -> tuple[ast.FunctionDef, ast.ClassDef]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == "reset":
                    return item, node
    raise RuntimeError(f"no class reset() in {path}")


def compile_function(fn: ast.FunctionDef, ns: dict) -> object:
    mod = ast.Module(body=[fn], type_ignores=[])
    ast.fix_missing_locations(mod)
    exec(compile(mod, f"<{fn.name} from repo>", "exec"), ns)
    return ns[fn.name]


# --------------------------------------------------------------------------
# STATIC checks
# --------------------------------------------------------------------------
print("=" * 78)
print("STATIC CHECKS (actual files in clone)")
print("=" * 78)
head = git("rev-parse", "--short", "HEAD")
print(f"repo HEAD: {head}   expected: {EXPECTED_COMMIT}")
print(f"repo clean: {git('status', '--porcelain') == ''}")

trial_path = REPO / "capx/envs/trial.py"
trial_tree = ast.parse(trial_path.read_text(encoding="utf-8"))
trial_call = None
for node in ast.walk(trial_tree):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "reset":
        kws = {k.arg: k.value for k in node.keywords}
        if isinstance(kws.get("seed"), ast.Name) and kws["seed"].id == "trial":
            trial_call = node
print(f"[trial.py] _run_single_trial passes seed=trial to env.reset: {trial_call is not None} "
      f"(line {trial_call.lineno if trial_call else '?'})")

tasks_base = (REPO / "capx/envs/tasks/base.py").read_text(encoding="utf-8")
print("[tasks/base.py] CodeExecutionEnvBase.reset forwards seed to low_level_env.reset: "
      f"{'self.low_level_env.reset(seed=seed, options=options)' in tasks_base}")

all_ok = True
for rel in ROBOSUITE_FILES:
    path = REPO / rel
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    reset_fn, cls = find_class_reset(path)

    # signature accepts seed
    args = [a.arg for a in reset_fn.args.kwonlyargs] + [a.arg for a in reset_fn.args.args]
    has_seed_arg = "seed" in args

    # reset body: `self._rng = np.random.default_rng(seed)` present
    stores_seed_in_rng = "self._rng = np.random.default_rng(seed)" in ast.unparse(reset_fn)

    # reset body calls self.robosuite_env.reset() with no arguments
    raw_reset_calls = [
        ast.unparse(n) for n in ast.walk(reset_fn)
        if isinstance(n, ast.Call) and ast.unparse(n.func) == "self.robosuite_env.reset"
    ]
    calls_unseeded = raw_reset_calls == ["self.robosuite_env.reset()"]

    # `_rng` is never loaded anywhere in the module (only assigned)
    loads = [
        n.lineno for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and n.attr == "_rng" and isinstance(n.ctx, ast.Load)
    ]
    stores = [
        n.lineno for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and n.attr == "_rng" and isinstance(n.ctx, ast.Store)
    ]

    # any underlying robosuite env constructor that receives seed=?
    ctor_calls = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)):
            continue
        is_env_ctor = n.func.attr in ENV_CTORS
        is_suite_make = n.func.attr == "make"
        if is_env_ctor or is_suite_make:
            ctor_calls.append((n.lineno, any(k.arg == "seed" for k in n.keywords)))
    ctor_seeded = [ln for ln, s in ctor_calls if s]

    ok = has_seed_arg and stores_seed_in_rng and calls_unseeded and not loads and not ctor_seeded
    all_ok &= ok
    print(f"[{Path(rel).name}] class={cls.name} seed_arg={has_seed_arg} "
          f"stores_to_self._rng={stores_seed_in_rng} robosuite_env.reset_no_args={calls_unseeded} "
          f"_rng_loads={len(loads)} _rng_stores={len(stores)} "
          f"robosuite_ctor_calls={len(ctor_calls)} ctor_with_seed={len(ctor_seeded)} -> {'BUG' if ok else 'CHECK'}")

print(f"ALL 7 Robosuite tasks drop the trial seed: {all_ok}")

# --------------------------------------------------------------------------
# EXECUTED reproduction on the actual reset() methods
# --------------------------------------------------------------------------
print()
print("=" * 78)
print("EXECUTED REPRODUCTION (actual reset() functions from fixed commit)")
print("=" * 78)


class FakeSim:
    def __init__(self):
        self.data = SimpleNamespace(
            qpos=np.zeros(9, dtype=np.float64),
            xquat=np.zeros((2, 4), dtype=np.float64),
            xpos=np.zeros((2, 3), dtype=np.float64),
        )

    def forward(self):
        pass

    def step(self):
        pass


class UnseededRobosuiteDelegate:
    """Faithful model of pinned robosuite (97292732) with seed=None.

    base.py: self.rng = np.random.default_rng(seed)  (seed defaults to None)
    stack.py: placement_initializer = UniformRandomSampler(..., rng=self.rng)
    stack.py: _reset_internal() -> placement_initializer.sample() -> self.rng.uniform(...)
    reset() takes no seed argument and does not re-seed self.rng.
    """

    def __init__(self, high=0.18):
        self.rng = np.random.default_rng(None)  # seed=None in CaP-X constructors
        self.high = high
        self.last_sample = None
        self.sim = FakeSim()
        self.reset_calls = 0

    def reset(self):
        self.reset_calls += 1
        self.last_sample = self.rng.uniform(-self.high, self.high, size=2)
        return {"robot0_joint_pos": np.zeros(7), "cube_pos": np.zeros(3),
                "cube_quat": np.array([1.0, 0, 0, 0]),
                "cubeA_pos": np.zeros(3), "cubeA_quat": np.array([1.0, 0, 0, 0]),
                "cubeB_pos": np.zeros(3), "cubeB_quat": np.array([1.0, 0, 0, 0])}

    def _get_observations(self, force_update=False):
        return {"robot0_joint_pos": np.zeros(7)}


class SeededRobosuiteDelegate(UnseededRobosuiteDelegate):
    """Normal control: the same shell whose reset() honours a seed."""

    def reset(self, seed=None):
        self.reset_calls += 1
        self.rng = np.random.default_rng(seed)
        self.last_sample = self.rng.uniform(-self.high, self.high, size=2)
        return {"robot0_joint_pos": np.zeros(7)}


class FakeCodeEnv:
    def __init__(self, delegate):
        self.robosuite_env = delegate
        self._rng = np.random.default_rng(None)
        self._step_count = 0
        self._sim_step_count = 0
        self.base_link_idx = 0
        self.gripper_link_idx = 0
        self.gripper_link_wxyz_xyz = None

    def _set_gripper(self, fraction):
        pass

    def get_observation(self):
        return {"sampled_xy": [float(x) for x in self.robosuite_env.last_sample]}


def make_runner(rel: str, patched: bool, delegate_cls):
    path = REPO / rel
    fn_ast, _ = find_class_reset(path)
    if not patched:
        fn = compile_function(fn_ast, {"np": np})
        label = "ACTUAL"
    else:
        # minimal in-memory change: forward the trial seed to the delegate
        src = ast.unparse(fn_ast)
        assert "self.robosuite_env.reset()" in src
        src = src.replace("self.robosuite_env.reset()", "self.robosuite_env.reset(seed=seed)")
        ns = {"np": np}
        exec(compile(src, f"<patched {rel}>", "exec"), ns)
        fn = ns["reset"]
        label = "CONTROL(patched reset forwards seed)"

    def run(seed):
        env = FakeCodeEnv(delegate_cls())
        obs, info = fn(env, seed=seed)
        return env, obs["sampled_xy"]

    return run, label


for rel in ["capx/envs/simulators/robosuite_cube_lift.py",
            "capx/envs/simulators/robosuite_cubes.py"]:
    print(f"\n--- {Path(rel).name} ---")

    # ACTUAL (unmodified code from commit)
    run_actual, _ = make_runner(rel, patched=False, delegate_cls=UnseededRobosuiteDelegate)
    env1, a1 = run_actual(1)
    env2, a2 = run_actual(1)
    env3, b1 = run_actual(2)
    w1, wa = run_actual(7)
    w2, wb = run_actual(7)
    print("ACTUAL  seed=1 run#1 sampled_xy =", [round(x, 6) for x in a1])
    print("ACTUAL  seed=1 run#2 sampled_xy =", [round(x, 6) for x in a2])
    print("ACTUAL  seed=2         sampled_xy =", [round(x, 6) for x in b1])
    print("ACTUAL  workerA seed=7 sampled_xy =", [round(x, 6) for x in wa])
    print("ACTUAL  workerB seed=7 sampled_xy =", [round(x, 6) for x in wb])
    print("ACTUAL  same seed -> same scene:        ",
          np.allclose(a1, a2), "  (expected True under seeding)")
    print("ACTUAL  same seed, two workers -> same: ",
          np.allclose(wa, wb), "  (expected True under seeding)")
    print("ACTUAL  self._rng created with seed=1 but never used; placement came from delegate.rng"
          f" (delegate reset calls={env1.robosuite_env.reset_calls})")

    # CONTROL: actual reset with a one-line in-memory fix + seed-aware delegate
    run_ctrl, _ = make_runner(rel, patched=True, delegate_cls=SeededRobosuiteDelegate)
    c1, ca1 = run_ctrl(1)
    c2, ca2 = run_ctrl(1)
    c3, cb1 = run_ctrl(2)
    cw1, cwa = run_ctrl(7)
    cw2, cwb = run_ctrl(7)
    print("CONTROL seed=1 run#1 sampled_xy =", [round(x, 6) for x in ca1])
    print("CONTROL seed=1 run#2 sampled_xy =", [round(x, 6) for x in ca2])
    print("CONTROL seed=2         sampled_xy =", [round(x, 6) for x in cb1])
    print("CONTROL workerA seed=7 sampled_xy =", [round(x, 6) for x in cwa])
    print("CONTROL workerB seed=7 sampled_xy =", [round(x, 6) for x in cwb])
    print("CONTROL same seed -> same scene:        ",
          np.allclose(ca1, ca2), "  (expected True)")
    print("CONTROL same seed, two workers -> same: ",
          np.allclose(cwa, cwb), "  (expected True)")
    print("CONTROL seed=1 vs seed=2 differ:        ",
          not np.allclose(ca1, cb1), "  (expected True)")

print()
print("=" * 78)
print("RESULT: ACTUAL re-runs with the same seed produce different scenes and two")
print("workers with the same seed produce different scenes; the one-line CONTROL")
print("makes them identical. Clone untouched (see repo clean above).")
print("=" * 78)
