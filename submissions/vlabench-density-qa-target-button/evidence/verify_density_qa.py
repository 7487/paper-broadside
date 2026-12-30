#!/usr/bin/env python3
"""Executable check of the VLABench density_qa target-button mapping.

Loads the real DensityQAConfigManager and the real ButtonPressedCondition /
ConditionSet from a fixed checkout of OpenMOSS/VLABench, with stubs only for
heavy rendering / physics dependencies, and compares the button named by the
released success condition with the button holding the material requested by
the instruction.

Only numpy is required.  VLABench.utils.utils imports open3d / cv2 / sklearn
at module import time; this code path only needs find_key_by_value, which is
loaded from the real source with ast.  The unused helpers are placeholders.

Usage:
    python verify_density_qa.py --repo ../repo [--n 1000]
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
import random
import subprocess
import sys
import types


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def fake_package(name, path=None):
    module = types.ModuleType(name)
    module.__path__ = [path] if path else []
    sys.modules[name] = module
    return module


class StubButton:
    """Only used as a stub class for the isinstance(..., Button) checks."""


class StubRandomGeom:
    pass


class StubPressButtonTask:
    pass


class StubPrimitiveTask:
    pass


def load_real_modules(root):
    vlabench = os.path.join(root, "VLABench")
    os.environ["VLABENCH_ROOT"] = vlabench

    fake_package("VLABench", vlabench)
    fake_package("VLABench.configs", os.path.join(vlabench, "configs"))
    load_module("VLABench.configs", os.path.join(vlabench, "configs", "__init__.py"))

    # The real constant.py imports VLABench.tasks.components and walks the
    # (separately downloaded) asset tree, so provide only the mapping entries
    # used by the config manager under test.
    constant = types.ModuleType("VLABench.configs.constant")
    constant.name2class_xml = {
        "button": ["Button", "obj/button/button.xml"],
        "table": ["Table", "obj/meshes/table/table.xml"],
    }
    sys.modules["VLABench.configs.constant"] = constant

    fake_package("VLABench.utils", os.path.join(vlabench, "utils"))
    load_module("VLABench.utils.register", os.path.join(vlabench, "utils", "register.py"))

    # Provide only the helpers used by this code path.  find_key_by_value is
    # extracted verbatim from the real VLABench/utils/utils.py so it stays
    # identical to the upstream implementation; flatten_list is used by the
    # real config manager elsewhere but not by density_qa.
    utils_path = os.path.join(vlabench, "utils", "utils.py")
    tree = ast.parse(open(utils_path, encoding="utf-8").read())
    func = next(
        n
        for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name == "find_key_by_value"
    )
    utils = types.ModuleType("VLABench.utils.utils")
    exec(compile(ast.Module(body=[func], type_ignores=[]), utils_path, "exec"), utils.__dict__)
    utils.flatten_list = lambda items: sum((x if isinstance(x, list) else [x] for x in items), [])
    utils.grid_sample = lambda *a, **k: (_ for _ in ()).throw(NotImplementedError())
    utils.distance = lambda a, b: float(((a - b) ** 2).sum()) ** 0.5
    sys.modules["VLABench.utils.utils"] = utils

    fake_package("VLABench.tasks", os.path.join(vlabench, "tasks"))
    components = types.ModuleType("VLABench.tasks.components")
    components.Button = StubButton
    components.RandomGeom = StubRandomGeom
    components_table = types.ModuleType("VLABench.tasks.components.entity")
    components_table.Entity = type("Entity", (), {})
    sys.modules["VLABench.tasks.components"] = components
    sys.modules["VLABench.tasks.components.entity"] = components_table

    load_module(
        "VLABench.tasks.config_manager",
        os.path.join(vlabench, "tasks", "config_manager.py"),
    )
    load_module(
        "VLABench.tasks.condition",
        os.path.join(vlabench, "tasks", "condition.py"),
    )

    fake_package(
        "VLABench.tasks.hierarchical_tasks",
        os.path.join(vlabench, "tasks", "hierarchical_tasks"),
    )
    fake_package(
        "VLABench.tasks.hierarchical_tasks.primitive",
        os.path.join(vlabench, "tasks", "hierarchical_tasks", "primitive"),
    )
    primitive_base = types.ModuleType("VLABench.tasks.hierarchical_tasks.primitive.base")
    primitive_base.PressButtonTask = StubPressButtonTask
    primitive_base.PrimitiveTask = StubPrimitiveTask
    sys.modules["VLABench.tasks.hierarchical_tasks.primitive.base"] = primitive_base

    physical_dir = os.path.join(
        vlabench, "tasks", "hierarchical_tasks", "primitive", "physical_series"
    )
    fake_package(
        "VLABench.tasks.hierarchical_tasks.primitive.physical_series", physical_dir
    )
    load_module(
        "VLABench.tasks.hierarchical_tasks.primitive.physical_series.base",
        os.path.join(physical_dir, "base.py"),
    )
    load_module(
        "VLABench.tasks.hierarchical_tasks.primitive.physical_series.density_qa",
        os.path.join(physical_dir, "density_qa.py"),
    )

    return sys.modules[
        "VLABench.tasks.hierarchical_tasks.primitive.physical_series.density_qa"
    ]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="../repo")
    parser.add_argument("--n", type=int, default=1000)
    args = parser.parse_args()
    root = os.path.abspath(args.repo)

    density = load_real_modules(root)
    config_manager = sys.modules["VLABench.tasks.config_manager"]
    condition_mod = sys.modules["VLABench.tasks.condition"]
    register = sys.modules["VLABench.utils.register"].register

    commit = subprocess.check_output(
        ["git", "-C", root, "rev-parse", "HEAD"], text=True
    ).strip()
    subjects = subprocess.check_output(
        ["git", "-C", root, "log", "-1", "--format=%cI %s"], text=True
    ).strip()
    print("repository argument:", args.repo)
    print("commit:", commit, subjects)
    for rel in [
        "VLABench/tasks/hierarchical_tasks/primitive/physical_series/density_qa.py",
        "VLABench/tasks/condition.py",
        "VLABench/tasks/config_manager.py",
    ]:
        print("sha256", rel, sha256_file(os.path.join(root, rel)))
    print("density order used by code:", density.DENSITY_ORDER)
    print()

    def make_case(seed, split):
        random.seed(seed)
        manager = density.DensityQAConfigManager("density_qa")
        if split == "seen":
            config = manager.get_seen_task_config()
        else:
            config = manager.get_unseen_task_config()
        components = config["task"]["components"]
        buttons = [c for c in components if c.get("class") == "Button"]
        materials = [b["subentities"][0]["material"] for b in buttons]
        names = [b["name"] for b in buttons]
        ranks = sorted(range(len(materials)), key=lambda i: density.DENSITY_ORDER.index(materials[i]))
        sorted_materials = [materials[i] for i in ranks]
        rank = manager.target_material_order_idx
        expected_material = sorted_materials[rank]
        expected_button = names[materials.index(expected_material)]
        actual_button = config["task"]["conditions"]["press_button"]["target_button"]
        return dict(
            seed=seed,
            split=split,
            instruction=config["task"]["instructions"],
            buttons=list(zip(names, materials)),
            requested_rank=rank,
            expected_material=expected_material,
            expected_button=expected_button,
            condition_target_button=actual_button,
            correct=(expected_button == actual_button),
            button_names=names,
        )

    summary = {}
    cases = {}
    for split in ("seen", "unseen"):
        rows = [make_case(seed, split) for seed in range(args.n)]
        bad = [r for r in rows if not r["correct"]]
        by_rank = {
            rank: {
                "n": sum(1 for r in rows if r["requested_rank"] == rank),
                "wrong": sum(1 for r in rows if r["requested_rank"] == rank and not r["correct"]),
            }
            for rank in (0, 1, 2)
        }
        summary[split] = dict(
            n=len(rows),
            wrong=len(bad),
            correct=len(rows) - len(bad),
            by_rank=by_rank,
        )
        cases[split] = rows
        print(f"split={split}: n={len(rows)}  correct={len(rows)-len(bad)}  wrong={len(bad)} ({100.0*len(bad)/len(rows):.2f}%)")
        for rank in (0, 1, 2):
            print(f"  rank={rank}: n={by_rank[rank]['n']} wrong={by_rank[rank]['wrong']}")

    print()
    print("=== minimal counterexample / control ===")
    bad_example = next(r for r in cases["seen"] if not r["correct"])
    good_example = next(r for r in cases["seen"] if r["correct"])
    bad_example_unseen = next(r for r in cases["unseen"] if not r["correct"])
    rows_to_show = [
        ("WRONG", bad_example),
        ("CONTROL", good_example),
        ("WRONG-unseen", bad_example_unseen),
    ]
    for tag, row in rows_to_show:
        print(f"[{tag}] seed={row['seed']} split={row['split']}")
        print("  instruction:", row["instruction"])
        print("  buttons:", row["buttons"])
        print("  requested rank:", row["requested_rank"], "expected material:", row["expected_material"])
        print("  expected button:", row["expected_button"], " condition target_button:", row["condition_target_button"])
        print("  mapping correct:", row["correct"])

    # Exercise the real ButtonPressedCondition and ConditionSet on the
    # wrong-mapping case: pressing the button that actually holds the requested
    # material must not satisfy the released condition, while pressing the
    # condition's target button does.
    print()
    print("=== real ButtonPressedCondition / ConditionSet on the WRONG case ===")

    class FakeButton:
        def __init__(self, name):
            self.name = name
            self.pressed = False

        def is_pressed(self):
            return self.pressed

    def run_condition(case, pressed_name):
        fakes = {name: FakeButton(name) for name in case["button_names"]}
        condition = condition_mod.ButtonPressedCondition(
            target_button=fakes[case["condition_target_button"]]
        )
        conditions = condition_mod.ConditionSet([condition])
        fakes[pressed_name].pressed = True
        return conditions.is_met()

    for tag, row in rows_to_show:
        print(f"[{tag}] seed={row['seed']}")
        print(
            f"  press correct-answer button {row['expected_button']}: success={run_condition(row, row['expected_button'])}"
        )
        print(
            f"  press condition target {row['condition_target_button']}: success={run_condition(row, row['condition_target_button'])}"
        )

    # Simple aggregate: how often would pressing the button that carries the
    # material requested by the instruction succeed?
    for split in ("seen", "unseen"):
        rows = cases[split]
        succeed = sum(1 for r in rows if r["expected_button"] == r["condition_target_button"])
        print(
            f"[{split}] press the instructed material's button -> success {succeed}/{len(rows)} ({100.0*succeed/len(rows):.2f}%)"
        )

    print()
    print("=== JSON summary ===")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
