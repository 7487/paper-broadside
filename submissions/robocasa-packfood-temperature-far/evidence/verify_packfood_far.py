#!/usr/bin/env python3
"""Replay PackFoodByTemp's real _check_success() on fixed RoboCasa365 code.

Reads the task file and object_utils.py from a fixed git commit, verifies
SHA-256, stubs only the simulator/import machinery, and calls the real
PackFoodByTemp._check_success() on fake simulator states. Does not run MuJoCo,
assets, a robot, or a policy.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import types
from types import SimpleNamespace

import numpy as np

COMMIT = "8471065f52d088a0070d310c0d6ed599d099089e"
TASK_PATH = "robocasa/environments/kitchen/composite/packing_lunches/pack_food_by_temp.py"
TASK_SHA256 = "b0319b4e1656aea41eeddb4eb52344df4a7e5b6c8a6177ca81bfceab6696e23e"
UTILS_PATH = "robocasa/utils/object_utils.py"
UTILS_SHA256 = "3a7ddb8ba503c5f397baa1513b7b5f370c3c3b2a6a67fa723e83c9472c58af4a"


def git_out(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def read_fixed(repo):
    head = git_out(repo, "rev-parse", "HEAD").decode().strip()
    if head != COMMIT:
        raise SystemExit(f"repo HEAD is {head}, expected {COMMIT}")
    task = git_out(repo, "show", f"{COMMIT}:{TASK_PATH}")
    utils = git_out(repo, "show", f"{COMMIT}:{UTILS_PATH}")
    for name, data, expected in [
        ("task", task, TASK_SHA256),
        ("object_utils", utils, UTILS_SHA256),
    ]:
        got = hashlib.sha256(data).hexdigest()
        if got != expected:
            raise SystemExit(f"{name}: sha256 {got} != {expected}")
    return task, utils


def stub_packages():
    for name in [
        "robosuite",
        "robosuite.utils",
        "robosuite.utils.transform_utils",
        "robosuite.utils.mjcf_utils",
        "robocasa",
        "robocasa.models",
        "robocasa.models.objects",
        "robocasa.models.objects.objects",
        "robocasa.environments",
        "robocasa.environments.kitchen",
        "robocasa.environments.kitchen.kitchen",
        "mujoco",
    ]:
        mod = types.ModuleType(name)
        mod.__path__ = []
        sys.modules[name] = mod
    sys.modules["robosuite.utils.transform_utils"].convert_quat = lambda q, to=None: q
    mj = sys.modules["robosuite.utils.mjcf_utils"]
    mj.array_to_string = lambda *a, **k: ""
    mj.string_to_array = lambda *a, **k: np.zeros(3)
    mj.xml_path_completion = lambda *a, **k: ""

    class MJCFObject:
        pass

    sys.modules["robocasa.models.objects.objects"].MJCFObject = MJCFObject


def load_module(name, source):
    mod = types.ModuleType(name)
    mod.__file__ = f"<{name}>"
    sys.modules[name] = mod
    exec(compile(source, f"<{name}>", "exec"), mod.__dict__)
    return mod


def load_task(repo):
    task_src, utils_src = read_fixed(repo)
    stub_packages()
    ou = load_module("robocasa_object_utils_main", utils_src)
    kitchen_stub = sys.modules["robocasa.environments.kitchen.kitchen"]
    kitchen_stub.OU = ou
    kitchen_stub.np = np

    class Kitchen:
        DINING_COUNTER_EXCLUDED_LAYOUTS = ()
        DOUBLE_CAB_EXCLUDED_LAYOUTS = ()

        def __init__(self, *args, **kwargs):
            pass

    kitchen_stub.Kitchen = Kitchen
    task_mod = load_module("task_pack_food_by_temp", task_src)
    return task_mod.PackFoodByTemp, task_mod, ou, task_src.decode("utf-8")


class FakeObj:
    def __init__(self, name, horizontal_radius=0.05):
        self.name = name
        self.horizontal_radius = horizontal_radius


class FakeEnv:
    def __init__(self, cls, ou):
        self.objects = {
            "hot0": FakeObj("hot0"),
            "hot1": FakeObj("hot1"),
            "cold0": FakeObj("cold0"),
            "cold1": FakeObj("cold1"),
            "tupperware0": FakeObj("tupperware0", 0.30),
            "tupperware1": FakeObj("tupperware1", 0.30),
        }
        self.obj_body_id = {name: i for i, name in enumerate(self.objects)}
        self.sim = SimpleNamespace(
            data=SimpleNamespace(
                body_xpos=np.zeros((6, 3)), site_xpos=np.array([[5.0, 5.0, 5.0]])
            )
        )
        self.robots = [SimpleNamespace(eef_site_id={"right": 0})]
        self.contact_pairs = set()
        self.ou = ou
        self._check_success = cls._check_success.__get__(self, cls)

    def check_contact(self, obj, other):
        return frozenset((obj.name, other.name)) in self.contact_pairs

    def set_state(
        self,
        placement="A",
        tup0=(1.0, 0.0, 0.9),
        tup1=(-1.0, 0.0, 0.9),
        eef=(5.0, 5.0, 5.0),
        items_placed=True,
    ):
        """placement A: hot in tup0, cold in tup1; B: swapped."""
        pos = self.sim.data.body_xpos
        pos[self.obj_body_id["tupperware0"]] = tup0
        pos[self.obj_body_id["tupperware1"]] = tup1
        self.sim.data.site_xpos[0] = eef
        self.contact_pairs = set()
        if items_placed:
            hot_tup, cold_tup = (
                ("tupperware0", "tupperware1")
                if placement == "A"
                else ("tupperware1", "tupperware0")
            )
            targets = {
                "hot0": hot_tup,
                "hot1": hot_tup,
                "cold0": cold_tup,
                "cold1": cold_tup,
            }
        else:
            targets = {}
        for name in ["hot0", "hot1", "cold0", "cold1"]:
            if name in targets:
                tup = targets[name]
                pos[self.obj_body_id[name]] = pos[self.obj_body_id[tup]]
                self.contact_pairs.add(frozenset((name, tup)))
            else:
                pos[self.obj_body_id[name]] = (0.0, 5.0, 0.9)

    def summary(self):
        far = {
            name: bool(self.ou.gripper_obj_far(self, name))
            for name in ["hot0", "hot1", "cold0", "cold1"]
        }
        pairs = [
            ("hot0", "tupperware0"),
            ("hot1", "tupperware0"),
            ("cold0", "tupperware1"),
            ("cold1", "tupperware1"),
            ("hot0", "tupperware1"),
            ("hot1", "tupperware1"),
            ("cold0", "tupperware0"),
            ("cold1", "tupperware0"),
        ]
        placed = {
            pair: bool(self.ou.check_obj_in_receptacle(self, pair[0], pair[1]))
            for pair in pairs
        }
        return far, placed


def scenario(env, name, **kwargs):
    env.set_state(**kwargs)
    far, placed = env.summary()
    actual = bool(env._check_success())
    a = (
        placed[("hot0", "tupperware0")]
        and placed[("hot1", "tupperware0")]
        and placed[("cold0", "tupperware1")]
        and placed[("cold1", "tupperware1")]
    )
    b = (
        placed[("hot0", "tupperware1")]
        and placed[("hot1", "tupperware1")]
        and placed[("cold0", "tupperware0")]
        and placed[("cold1", "tupperware0")]
    )
    all_far = all(far.values())
    intended = (a or b) and all_far
    print(f"\n[{name}]")
    print(f"  branch A(hi->t0, c->t1)={a}; branch B(hi->t1, c->t0)={b}")
    print(
        "  far: "
        + ", ".join(f"{k}={far[k]}" for k in ["hot0", "hot1", "cold0", "cold1"])
        + f"; all_far={all_far}"
    )
    print(f"  actual _check_success()={actual}; intended (A or B) and all_far={intended}")
    return actual, intended, far, a, b


def check_language_and_containers(task_src):
    lines = task_src.splitlines()
    lang = " ".join(
        lines[i].strip() for i in range(56, 62) if i < len(lines)
    )
    print("\n== language / container correspondence (static, from fixed source) ==")
    print("get_ep_meta language (lines 57-62):")
    for i in range(56, 62):
        print(f"  {i + 1}: {lines[i].strip()}")
    print("tupperware placements:")
    for i, line in enumerate(lines, 1):
        if 'name="tupperware0"' in line or 'name="tupperware1"' in line:
            print(f"  {i}: {line.strip()}")
        if "fixture=self.dining_counter" in line:
            print(f"  {i}: {line.strip()}")
    print(
        "note: the language says warm items go 'in the stove area in another "
        "tupperware'; the code initializes both tupperwares on self.dining_counter. "
        "The success check does not test tupperware location."
    )
    assert 'name="tupperware0"' in task_src and 'name="tupperware1"' in task_src
    assert "in the stove area in another tupperware" in task_src
    assert task_src.count("fixture=self.dining_counter") == 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=str)
    args = ap.parse_args()
    from pathlib import Path

    repo = Path(args.repo)
    print(f"python {sys.version.split()[0]}; numpy {np.__version__}")
    print(f"commit {COMMIT}")
    print(f"task   {TASK_PATH} sha256 {TASK_SHA256}")
    print(f"utils  {UTILS_PATH} sha256 {UTILS_SHA256}")
    cls, mod, ou, src = load_task(repo)
    print("parsed success expression (Python precedence):")
    print(
        "  (A) or ((B) and gripper_far(hot0) and gripper_far(hot1) "
        "and gripper_far(cold0) and gripper_far(cold1))"
    )
    check_language_and_containers(src)
    env = FakeEnv(cls, ou)

    results = {}
    results["normal_A_all_far"] = scenario(
        env, "normal control: A correct, eef far", placement="A"
    )
    results["normal_B_all_far"] = scenario(
        env, "normal control: B correct, eef far", placement="B"
    )
    results["unplaced_all_far"] = scenario(
        env, "normal control: nothing placed, eef far", items_placed=False
    )
    results["A_near_hot0"] = scenario(
        env,
        "counterexample: A correct, eef at hot0 (two hot objects near)",
        placement="A",
        eef=(1.0, 0.0, 0.9),
    )
    results["B_near_hot0"] = scenario(
        env,
        "contrast: B correct, same eef-near geometry",
        placement="B",
        eef=(-1.0, 0.0, 0.9),
    )
    results["A_all_four_far_false"] = scenario(
        env,
        "minimal counterexample: A correct, compact tupperwares, all four far=False",
        placement="A",
        tup0=(0.10, 0.0, 0.9),
        tup1=(-0.10, 0.0, 0.9),
        eef=(0.0, 0.0, 0.9),
    )
    results["B_all_four_far_false"] = scenario(
        env,
        "contrast: B correct, same compact geometry, all four far=False",
        placement="B",
        tup0=(0.10, 0.0, 0.9),
        tup1=(-0.10, 0.0, 0.9),
        eef=(0.0, 0.0, 0.9),
    )

    assert results["normal_A_all_far"][0] is True
    assert results["normal_B_all_far"][0] is True
    assert results["unplaced_all_far"][0] is False
    assert results["A_near_hot0"][0] is True and results["A_near_hot0"][1] is False
    assert results["B_near_hot0"][0] is False and results["B_near_hot0"][1] is False
    assert (
        results["A_all_four_far_false"][0] is True
        and results["A_all_four_far_false"][1] is False
        and not any(results["A_all_four_far_false"][2].values())
    )
    assert results["B_all_four_far_false"][0] is False
    print("\nall assertions passed")


if __name__ == "__main__":
    main()
