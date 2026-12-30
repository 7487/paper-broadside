#!/usr/bin/env python3
"""Reproduce the RLBench RemoveCups stale-success-condition bug.

The script reads the unmodified source files at the fixed upstream commit
02720bba4c73fe02eb75df946b8791b806028a9d directly from local git objects
(not from the working tree), verifies their git blob SHA-1 against the
expected OIDs, and executes the real:

    rlbench/backend/conditions.py
    rlbench/backend/task.py
    rlbench/backend/scene.py
    rlbench/tasks/remove_cups.py

Only the pyrep object layer and unrelated rlbench helper modules are stubbed.
Task.validate() is replaced with a no-op because it only builds waypoints and
needs a live simulation; it plays no part in success-condition bookkeeping.

Scenario (one TaskEnvironment-like pair of scene/task objects, variation
switched between episodes, which is what TaskEnvironment.sample_variation()
followed by reset() does):

    scene.init_task()
    reset + init_episode(1)   # "remove 2 cups"; remove 2 -> success
    reset + init_episode(0)   # "remove 1 cup"; remove exactly 1 -> ???

Run:
    python verify_remove_cups.py --repo path/to/RLBench
If --repo is omitted the script looks for `rlbench`, `_research/rlbench`,
`_paper_broadside/_research/rlbench` under the current directory and the
script's parent directories. It needs Python 3.9+, numpy and git, and does not
use the network or a simulator.

Original code; reads but does not redistribute RLBench source files.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import os
import re
import subprocess
import sys
import types
from pathlib import Path

COMMIT = "02720bba4c73fe02eb75df946b8791b806028a9d"
EXPECTED_BLOBS = {
    "rlbench/tasks/remove_cups.py": "d810f341d35607da51902d312797bd7f32fd50b3",
    "rlbench/backend/conditions.py": "363d2d64c7ed2f98a42e8f3f35da42dc6d33a8cc",
    "rlbench/backend/task.py": "c59efccf4d8a0bf1abd5003d59b6431f299fb871",
    "rlbench/backend/scene.py": "96fc1ddd154ac5ed0b3cd0670a274409994286a2",
    "rlbench/task_environment.py": "bb24253e8489411d35c24ca27039ade0113513ad",
    "rlbench/tasks/__init__.py": "0e7913554e72ba4c9b844e7e48f5c2e612d7be64",
    "rlbench/tasks/put_money_in_safe.py": "a1370ef56606aabb5adf5651e98be3ffd101b1c8",
    "rlbench/tasks/close_jar.py": "0f4aa7ebd905c0c79851aa41c9e14d693a3e9ccb",
    "rlbench/dataset_generator.py": "b570a5723e0bb1fc1a8e6e47a20b423bb64b6421",
    "examples/few_shot_rl.py": "39971cf6991f04cfcfdc5b7191446b32ef90f57e",
}

LINE_NUMBERS_NOTE = (
    "cited line numbers: remove_cups.py 33,35-46,66-67,102-103; "
    "conditions.py 14-16,43-54,57-63; task.py 180-187,287-300,319-323; "
    "scene.py 119-151,168-171; task_environment.py 41,60-63,75-81; "
    "few_shot_rl.py 43-50; dataset_generator.py 215-232"
)


def _blob_oid(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _run_git(repo: Path, *args: str) -> bytes:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        raise SystemExit(
            "git %s failed (exit %d): %s"
            % (" ".join(args), proc.returncode, proc.stderr.decode("utf-8", "replace"))
        )
    return proc.stdout


def _find_repo(explicit: str | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    env = os.environ.get("RLBENCH_REPO")
    if env:
        candidates.append(Path(env))
    here = Path(__file__).resolve()
    for base in [Path.cwd(), *here.parents]:
        candidates.extend(
            [
                base / "rlbench",
                base / "_research" / "rlbench",
                base / "_paper_broadside" / "_research" / "rlbench",
            ]
        )
    for cand in candidates:
        if (cand / "rlbench" / "tasks" / "remove_cups.py").is_file() and (
            cand / ".git"
        ).exists():
            return cand.resolve()
    raise SystemExit(
        "RLBench clone not found. Pass --repo path/to/RLBench "
        "(a git clone that contains commit %s)." % COMMIT
    )


# --------------------------------------------------------------------------
# Minimal pyrep / rlbench object layer. No RLBench source is copied here.
# --------------------------------------------------------------------------
class _StubObject:
    def __init__(self, name: str | None = None):
        self.name = name if name is not None else "stub"
        self._handle = id(self)

    def __repr__(self) -> str:
        return "%s(%s)" % (type(self).__name__, self.name)

    def get_position(self, relative_to=None):
        return [0.0, 0.0, 0.0]

    def get_orientation(self, relative_to=None):
        return [0.0, 0.0, 0.0]

    def set_position(self, *args, **kwargs):
        return None

    def set_orientation(self, *args, **kwargs):
        return None

    def get_objects_in_tree(self, exclude_base=False, first_generation_only=False):
        return [] if exclude_base else [self]

    def get_configuration_tree(self):
        return b"stub-configuration-tree"

    def get_type(self):
        return 0

    def get_handle(self):
        return self._handle

    def remove(self):
        return None


class _Shape(_StubObject):
    pass


class _Dummy(_StubObject):
    pass


class _Joint(_StubObject):
    pass


class _Object(_StubObject):
    pass


class _ForceSensor(_StubObject):
    pass


class _VisionSensor(_StubObject):
    pass


class _CartesianPath(_StubObject):
    pass


class _ProximitySensor(_StubObject):
    """Sensor volume membership is represented by a set of object names."""

    def __init__(self, name: str | None = None):
        super().__init__(name)
        self.detected: set[str] = set()

    def is_detected(self, obj) -> bool:
        return getattr(obj, "name", None) in self.detected


class _Gripper(_StubObject):
    def __init__(self, name: str | None = "gripper"):
        super().__init__(name)
        self.joints = [_StubObject("gripper_joint")]
        self._grasped: list = []

    def get_grasped_objects(self):
        return list(self._grasped)

    def release(self):
        self._grasped.clear()

    def set_joint_positions(self, *args, **kwargs):
        return None

    def set_joint_target_velocities(self, *args, **kwargs):
        return None


class _Arm:
    def __init__(self):
        self.joints = [_StubObject("arm_joint")]

    def set_joint_positions(self, *args, **kwargs):
        return None

    def set_joint_target_velocities(self, *args, **kwargs):
        return None


class _Robot:
    def __init__(self):
        self.gripper = _Gripper()
        self.arm = _Arm()


class _FakePyRep:
    def __init__(self):
        self.step_calls = 0
        self.restored_trees: list[bytes] = []

    def step(self):
        self.step_calls += 1

    def set_configuration_tree(self, tree):
        self.restored_trees.append(tree)


class _ObservationConfig:
    def __init__(self):
        pass


class _CameraConfig:
    def __init__(self):
        pass


class _DummyClass:
    pass


def _module(name: str, **attrs) -> types.ModuleType:
    mod = types.ModuleType(name)
    mod.__dict__.update(attrs)
    sys.modules[name] = mod
    parent, _, leaf = name.rpartition(".")
    if parent and parent in sys.modules:
        setattr(sys.modules[parent], leaf, mod)
    return mod


def _install_stubs() -> None:
    _module("pyrep", PyRep=type("PyRep", (), {}))
    _module("pyrep.const", ObjectType=_DummyClass)
    _module("pyrep.errors", ConfigurationPathError=type("ConfigurationPathError", (Exception,), {}))
    _module("pyrep.objects", Dummy=_Dummy, Shape=_Shape, VisionSensor=_VisionSensor)
    _module("pyrep.objects.shape", Shape=_Shape)
    _module("pyrep.objects.dummy", Dummy=_Dummy)
    _module("pyrep.objects.joint", Joint=_Joint)
    _module("pyrep.objects.object", Object=_Object)
    _module("pyrep.objects.force_sensor", ForceSensor=_ForceSensor)
    _module("pyrep.objects.vision_sensor", VisionSensor=_VisionSensor)
    _module("pyrep.objects.cartesian_path", CartesianPath=_CartesianPath)
    _module("pyrep.objects.proximity_sensor", ProximitySensor=_ProximitySensor)
    _module("pyrep.robots")
    _module("pyrep.robots.end_effectors")
    _module("pyrep.robots.end_effectors.gripper", Gripper=_Gripper)

    _module("rlbench")
    _module("rlbench.backend")
    _module("rlbench.tasks")
    _module(
        "rlbench.backend.exceptions",
        WaypointError=type("WaypointError", (Exception,), {}),
        BoundaryError=type("BoundaryError", (Exception,), {}),
        NoWaypointsError=type("NoWaypointsError", (Exception,), {}),
        DemoError=type("DemoError", (Exception,), {}),
    )
    _module("rlbench.backend.observation", Observation=_DummyClass)
    _module("rlbench.backend.robot", Robot=_Robot)
    _module("rlbench.backend.waypoints", Point=_DummyClass, PredefinedPath=_DummyClass, Waypoint=_DummyClass)
    _module("rlbench.backend.utils", rgb_handles_to_mask=lambda *a, **k: None)
    _module("rlbench.backend.spawn_boundary", SpawnBoundary=_DummyClass)
    _module("rlbench.demo", Demo=_DummyClass)
    _module("rlbench.noise_model", NoiseModel=_DummyClass)
    _module("rlbench.observation_config", ObservationConfig=_ObservationConfig, CameraConfig=_CameraConfig)


def _exec_source(module_name: str, path: str, source: bytes, commit: str) -> types.ModuleType:
    """Execute unmodified bytes from a git blob as a module."""
    mod = types.ModuleType(module_name)
    mod.__file__ = "<git:%s>/%s" % (commit, path)
    mod.__package__ = module_name.rpartition(".")[0]
    mod.__dict__["__source_path__"] = path
    sys.modules[module_name] = mod
    parent, _, leaf = module_name.rpartition(".")
    if parent and parent in sys.modules:
        setattr(sys.modules[parent], leaf, mod)
    code = compile(source.decode("utf-8"), mod.__file__, "exec")
    exec(code, mod.__dict__)
    return mod


def _fmt_conditions(task, conditions) -> list[str]:
    out = []
    for cond in task._success_conditions:
        if isinstance(cond, conditions.DetectedCondition):
            out.append(
                "Detected(%s -> %s)"
                % (cond._obj.name, cond._detector.name)
            )
        elif isinstance(cond, conditions.NothingGrasped):
            out.append("NothingGrasped")
        else:
            out.append(type(cond).__name__)
    return out


def _set_detection(task, names_by_sensor: dict[int, set[str]]) -> None:
    for i, sensor in enumerate(task.success_detectors):
        sensor.detected = set(names_by_sensor.get(i, set()))


def _result(task) -> tuple[bool, bool]:
    ok, terminate = task.success()
    return bool(ok), bool(terminate)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", help="path to a git clone of stepjam/RLBench")
    parser.add_argument("--no-git-check", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    repo = _find_repo(args.repo)
    now = _dt.datetime.now().astimezone()

    print("RLBench RemoveCups stale-success-condition verification")
    print("=" * 62)
    print("date (local)      :", now.isoformat(timespec="seconds"))
    print("date (UTC)        :", now.astimezone(_dt.timezone.utc).isoformat(timespec="seconds"))
    print("python            :", sys.version.replace("\n", " "))
    try:
        import numpy as np

        print("numpy             :", np.__version__)
    except Exception as exc:  # pragma: no cover
        raise SystemExit("numpy is required: %s" % exc)
    print("git               :", _run_git(repo, "--version").decode().strip())
    print("repo              :", repo)
    print("commit            :", COMMIT)
    print("line-number note  :", LINE_NUMBERS_NOTE)
    print()

    # ---- resolve fixed commit and read every cited file from git objects ----
    resolved = _run_git(repo, "rev-parse", COMMIT + "^{commit}").decode().strip()
    if resolved != COMMIT:
        raise SystemExit("resolved commit mismatch: %s" % resolved)
    commit_info = _run_git(
        repo, "log", "-1", "--format=%H%n%ad%n%s", "--date=short", COMMIT
    ).decode("utf-8", "replace").splitlines()
    print("commit resolved   :", commit_info[0])
    print("commit date/message:", commit_info[1], "|", commit_info[2])
    print()
    print("git blobs read (SHA-1 of blob bytes must equal expected OID):")

    sources: dict[str, bytes] = {}
    for path, expected_oid in EXPECTED_BLOBS.items():
        data = _run_git(repo, "show", "%s:%s" % (COMMIT, path))
        actual_oid = _blob_oid(data)
        if actual_oid != expected_oid:
            raise SystemExit(
                "blob SHA-1 mismatch for %s: got %s expected %s"
                % (path, actual_oid, expected_oid)
            )
        sources[path] = data
        print(
            "  OK  %-42s blob=%s sha256=%s lines=%d"
            % (
                path,
                actual_oid,
                hashlib.sha256(data).hexdigest(),
                data.count(b"\n"),
            )
        )
    print()

    # ---- source-level facts that are not exercised by the stub run ----
    init_py = sources["rlbench/tasks/__init__.py"].decode("utf-8")
    fs50 = re.search(r"FS50_V1 = \{.*?\n\}", init_py, re.S)
    assert fs50 is not None and "RemoveCups" in fs50.group(0), "RemoveCups not in FS50_V1"
    print("static: RemoveCups appears in FS50_V1 block of rlbench/tasks/__init__.py")
    guard = sources["rlbench/tasks/put_money_in_safe.py"].decode("utf-8")
    assert "while len(self.success_conditions) > 1:" in guard
    assert "self.success_conditions.pop()" in guard
    print("static: sibling put_money_in_safe.py has the pop-to-size guard; remove_cups.py has no pop/clear")
    rc_src = sources["rlbench/tasks/remove_cups.py"].decode("utf-8")
    assert "self.success_conditions.append(" in rc_src
    print("static: remove_cups.py init_episode appends; cleanup() only assigns cups_removed")
    print()

    # ---- load the real source files from the verified blobs ----
    _install_stubs()
    conditions = _exec_source(
        "rlbench.backend.conditions",
        "rlbench/backend/conditions.py",
        sources["rlbench/backend/conditions.py"],
        COMMIT,
    )
    _exec_source(
        "rlbench.backend.task",
        "rlbench/backend/task.py",
        sources["rlbench/backend/task.py"],
        COMMIT,
    )
    Scene = _exec_source(
        "rlbench.backend.scene",
        "rlbench/backend/scene.py",
        sources["rlbench/backend/scene.py"],
        COMMIT,
    ).Scene
    RemoveCups = _exec_source(
        "rlbench.tasks.remove_cups",
        "rlbench/tasks/remove_cups.py",
        sources["rlbench/tasks/remove_cups.py"],
        COMMIT,
    ).RemoveCups
    print("loaded: real Condition/DetectedCondition/NothingGrasped, Task, Scene, RemoveCups")
    print()

    def new_scene_task():
        pyrep = _FakePyRep()
        robot = _Robot()
        task = RemoveCups(pyrep, robot)
        scene = object.__new__(Scene)
        scene.pyrep = pyrep
        scene.robot = robot
        scene.task = task
        scene._obs_config = _ObservationConfig()
        scene._initial_task_state = None
        scene._has_init_task = False
        scene._variation_index = 0
        scene._static_positions = True
        scene._has_init_episode = False
        scene.robot_setup = "panda"
        scene._initial_robot_state = ("arm-tree", "gripper-tree")
        scene._start_arm_joint_pos = []
        scene._starting_gripper_joint_pos = []
        scene.init_task()
        # validate() only builds waypoints and needs a live scene; no-op here.
        task.validate = lambda: None
        return scene, task

    def reset(scene):
        scene.reset()

    all_ok = True

    # ---------------- episode A: variation 1 = remove 2 cups ----------------
    scene, task = new_scene_task()
    # init_task() creates self.success_conditions = [NothingGrasped] but only
    # register_success_conditions() (called from init_episode) publishes it.
    assert len(task.success_conditions) == 1
    assert len(task._success_conditions) == 0
    print("after init_task: len(self.success_conditions)=%d, registered=%d"
          % (len(task.success_conditions), len(task._success_conditions)))
    reset(scene)
    descs_a = scene.init_episode(1, randomly_place=False)
    conds_a = _fmt_conditions(task, conditions)
    _set_detection(task, {0: {"mug0"}, 1: {"mug1"}})
    res_a = _result(task)
    print("ep A (variation 1, 'remove 2 cups')")
    print("  instruction    :", descs_a[0])
    print("  conditions (%d) : %s" % (len(task._success_conditions), conds_a))
    print("  detected       : detector0={mug0} detector1={mug1}; gripper empty")
    print("  success()      :", res_a, "(expected (True, True))")
    all_ok &= res_a == (True, True)
    print()

    # ---------------- episode B: variation 0 = remove 1 cup ----------------
    reset(scene)
    descs_b = scene.init_episode(0, randomly_place=False)
    conds_b = _fmt_conditions(task, conditions)
    _set_detection(task, {0: {"mug0"}})
    res_b = _result(task)
    print("ep B after reset (variation 0, 'remove 1 cup') on the SAME env")
    print("  instruction    :", descs_b[0])
    print("  conditions (%d) : %s" % (len(task._success_conditions), conds_b))
    print("  detected       : detector0={mug0}; mug1 still on holder; gripper empty")
    print("  success()      :", res_b, "  <-- expected (True, True) for a correct 1-cup solution")
    all_ok &= res_b == (False, False)
    print()

    # B2: same contaminated episode, but remove 2 cups anyway -> passes
    _set_detection(task, {0: {"mug0"}, 1: {"mug1"}})
    res_b2 = _result(task)
    print("ep B same env, remove BOTH cups (not what variation 0 asks)")
    print("  success()      :", res_b2, "(stale conditions require the extra mug1)")
    all_ok &= res_b2 == (True, True)
    print()

    # ---------------- list keeps growing on later variation-0 episodes ----
    print("later variation-0 episodes on the same env (correct 1-cup removal each time):")
    counts = []
    later_results = []
    for k in range(3):
        reset(scene)
        scene.init_episode(0, randomly_place=False)
        _set_detection(task, {0: {"mug0"}})
        counts.append(len(task._success_conditions))
        later_results.append(_result(task))
        print(
            "  later ep %d: n_conditions=%d success=%s"
            % (k, counts[-1], later_results[-1])
        )
    all_ok &= counts == [5, 6, 7]
    all_ok &= all(r == (False, False) for r in later_results)
    print()

    # ---------------- control: fresh env, variation 0 first ----------------
    scene2, task2 = new_scene_task()
    reset(scene2)
    scene2.init_episode(0, randomly_place=False)
    _set_detection(task2, {0: {"mug0"}})
    res_ctrl = _result(task2)
    print("control: fresh env, variation 0 only")
    print("  conditions (%d) : %s" % (len(task2._success_conditions), _fmt_conditions(task2, conditions)))
    print("  success()      :", res_ctrl, "(expected (True, True))")
    all_ok &= res_ctrl == (True, True)
    print()

    # ---------------- control: variation 0 then 1, ascending order --------
    scene3, task3 = new_scene_task()
    reset(scene3)
    scene3.init_episode(0, randomly_place=False)
    _set_detection(task3, {0: {"mug0"}})
    first = _result(task3)
    reset(scene3)
    scene3.init_episode(1, randomly_place=False)
    _set_detection(task3, {0: {"mug0"}, 1: {"mug1"}})
    second = _result(task3)
    print("control: ascending variation order 0 then 1 on one env")
    print("  variation 0 success:", first, "(expected (True, True))")
    print("  variation 1 after it: n_conditions=%d success=%s (expected (True, True))"
          % (len(task3._success_conditions), second))
    all_ok &= first == (True, True) and second == (True, True)
    print()

    print("SUMMARY")
    print(
        "  fresh variation 0                 :", res_ctrl,
        "| contaminated variation 0 (1 cup) :", res_b,
    )
    print(
        "  contaminated variation 0 (2 cups):", res_b2,
        "| later counts:", counts,
    )
    print(
        "  RESULT:",
        "ALL EXPECTED OBSERVATIONS MATCHED"
        if all_ok
        else "SOME EXPECTATIONS FAILED",
    )
    print(
        "Scope: stub pyrep object layer only; no CoppeliaSim, real sensors, "
        "robot or policy were run."
    )
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
