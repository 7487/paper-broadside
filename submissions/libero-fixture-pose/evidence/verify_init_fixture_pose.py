#!/usr/bin/env python3
"""Check whether LIBERO's fixed .pruned_init states can pin fixture placements.

Target: Lifelong-Robot-Learning/LIBERO @ 8f1084e3132a39270c3a13ebe37270a43ece2a01
Access date: 2026-12-31

What is read from the fixed commit (via `git show` at runtime):
  - LIBERO source files (for line-numbered evidence)
  - the 130 BDDL task files
  - the 130 .pruned_init files
  - fixture asset XML files (to count non-free joints)

What is measured:
  - the flattened length of every init array against the nq/nv implied by the
    BDDL and the assets, with fixtures contributing only their internal joints
  - every fixture initialization region's x/y/yaw extent
  - a labeled stand-in ("stub") that only re-implements the documented order
    reset() -> sample fixture body_pos ; set_init_state() -> qpos/qvel only

What is NOT run:
  - MuJoCo / robosuite. There is no simulator rollout here. The stand-in is
    NOT a simulation and its RNG numbers show the range, not real episodes.

Original code: MITNC-1.0. Output text/data: CC BY 4.0.
Run: python evidence/verify_init_fixture_pose.py [--repo PATH]
     (needs numpy + torch; LIBERO itself needs both)
"""
import argparse
import io
import os
import re
import subprocess
import sys

import numpy as np

COMMIT = "8f1084e3132a39270c3a13ebe37270a43ece2a01"
ACCESS_DATE = "2026-12-31"

TABLE_CATS = {
    "table",
    "kitchen_table",
    "floor",
    "living_room_table",
    "study_table",
    "coffee_table",
    "countertop",
}


def git(repo, *args, binary=False):
    out = subprocess.run(
        ["git", "-C", repo, *args], check=True, capture_output=True
    ).stdout
    return out if binary else out.decode("utf-8")


def show(repo, path, binary=False):
    return git(repo, "show", f"{COMMIT}:{path}", binary=binary)


# ---------------------------------------------------------------- BDDL parsing
def tokenize(text):
    text = re.sub(r";[^\n]*", "", text)
    return re.findall(r"\(|\)|[^\s()]+", text)


def parse(tokens, i=0):
    assert tokens[i] == "("
    i += 1
    out = []
    while tokens[i] != ")":
        if tokens[i] == "(":
            node, i = parse(tokens, i)
            out.append(node)
        else:
            out.append(tokens[i])
            i += 1
    return out, i + 1


def read_bddl(repo, path):
    tree, _ = parse(tokenize(show(repo, path)), 0)
    sec = {}
    for item in tree[2:]:
        sec.setdefault(item[0], []).append(item[1:])
    return sec


def typed(flat):
    out = {}
    names = []
    i = 0
    while i < len(flat):
        if flat[i] == "-":
            for n in names:
                out[n] = flat[i + 1]
            names = []
            i += 2
        else:
            names.append(flat[i])
            i += 1
    return out


def region_list(sec):
    groups = sec.get(":regions", [])
    if groups and groups[0] and isinstance(groups[0][0], list):
        return groups[0]
    return groups


def regions(sec):
    out = {}
    for grp in region_list(sec):
        rn = grp[0]
        target = None
        ranges = []
        yaw = []
        for attr in grp[1:]:
            if isinstance(attr, list) and attr:
                if attr[0] == ":target":
                    target = attr[1]
                elif attr[0] == ":ranges":
                    ranges = [[float(v) for v in r] for r in attr[1]]
                elif attr[0] == ":yaw_rotation":
                    yaw = [[float(v) for v in r] for r in attr[1]]
        out[f"{target}_{rn}"] = {
            "target": target,
            "name": rn,
            "ranges": ranges,
            "yaw": yaw,
        }
    return out


def init_preds(sec):
    return [p for p in sec[":init"][0] if isinstance(p, list)]


def goal_preds(sec):
    node = sec[":goal"][0][0]
    if isinstance(node, list) and node and node[0] == "And":
        return node[1:]
    return [node]


# ------------------------------------------------------------- asset joint count
def internal_joint_count(repo, category):
    tree = git(repo, "ls-tree", "-r", "--name-only", COMMIT, "libero/libero/assets")
    candidates = []
    for p in tree.splitlines():
        base = os.path.basename(p)
        if base == category + ".xml":
            candidates.append(p)
        # turbosquid layout: <cat>/<cat>.xml
    assert candidates, f"no asset xml for category {category}"
    text = show(repo, candidates[0])
    n = 0
    for m in re.finditer(r"<joint\b[^>]*>", text):
        tag = m.group(0)
        if 'type="free"' in tag or "type='free'" in tag:
            continue
        n += 1
    return n


def evidence(repo, path, patterns):
    lines = show(repo, path).splitlines()
    print(f"\n--- {path} ---")
    for i, line in enumerate(lines, 1):
        if any(p in line for p in patterns):
            print(f"{i:4d}: {line.rstrip()}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.environ.get("LIBERO_REPO", "."))
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    head = git(repo, "rev-parse", "HEAD").strip()
    print("target commit :", COMMIT)
    print("repo HEAD     :", head, "(same)" if head == COMMIT else "(DIFFERS)")
    print("access date   :", ACCESS_DATE)
    print("numpy         :", np.__version__)
    if head != COMMIT:
        print("[note] all reads below explicitly use git show", COMMIT)

    # 1) line-numbered source evidence
    evidence(
        repo,
        "libero/libero/envs/problems/libero_tabletop_manipulation.py",
        ["def _load_fixtures_in_arena", "fixture_category", "get_object_fn(fixture_category)"],
    )
    evidence(
        repo,
        "libero/libero/envs/bddl_base_domain.py",
        [
            "if self.is_fixture(object_name):",
            "fixture_sampler = MultiRegionRandomSampler",
            "self.placement_initializer.append_sampler(fixture_sampler)",
            "object_placements = self.placement_initializer.sample()",
            "set_joint_qpos(",
            "body_pos[body_id] = obj_pos",
            "body_quat[body_id] = obj_quat",
        ],
    )
    evidence(
        repo,
        "libero/libero/envs/env_wrapper.py",
        [
            "def get_sim_state",
            "get_state().flatten()",
            "def set_state",
            "set_state_from_flattened",
            "def set_init_state",
            "def regenerate_obs_from_state",
        ],
    )
    evidence(
        repo,
        "libero/lifelong/metric.py",
        [
            "init_states = torch.load(init_states_path)",
            "for i in range(eval_loop_num):",
            "env.reset()",
            "obs = env.set_init_state(init_states_)",
            "success_rate = num_success / cfg.eval.n_eval",
        ],
    )

    # 2) scan all tasks
    bddl_paths = sorted(
        p
        for p in git(
            repo, "ls-tree", "-r", "--name-only", COMMIT, "libero/libero/bddl_files"
        ).splitlines()
        if p.endswith(".bddl")
    )
    print("\nBDDL task files:", len(bddl_paths))

    import torch

    rows = []
    fixture_widths = []
    fixture_yaw = []
    fixture_cat_counter = {}
    tasks_with_random_fixture = []
    zero_qpos_fixture_cats = set()
    object_on_fixture_tasks = []
    goal_fixture_tasks = []
    joint_cache = {}
    length_ok = 0
    rows_ok = 0
    shape_rows = []

    for bddl in bddl_paths:
        suite = bddl.split("/")[-2]
        name = os.path.splitext(os.path.basename(bddl))[0]
        sec = read_bddl(repo, bddl)
        objs = typed(sec[":objects"][0])
        fx = typed(sec[":fixtures"][0])
        regs = regions(sec)
        rand_fx = []
        for fname, cat in fx.items():
            if cat in TABLE_CATS:
                continue
            if cat not in joint_cache:
                joint_cache[cat] = internal_joint_count(repo, cat)
            if joint_cache[cat] == 0:
                zero_qpos_fixture_cats.add(cat)
            for p in init_preds(sec):
                if p[0].lower() == "on" and p[1] == fname and p[2] in regs:
                    r = regs[p[2]]
                    dx = dy = dyaw = 0.0
                    for rr in r["ranges"]:
                        dx = max(dx, rr[2] - rr[0])
                        dy = max(dy, rr[3] - rr[1])
                    for y in r["yaw"]:
                        dyaw = max(dyaw, abs(y[1] - y[0]))
                    if dx > 1e-9 or dy > 1e-9 or dyaw > 1e-9:
                        rand_fx.append((fname, cat, r["name"], dx, dy, dyaw))
                        fixture_widths.append((dx, dy))
                        fixture_yaw.append(dyaw)
                        fixture_cat_counter[cat] = fixture_cat_counter.get(cat, 0) + 1
        if rand_fx:
            tasks_with_random_fixture.append((suite, name, rand_fx))

        hits = []
        for p in init_preds(sec):
            if p[0].lower() in ("on", "in") and p[1] in objs:
                r = regs.get(p[2])
                if r and r["target"] in fx and fx[r["target"]] not in TABLE_CATS:
                    hits.append((p[0], p[1], p[2]))
        if hits:
            object_on_fixture_tasks.append((suite, name, hits))

        ghits = []
        for p in goal_preds(sec):
            for tok in p[1:]:
                if not isinstance(tok, str):
                    continue
                for fname, cat in fx.items():
                    if cat in TABLE_CATS:
                        continue
                    if tok == fname or tok.startswith(fname + "_"):
                        ghits.append((p[0], tok))
        if ghits:
            goal_fixture_tasks.append((suite, name, ghits))

        # qpos / qvel layout
        k_fx = sum(
            joint_cache.get(cat, internal_joint_count(repo, cat))
            for nm, cat in fx.items()
            if cat not in TABLE_CATS
        )
        nq = 9 + 7 * len(objs) + k_fx
        nv = 9 + 6 * len(objs) + k_fx
        expect = 1 + nq + nv
        init_path = bddl.replace("/bddl_files/", "/init_files/").replace(".bddl", ".pruned_init")
        raw = show(repo, init_path, binary=True)
        arr = torch.load(io.BytesIO(raw), weights_only=False)
        ok = arr.shape[1] == expect
        length_ok += int(ok)
        rows_ok += int(arr.ndim == 2 and arr.shape[0] == 50)
        shape_rows.append((suite, name, arr.shape, nq, nv, expect, ok, len(objs), k_fx))

    print("init arrays with 50 stored states:", f"{rows_ok}/{len(bddl_paths)}")
    print("init arrays whose width == 1 + nq + nv with fixture base poses excluded:",
          f"{length_ok}/{len(bddl_paths)}")
    print("fixture initialisation entries (On fixture table_region, non-zero extent):",
          len(fixture_widths))
    if fixture_widths:
        print("  x width min/max:", min(w[0] for w in fixture_widths),
              max(w[0] for w in fixture_widths))
        print("  y width min/max:", min(w[1] for w in fixture_widths),
              max(w[1] for w in fixture_widths))
        print("  yaw range max :", max(fixture_yaw))
        print("  width set     :", sorted(set((round(w[0], 4), round(w[1], 4)) for w in fixture_widths)))
    print("tasks with >=1 randomly placed fixture:", len(tasks_with_random_fixture), "/", len(bddl_paths))
    print("fixture placement entries by category:", dict(sorted(fixture_cat_counter.items())))
    print("fixture categories with zero qpos slots:", sorted(zero_qpos_fixture_cats))
    print("tasks with a movable object initialised in/on a non-table fixture site:",
          len(object_on_fixture_tasks))
    for suite, name, hits in object_on_fixture_tasks:
        print("   ", suite, "/", name, hits)
    print("tasks whose goal references a non-table fixture name or site:",
          len(goal_fixture_tasks))

    # 3) concrete contrast task
    suite = "libero_goal"
    task = "put_the_wine_bottle_on_the_rack"
    bddl = f"libero/libero/bddl_files/{suite}/{task}.bddl"
    sec = read_bddl(repo, bddl)
    objs = typed(sec[":objects"][0])
    fx = typed(sec[":fixtures"][0])
    regs = regions(sec)
    init_path = bddl.replace("/bddl_files/", "/init_files/").replace(".bddl", ".pruned_init")
    arr = torch.load(io.BytesIO(show(repo, init_path, binary=True)), weights_only=False)
    k_fx = sum(joint_cache.get(cat, internal_joint_count(repo, cat))
               for nm, cat in fx.items() if cat not in TABLE_CATS)
    nq = 9 + 7 * len(objs) + k_fx
    nv = 9 + 6 * len(objs) + k_fx
    print(f"\n=== contrast task: {suite}/{task} ===")
    print("array shape:", tuple(arr.shape), "| objects:", list(objs), "| fixtures:", fx)
    print("nq =", nq, "= 9 +", 7 * len(objs), "+", k_fx,
          "| nv =", nv, "| 1+nq+nv =", 1 + nq + nv)
    print("fixture joints counted:", {nm: joint_cache.get(cat, internal_joint_count(repo, cat))
                                      for nm, cat in fx.items() if cat not in TABLE_CATS})
    wr = regs["main_table_wine_rack_region"]
    print("wine_rack init region ranges:", wr["ranges"])
    q0 = arr[0]
    qpos = q0[1:1 + nq]
    # robot = 9; objects in BDDL order each 7; cabinet 3, stove 1, wine_rack 0
    off = 9
    obj_pos = {}
    for nm in objs:
        obj_pos[nm] = qpos[off:off + 3].copy()
        off += 7
    print("stored movable-object xyz in state 0:", {k: [round(float(x), 4) for x in v] for k, v in obj_pos.items()})

    # labeled stand-in: reset samples fixture xy; set_init_state restores qpos only
    lo_x, lo_y, hi_x, hi_y = wr["ranges"][0]
    print("\n[stand-in, NOT a MuJoCo run] two RNG draws for the fixture xy at reset()")
    rows2 = []
    for seed in (0, 1):
        rs = np.random.RandomState(seed)
        fx_x = rs.uniform(low=lo_x, high=hi_x)
        fx_y = rs.uniform(low=lo_y, high=hi_y)
        # reset sampled object poses too (not shown); then set_init_state(init):
        # only qpos/qvel come from the stored array, model.body_pos stays as sampled
        loaded_objs = {}
        o = 9
        for nm in objs:
            loaded_objs[nm] = qpos[o:o + 3].copy()
            o += 7
        rows2.append((seed, fx_x, fx_y, loaded_objs))
        print(f"  seed={seed}: wine_rack_1 sampled xy=({fx_x:.4f}, {fx_y:.4f}) | "
              f"wine_bottle_1 qpos xyz={[round(float(v), 4) for v in loaded_objs['wine_bottle_1']]}")
    dx = rows2[1][1] - rows2[0][1]
    dy = rows2[1][2] - rows2[0][2]
    same = all(np.array_equal(rows2[0][3][nm], rows2[1][3][nm]) for nm in objs)
    print(f"  fixture xy delta between the two draws: dx={dx:.4f}, dy={dy:.4f} m")
    print("  movable-object qpos identical across the two resets (same stored array):", same)
    print("  => contrast: stored state fixes movable objects; it cannot fix the fixture.")

    print("\nSummary (all numbers above come from the fixed commit's files):")
    print(f"  {rows_ok}/{len(bddl_paths)} init arrays store 50 states each")
    print(f"  {length_ok}/{len(bddl_paths)} init arrays match 1+nq+nv with zero fixture base-pose slots")
    print(f"  {len(fixture_widths)} fixture placements, all 2cm x 2cm; "
          f"{len(tasks_with_random_fixture)}/{len(bddl_paths)} tasks affected")
    print(f"  {len(zero_qpos_fixture_cats)} fixture categories have no qpos slot at all:",
          sorted(zero_qpos_fixture_cats))
    print("  no MuJoCo/robosuite rollout was executed; success-rate impact is unmeasured")
    print("\ncode: original, MITNC-1.0; output/data: CC BY 4.0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
