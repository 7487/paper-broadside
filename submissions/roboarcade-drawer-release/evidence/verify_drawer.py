#!/usr/bin/env python3
"""Run RoboARCade's real success/evaluate code on a held drawer handle."""
import json
import os
import pathlib
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
REPO = pathlib.Path(os.environ.get("ROBOARCADE_REPO", HERE / "repo")).expanduser().resolve()
sys.path.insert(0, str(REPO))

# Import-only stub. joint_in reads qpos/jnt_range and never calls MuJoCo.
mujoco = types.ModuleType("mujoco")
mujoco.MjSpec = object
sys.modules["mujoco"] = mujoco

from core import grade_episode
from core.tasks import task_module

TASK = "open_middle_drawer_halfway"
spec = json.loads((REPO / "tasks" / TASK / "task.json").read_text(encoding="utf-8"))
print("instruction:", spec["language"])
print("success:", json.dumps(spec["success"], ensure_ascii=False))
print("success predicates:", grade_episode.predicate_names(spec["success"]))
print("subtasks:", [x.label for x in task_module(TASK, "grade").subtasks()])
assert grade_episode.predicate_names(spec["success"]) == ["joint_in"]
assert "robot_clear" not in json.dumps(spec["success"])

class Joint:
    id = 0
    qposadr = [0]
    jnt_limited = True
    jnt_range = (-0.3, 0.2)

class Model:
    jnt_limited = [True]
    jnt_range = [(-0.3, 0.2)]
    def joint(self, name):
        assert name == "wooden_cabinet_1_middle_level"
        return Joint()

class Data:
    def __init__(self, q):
        self.qpos = [q]

class FakeEnv:
    def __init__(self, q, grasping):
        self.model = Model()
        self.data = Data(q)
        self.control_freq = 20
        self.spec = spec
        self.task = TASK
        self.robot_grasping = grasping
        self.robot_contact = {"wooden_cabinet_1_middle_handle"}

def run(q, grasping, label):
    env = FakeEnv(q, grasping)
    scene = grade_episode.Scene(env)
    became_true = None
    for frame in range(1, 21):
        scene.frame = frame
        scene.step = frame
        if scene.success() and became_true is None:
            became_true = frame
    verdict = grade_episode.evaluate(task_module(TASK, "grade"), [scene], False)
    print(
        f"{label}: qpos={q} robot_grasping={grasping} "
        f"success_after_frames={became_true} score={verdict['score']} solved={verdict['solved']}"
    )
    return became_true, verdict

n1, v1 = run(-0.12, True, "CONTROL outside range, still grasping")
n2, v2 = run(-0.08, True, "TARGET middle, still grasping")
n3, v3 = run(-0.08, False, "CONTROL same joint, released")
assert n1 is None and v1["score"] == 0.0 and v1["solved"] is False
assert n2 == 10 and v2["score"] == 1.0 and v2["solved"] is True
assert n3 == 10 and v3["score"] == 1.0 and v3["solved"] is True
print("\nPASS: the predicate and evaluator give 1.0 after 0.5 s at qpos=-0.08 whether or not the robot is grasping.")
