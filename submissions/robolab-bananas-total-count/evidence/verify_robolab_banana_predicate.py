#!/usr/bin/env python3
"""Offline truth-table audit of RoboLab's BananasInBinThreeTotalTask success.

This is original verification code. It reads a checkout of NVlabs/RoboLab at
commit 364f1b8888b6e15f45a87bc918f815cc5ac845ab and the Git-LFS content of the
shipped initial scene. It executes the repository's unmodified vectorized
"choose" evaluator on synthetic membership bits; it does not run Isaac Sim,
Isaac Lab, a robot policy, or any network/API call.

The membership bits are abstract, not measurements of a policy rollout:
for each of the five bananas, True means that object_in_container's per-object
test (inside the open-top bin AND gripper detached) holds.

Restricted domain: a bit sum is called a banana total only for assignments in
which every banana in the bin passes the gripper-detached check. Then the
number of True bits is the number of bananas actually in the bin. States with
a held banana still inside are NOT represented as True and are not needed for
the counterexamples; the 32-state table is not a claim about those states.
"""

import argparse
import ast
import collections
import csv
import hashlib
import itertools
import os
import re
import sys

import torch


COMMIT = "364f1b8888b6e15f45a87bc918f815cc5ac845ab"
EXPECTED_SHA256 = {
    "robolab/tasks/benchmark/bananas_in_bin_three.py":
        "4f15107dc913e3a429f8aca1f75d99b028b53c12994f8f9671cde6985ae66198",
    "robolab/tasks/benchmark/bananas_in_bin_one_more.py":
        "3380ad1107be0c08643e391719fdf101144421d4f4ad5ebd21b90dbecf6bcad2",
    "robolab/tasks/benchmark/bananas_in_crate.py":
        "634b076a8561a658e85aa25a0ad4aaf295d22807f13ffd16cc37b8b63846492a",
    "robolab/core/task/predicate_logic.py":
        "5b638321a04f46b590dc52d6671ce1c025eba92a67bc49a1fc6533b2da2e132e",
    "robolab/core/task/conditionals.py":
        "bf4b2461efc70cb2692a1278c9d18475323a1cb9765bb22a720960b557961bf4",
    "robolab/core/environments/env.py":
        "62fcdea3b50425a8972a9c40aeb2aec57a2b83b40bbbfef7e32515a5130e4eb8",
    "robolab/core/utils/termination_utils.py":
        "f505a853978c367e21034b2eaf19f3a77dcaec23288aabe62231ab6f75a2e01e",
    "robolab/eval/episode.py":
        "3adea2e4de2fd7a4b9cb20cecedf46118e09a0a5db59166fa2d0ecde4783003f",
}
SCENE_EXPECTED_SHA256 = "2a808fa6360bcfe6ad503e6c091ac11bb513154b40911196820126efd71f12c0"
IMAGE_EXPECTED_SHA256 = "a1a8eb7f900d78e3383e7ada67a9ad6297200b0627787612870c7a223a8ace78"
ALL_BANANAS = ["banana", "banana_01", "banana_02", "banana_03", "banana_04"]
# From assets/scenes/_images/bananas_5_grey_bin.png at the same commit:
# the two bananas in the bin are the two whose USD centers are within 6 cm
# of the bin center. The other three are 24-40 cm from it.
INITIAL_INSIDE = ["banana_02", "banana_04"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def parse_task(path, relpath):
    with open(path, "r", encoding="utf-8") as f:
        tree = ast.parse(f.read())
    out = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        if target.id == "success":
            call = node.value
            assert isinstance(call, ast.Call)
            out["termination_type"] = call.func.id
            out["func"] = next(
                k.value.id for k in call.keywords
                if k.arg == "func" and isinstance(k.value, ast.Name)
            )
            out["params"] = ast.literal_eval(
                next(k.value for k in call.keywords if k.arg == "params")
            )
        elif target.id == "instruction":
            out["instruction"] = ast.literal_eval(node.value)
    assert "params" in out and "instruction" in out, relpath
    assert sha256(path) == EXPECTED_SHA256[relpath], relpath
    return out


def load_vectorized_choose(root):
    """Extract the official function; strip only type annotations for Python 3.8."""
    rel = "robolab/core/task/predicate_logic.py"
    path = os.path.join(root, rel)
    assert sha256(path) == EXPECTED_SHA256[rel]
    with open(path, "r", encoding="utf-8") as f:
        tree = ast.parse(f.read())
    fn = next(
        n for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name == "evaluate_logicals_vectorized"
    )
    for node in ast.walk(fn):
        if isinstance(node, ast.arg):
            node.annotation = None
        if isinstance(node, ast.FunctionDef):
            node.returns = None
    ns = {"torch": torch}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), path, "exec"), ns)
    return ns["evaluate_logicals_vectorized"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--robolab-dir", required=True)
    ap.add_argument("--scene-file", required=True, help="Git-LFS content of bananas_5_grey_bin.usda")
    ap.add_argument("--render-file", help="optional Git-LFS content of rendered initial-state PNG")
    ap.add_argument("--table-output", help="optional path for the 32-row CSV")
    ap.add_argument("--output", help="optional path for a UTF-8/LF transcript")
    args = ap.parse_args()
    root = os.path.abspath(args.robolab_dir)
    sink = open(args.output, "w", encoding="utf-8", newline="\n") if args.output else None
    real_stdout = sys.stdout

    class Tee:
        def write(self, s):
            real_stdout.write(s)
            if sink:
                sink.write(s)

        def flush(self):
            real_stdout.flush()
            if sink:
                sink.flush()

    sys.stdout = Tee()
    try:
        print("RoboLab BananasInBinThreeTotalTask: offline success-predicate audit")
        print("Repository: https://github.com/NVlabs/RoboLab")
        print("Pinned commit:", COMMIT)
        print("Environment: Python %s, torch %s, CUDA available=%s" % (
            sys.version.split()[0], torch.__version__, torch.cuda.is_available()
        ))
        print("Execution scope: CPU truth table; no simulator, policy, or API call.")
        print("Bit definition: inside open-top bin AND gripper-detached check passes.")
        print("Restricted domain for interpreting bit totals: every banana in the bin passes gripper-detached.")
        print("Held-in-bin states are not counted as True and are not classified by this table.")
        print("\n=== Pinned source files ===")
        for rel, expected in EXPECTED_SHA256.items():
            actual = sha256(os.path.join(root, rel))
            assert actual == expected, rel
            print(actual, rel)

        three_rel = "robolab/tasks/benchmark/bananas_in_bin_three.py"
        more_rel = "robolab/tasks/benchmark/bananas_in_bin_one_more.py"
        crate_rel = "robolab/tasks/benchmark/bananas_in_crate.py"
        three = parse_task(os.path.join(root, three_rel), three_rel)
        more = parse_task(os.path.join(root, more_rel), more_rel)
        crate = parse_task(os.path.join(root, crate_rel), crate_rel)
        evaluate = load_vectorized_choose(root)

        print("\n=== Task under audit ===")
        print("Three-total default: ", repr(three["instruction"]["default"]))
        print("Three-total specific:", repr(three["instruction"]["specific"]))
        print("Success function:", three["func"])
        print("Success params:  ", three["params"])
        assert three["func"] == "object_in_container"
        assert three["params"]["logical"] == "choose"
        assert three["params"]["K"] == 1
        assert three["params"]["require_gripper_detached"] is True
        candidates = list(three["params"]["object"])
        assert candidates == ["banana", "banana_01", "banana_03"]
        print("Candidates actually counted:", candidates)
        print("Bananas omitted from predicate:", sorted(set(ALL_BANANAS) - set(candidates)))
        print("\n=== Sibling controls in the same commit ===")
        more_params = more["params"]
        print("One-more instruction:", repr(more["instruction"]["default"]))
        print("One-more success params:", more_params)
        print("Identical success params to Three-total:", more_params == three["params"])
        print("Crate instruction:", repr(crate["instruction"]["default"]))
        print("Crate success params:", crate["params"])

        print("\n=== Shipped initial scene ===")
        scene_hash = sha256(args.scene_file)
        assert scene_hash == SCENE_EXPECTED_SHA256
        print("Scene USD SHA-256:", scene_hash, "(matches repository's LFS pointer OID)")
        if args.render_file:
            image_hash = sha256(args.render_file)
            assert image_hash == IMAGE_EXPECTED_SHA256
            print("Rendered initial-state PNG SHA-256:", image_hash, "(matches LFS pointer OID)")
        with open(args.scene_file, "r", encoding="utf-8") as f:
            usd = f.read()
        positions = {}
        for name in ALL_BANANAS + ["grey_bin"]:
            match = re.search(
                r'^    def "' + re.escape(name) + r'" \(.*?\n    \{(.*?)\n    \}',
                usd, re.S | re.M,
            )
            assert match, name
            xyz = re.search(r"double3 xformOp:translate = \(([^)]+)\)", match.group(1))
            positions[name] = tuple(float(v) for v in xyz.group(1).split(","))
        bx, by, bz = positions["grey_bin"]
        print("grey_bin world-frame translate: (%.4f, %.4f, %.4f)" % (bx, by, bz))
        for name in ALL_BANANAS:
            x, y, z = positions[name]
            dist = ((x - bx) ** 2 + (y - by) ** 2) ** 0.5
            print("  %-10s (%.4f, %.4f, %.4f)  horizontal distance to bin center %.4f m" % (
                name, x, y, z, dist
            ))
        print("Rendered initial state shows 2 inside (banana_02, banana_04) and 3 outside (the candidate list).")
        print("Both inside objects are in contact_object_list and absent from the success predicate.")

        print("\n=== Exact vectorized RoboLab evaluator over all 2^5 membership states ===")
        states = list(itertools.product([False, True], repeat=5))
        columns = {
            name: torch.tensor([state[ALL_BANANAS.index(name)] for state in states], dtype=torch.bool)
            for name in candidates
        }
        predicted = evaluate([columns[name] for name in candidates], "choose", 1).tolist()
        assert len(predicted) == 32 and sum(predicted) == 12
        print("Official evaluate_logicals_vectorized returns (stacked.sum(dim=0) == N), N=1.")
        print("Predicate reduced to: exactly one of %s passes inside+gripper-detached test, regardless of banana_02/banana_04." % candidates)

        def state_label(names):
            return "{" + ",".join(names) + "}" if names else "{}"

        def find_state(inside):
            return states.index(tuple(name in inside for name in ALL_BANANAS))

        initial = set(INITIAL_INSIDE)
        assert predicted[find_state(initial)] is False
        print("Initial membership", state_label(sorted(initial)), "-> detached-inside total=2, predicate=False")
        fp = {"banana_01", "banana_02"}
        assert predicted[find_state(fp)] is True and len(fp) == 2
        print("Hypothetical counterexample membership", state_label(sorted(fp)), "-> detached-inside total=2, predicate=True")
        print("Hypothetical relocation: insert candidate banana_01 and lose original banana_04; total stays 2.")
        accepted_example = {"banana_01", "banana_02", "banana_04"}
        assert predicted[find_state(accepted_example)] is True and len(accepted_example) == 3
        print("Control: normal monotonic insertion", state_label(sorted(accepted_example)), "-> total=3, predicate=True.")

        rows = []
        counts = collections.Counter()
        outcome_counts = collections.Counter()
        for state, pred in zip(states, predicted):
            inside = {name for name, bit in zip(ALL_BANANAS, state) if bit}
            total = len(inside)
            target = total == 3
            if pred:
                counts[total] += 1
            if pred and target:
                outcome = "TP"
            elif pred and not target:
                outcome = "FP"
            elif not pred and target:
                outcome = "FN"
            else:
                outcome = "TN"
            outcome_counts[outcome] += 1
            rows.append([int(name in inside) for name in ALL_BANANAS] + [
                sum(name in inside for name in candidates),
                sum(name in inside for name in INITIAL_INSIDE),
                total, int(pred), int(target), outcome,
            ])
        assert counts == {1: 3, 2: 6, 3: 3}
        assert outcome_counts == {"TP": 3, "FP": 9, "FN": 7, "TN": 13}
        print("\nReported-success states: %d of 32" % sum(predicted))
        print("Detached-inside total histogram among accepted states (restricted domain):", dict(sorted(counts.items())))
        print("Target is detached-inside total == 3 (10 of 32 states in the restricted domain):")
        print("  TP=%d, FP=%d, FN=%d, TN=%d" % tuple(outcome_counts[k] for k in ("TP", "FP", "FN", "TN")))
        print("False positives: 3 states have only 1 detached-inside banana; 6 states have only 2.")
        print("False negatives: all 7 rejected target states have 3 detached-inside bananas (6 have two candidates; 1 has all three).")
        print("\nConclusion: in the public code version, this task's success term ignores the two initially present bananas.")
        print("This is a code-level statement, not proof of which commit/protocol produced the paper's table numbers.")
        print("It does not measure how often any reported policy reached an invalid accepted state while unfrozen after step 2.")
        if args.table_output:
            with open(args.table_output, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow([name + "_detached_inside" for name in ALL_BANANAS] + [
                    "candidates_detached_inside", "initial_occupants_detached_inside",
                    "detached_inside_total", "predicate_success", "target_total_exactly_3", "outcome_vs_target",
                ])
                w.writerows(rows)
            print("Wrote 32-state CSV:", os.path.basename(args.table_output))
    finally:
        sys.stdout = real_stdout
        if sink:
            sink.close()


if __name__ == "__main__":
    main()
