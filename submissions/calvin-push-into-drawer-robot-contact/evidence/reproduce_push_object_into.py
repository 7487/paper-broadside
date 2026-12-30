#!/usr/bin/env python3
"""Reproduce Tasks.push_object_into robot_uid type-mismatch in CALVIN calvin_env.

Fetches (or reads locally via --tasks-py) calvin_env/envs/tasks.py at pinned commit
1431a46bd36bde5903fb6345e68b5ccc30def666, verifies its SHA-256, extracts the
exact Tasks.push_object_into method via AST (without importing pybullet/scipy),
and compares it against a contact check that matches sibling methods in tasks.py.

Usage:
  python3 reproduce_push_object_into.py
  python3 reproduce_push_object_into.py --tasks-py /path/to/tasks.py
  python3 reproduce_push_object_into.py --tasks-py /path/to/tasks.py --json-out repro_output.json
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
import urllib.request

PINNED_COMMIT = "1431a46bd36bde5903fb6345e68b5ccc30def666"
PINNED_URL = (
    f"https://raw.githubusercontent.com/mees/calvin_env/{PINNED_COMMIT}/"
    "calvin_env/envs/tasks.py"
)
EXPECTED_SHA256 = "bca84af6249b2fd2404d1bd17318c7f3cf640acc329d3a26306b29149fc00e1a"


def load_tasks_source(tasks_py: str | None) -> tuple[str, str]:
    if tasks_py:
        with open(tasks_py, "rb") as f:
            raw = f.read()
        source = tasks_py
    else:
        with urllib.request.urlopen(PINNED_URL, timeout=30) as resp:
            raw = resp.read()
        source = PINNED_URL
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(
            f"SHA-256 mismatch for {source}: got {digest}, expected {EXPECTED_SHA256}"
        )
    return raw.decode("utf-8"), digest


def extract_push_object_into(src: str):
    tree = ast.parse(src)
    method_node = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "Tasks":
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == "push_object_into":
                    method_node = item
                    break
    if method_node is None:
        raise RuntimeError("Tasks.push_object_into not found")

    class _DummyListConfig(list):
        pass

    class Tasks:
        pass

    ns: dict = {"ListConfig": _DummyListConfig, "Tasks": Tasks}
    # Compile as standalone function (strip @staticmethod decorator for direct exec)
    fn_node = ast.FunctionDef(
        name=method_node.name,
        args=method_node.args,
        body=method_node.body,
        decorator_list=[],
        returns=method_node.returns,
    )
    ast.fix_missing_locations(fn_node)
    exec(compile(ast.Module(body=[fn_node], type_ignores=[]), "<tasks.py>", "exec"), ns)
    Tasks.push_object_into = staticmethod(ns["push_object_into"])
    return Tasks.push_object_into, method_node.lineno, method_node.end_lineno


def fixed_push_object_into(
    obj_name, src_body, src_link, dest_body, dest_link, start_info=None, end_info=None
):
    """Reference check comparing robot_uid (int) against contact body UIDs (c[2])."""
    if isinstance(obj_name, list):
        return any(
            fixed_push_object_into(
                ob, src_body, src_link, dest_body, dest_link, start_info, end_info
            )
            for ob in obj_name
        )
    robot_uid = start_info["robot_info"]["uid"]

    src_uid = start_info["scene_info"]["fixed_objects"][src_body]["uid"]
    src_link_id = start_info["scene_info"]["fixed_objects"][src_body]["links"][src_link]
    dest_uid = end_info["scene_info"]["fixed_objects"][dest_body]["uid"]
    dest_link_id = end_info["scene_info"]["fixed_objects"][dest_body]["links"][dest_link]

    start_raw = start_info["scene_info"]["movable_objects"][obj_name]["contacts"]
    end_raw = end_info["scene_info"]["movable_objects"][obj_name]["contacts"]
    start_body_uids = {c[2] for c in start_raw}
    end_body_uids = {c[2] for c in end_raw}
    start_contacts = {(c[2], c[4]) for c in start_raw}
    end_contacts = {(c[2], c[4]) for c in end_raw}
    return (
        robot_uid not in (start_body_uids | end_body_uids)
        and len(start_contacts) == 1
        and (src_uid, src_link_id) in start_contacts
        and (dest_uid, dest_link_id) in end_contacts
    )


def contact_tuple(body_a: int, body_b: int, link_a: int, link_b: int) -> tuple:
    """Minimal PyBullet getContactPoints tuple layout (indices 2=bodyUniqueIdB, 4=linkIndexB)."""
    return (0, body_a, body_b, link_a, link_b)


def make_info(
    robot_uid: int,
    table_uid: int,
    block_contacts: dict[str, list[tuple]],
) -> dict:
    links = {"base_link": -1, "drawer_link": 3}
    return {
        "robot_info": {"uid": robot_uid},
        "scene_info": {
            "fixed_objects": {"table": {"uid": table_uid, "links": links}},
            "movable_objects": {
                name: {"contacts": contacts} for name, contacts in block_contacts.items()
            },
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-py", default=None, help="Local path to calvin_env/envs/tasks.py")
    parser.add_argument("--json-out", default=None, help="Optional path to save JSON results")
    args = parser.parse_args()

    src, sha256 = load_tasks_source(args.tasks_py)
    orig_fn, start_line, end_line = extract_push_object_into(src)

    # Arbitrary distinct PyBullet bodyUniqueId integers
    ROBOT_UID = 0
    TABLE_UID = 1
    RED_UID, BLUE_UID, PINK_UID = 3, 4, 5
    FINGER_LINK = 10
    BASE_LINK = -1
    DRAWER_LINK = 3
    BLOCKS = ["block_red", "block_blue", "block_pink"]

    def idle_blue_pink():
        return {
            "block_blue": [contact_tuple(BLUE_UID, TABLE_UID, -1, 6)],
            "block_pink": [contact_tuple(PINK_UID, TABLE_UID, -1, 6)],
        }

    cases = [
        {
            "name": "valid_push_released",
            "description": "Starts touching only table/base_link; ends touching only table/drawer_link.",
            "start": [contact_tuple(RED_UID, TABLE_UID, -1, BASE_LINK)],
            "end": [contact_tuple(RED_UID, TABLE_UID, -1, DRAWER_LINK)],
        },
        {
            "name": "robot_still_holding_at_end",
            "description": "Starts touching only table/base_link; ends touching both table/drawer_link and robot finger.",
            "start": [contact_tuple(RED_UID, TABLE_UID, -1, BASE_LINK)],
            "end": [
                contact_tuple(RED_UID, TABLE_UID, -1, DRAWER_LINK),
                contact_tuple(RED_UID, ROBOT_UID, -1, FINGER_LINK),
            ],
        },
        {
            "name": "robot_holding_and_still_touching_table_at_end",
            "description": "Starts touching only table/base_link; ends touching table/drawer_link, table/base_link, and robot finger.",
            "start": [contact_tuple(RED_UID, TABLE_UID, -1, BASE_LINK)],
            "end": [
                contact_tuple(RED_UID, TABLE_UID, -1, DRAWER_LINK),
                contact_tuple(RED_UID, TABLE_UID, -1, BASE_LINK),
                contact_tuple(RED_UID, ROBOT_UID, -1, FINGER_LINK),
            ],
        },
        {
            "name": "robot_touching_at_start_and_end",
            "description": "Starts touching table/base_link and robot finger; ends touching table/drawer_link and robot finger.",
            "start": [
                contact_tuple(RED_UID, TABLE_UID, -1, BASE_LINK),
                contact_tuple(RED_UID, ROBOT_UID, -1, FINGER_LINK),
            ],
            "end": [
                contact_tuple(RED_UID, TABLE_UID, -1, DRAWER_LINK),
                contact_tuple(RED_UID, ROBOT_UID, -1, FINGER_LINK),
            ],
        },
        {
            "name": "still_touching_table_no_robot_at_end",
            "description": "Starts touching only table/base_link; ends touching both table/drawer_link and table/base_link (no robot contact).",
            "start": [contact_tuple(RED_UID, TABLE_UID, -1, BASE_LINK)],
            "end": [
                contact_tuple(RED_UID, TABLE_UID, -1, DRAWER_LINK),
                contact_tuple(RED_UID, TABLE_UID, -1, BASE_LINK),
            ],
        },
    ]

    results = []
    for case in cases:
        s_blocks = {"block_red": case["start"], **idle_blue_pink()}
        e_blocks = {"block_red": case["end"], **idle_blue_pink()}
        s_info = make_info(ROBOT_UID, TABLE_UID, s_blocks)
        e_info = make_info(ROBOT_UID, TABLE_UID, e_blocks)
        orig_out = orig_fn(BLOCKS, "table", "base_link", "table", "drawer_link", s_info, e_info)
        fixed_out = fixed_push_object_into(
            BLOCKS, "table", "base_link", "table", "drawer_link", s_info, e_info
        )
        results.append(
            {
                "name": case["name"],
                "description": case["description"],
                "start_contacts_body_link": [(c[2], c[4]) for c in case["start"]],
                "end_contacts_body_link": [(c[2], c[4]) for c in case["end"]],
                "original_result": bool(orig_out),
                "fixed_robot_uid_result": bool(fixed_out),
            }
        )

    # Also directly show why `robot_uid not in start_contacts | end_contacts` is tautologically True
    sample_set = {(ROBOT_UID, FINGER_LINK), (TABLE_UID, DRAWER_LINK)}
    tautology_demo = {
        "robot_uid": ROBOT_UID,
        "robot_uid_type": type(ROBOT_UID).__name__,
        "contacts_set": [list(x) for x in sorted(sample_set)],
        "robot_uid_not_in_tuple_set": ROBOT_UID not in sample_set,
        "robot_uid_not_in_body_uid_set": ROBOT_UID not in {u for u, _ in sample_set},
    }

    report = {
        "calvin_env_commit": PINNED_COMMIT,
        "tasks_py_sha256": sha256,
        "push_object_into_lines": [start_line, end_line],
        "python_version": sys.version.split()[0],
        "tautology_demo": tautology_demo,
        "cases": results,
    }

    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
            f.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
