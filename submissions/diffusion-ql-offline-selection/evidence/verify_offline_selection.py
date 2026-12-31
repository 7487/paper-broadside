#!/usr/bin/env python3
"""Verification script for Diffusion-QL offline model selection (main.py:133-144).

Target paper:
  Diffusion Policies as an Expressive Policy Class for Offline Reinforcement Learning
  (Wang, Hunt & Zhou, ICLR 2023, arXiv:2208.06193v3)
Target repository commit:
  https://github.com/Zhendong-Wang/Diffusion-Policies-for-Offline-RL
  commit d871f5c6b4a3a3a19a10c662a54f32d5819dfcdb

Usage:
  1) Standalone (pure Python 3.9+ or with NumPy if installed):
       python verify_offline_selection.py
  2) Direct upstream source execution (reads main.py and utils/utils.py from a
     local checkout of the pinned commit, verifies SHA-256 digests, and executes
     main.py:134-141 and utils/utils.py:170-184 verbatim):
       python verify_offline_selection.py --repo-dir /path/to/Diffusion-Policies-for-Offline-RL
  3) Optionally write machine-readable summary JSON:
       python verify_offline_selection.py --json results.json

License: MITNC-1.0 (No Claude)
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import itertools
import json
import pathlib
import sys
import types
from collections import Counter
from typing import Any

try:
    import numpy as np  # type: ignore

    HAS_NUMPY = True
    NUMPY_VERSION = getattr(np, "__version__", "unknown")
except ImportError:
    np = None
    HAS_NUMPY = False
    NUMPY_VERSION = None

PINNED_COMMIT = "d871f5c6b4a3a3a19a10c662a54f32d5819dfcdb"
EXPECTED_MAIN_SHA256 = (
    "4a525e806440c4f1ea5dede0016e5b9660f657fd13ab828afb5d8409d77184ac"
)
EXPECTED_UTILS_SHA256 = (
    "465b4114c464238a1852bfd57fa46aa089560a21e3914a6db9293e6295d069a4"
)

# Pinned hyperparameters table summary from main.py:17-38 (for standalone mode).
PINNED_TASK_TOP_K: dict[str, dict[str, int]] = {
    "halfcheetah-medium-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 1},
    "hopper-medium-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 2},
    "walker2d-medium-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 1},
    "halfcheetah-medium-replay-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 0},
    "hopper-medium-replay-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 2},
    "walker2d-medium-replay-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 1},
    "halfcheetah-medium-expert-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 0},
    "hopper-medium-expert-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 2},
    "walker2d-medium-expert-v2": {"eval_freq": 50, "num_epochs": 2000, "top_k": 1},
    "antmaze-umaze-v0": {"eval_freq": 50, "num_epochs": 1000, "top_k": 2},
    "antmaze-umaze-diverse-v0": {"eval_freq": 50, "num_epochs": 1000, "top_k": 2},
    "antmaze-medium-play-v0": {"eval_freq": 50, "num_epochs": 1000, "top_k": 1},
    "antmaze-medium-diverse-v0": {"eval_freq": 50, "num_epochs": 1000, "top_k": 1},
    "antmaze-large-play-v0": {"eval_freq": 50, "num_epochs": 1000, "top_k": 2},
    "antmaze-large-diverse-v0": {"eval_freq": 50, "num_epochs": 1000, "top_k": 1},
    "pen-human-v1": {"eval_freq": 50, "num_epochs": 1000, "top_k": 2},
    "pen-cloned-v1": {"eval_freq": 50, "num_epochs": 1000, "top_k": 2},
    "kitchen-complete-v0": {"eval_freq": 50, "num_epochs": 250, "top_k": 2},
    "kitchen-partial-v0": {"eval_freq": 50, "num_epochs": 1000, "top_k": 2},
    "kitchen-mixed-v0": {"eval_freq": 50, "num_epochs": 1000, "top_k": 0},
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pure_argsort(values: list[float]) -> list[int]:
    """Stable ascending argsort matching NumPy on distinct floats."""
    return sorted(range(len(values)), key=lambda idx: values[idx])


def make_evaluations(
    bc_losses: list[float],
    norm_scores: list[float] | None = None,
    eval_freq: int = 50,
) -> list[list[float]]:
    """Construct evaluation rows matching main.py:103-106 schema.

    Columns:
      [0] eval_res, [1] eval_res_std, [2] eval_norm_res, [3] eval_norm_res_std,
      [4] bc_loss,  [5] ql_loss,      [6] actor_loss,    [7] critic_loss,
      [8] curr_epoch
    """
    if norm_scores is None:
        norm_scores = [10.0 * (i + 1) for i in range(len(bc_losses))]
    return [
        [
            float(score),
            1.0,
            float(score),
            1.0,
            float(loss),
            0.0,
            float(loss),
            0.0,
            float(eval_freq * (i + 1)),
        ]
        for i, (loss, score) in enumerate(zip(bc_losses, norm_scores))
    ]


class StandaloneEarlyStopping:
    """Independent mirror of utils/utils.py:170-184 for standalone execution."""

    def __init__(self, tolerance: int = 5, min_delta: float = 0.0) -> None:
        self.tolerance = tolerance
        self.min_delta = min_delta
        self.counter = 0
        self.early_stop = False

    def __call__(self, train_loss: float, validation_loss: float) -> bool:
        if (validation_loss - train_loss) > self.min_delta:
            self.counter += 1
            if self.counter >= self.tolerance:
                return True
        else:
            self.counter = 0
        return False


def load_upstream_hooks(repo_dir: pathlib.Path) -> dict[str, Any]:
    """Load, hash-verify, and extract upstream main.py:134-141 & EarlyStopping."""
    if not HAS_NUMPY:
        raise RuntimeError("--repo-dir direct execution requires NumPy to run main.py.")

    main_path = repo_dir / "main.py"
    utils_path = repo_dir / "utils" / "utils.py"
    main_src = main_path.read_text(encoding="utf-8")
    utils_src = utils_path.read_text(encoding="utf-8")

    main_hash = sha256_text(main_src)
    utils_hash = sha256_text(utils_src)
    if main_hash != EXPECTED_MAIN_SHA256:
        raise ValueError(
            f"main.py sha256 mismatch: got {main_hash}, expected {EXPECTED_MAIN_SHA256}"
        )
    if utils_hash != EXPECTED_UTILS_SHA256:
        raise ValueError(
            f"utils/utils.py sha256 mismatch: got {utils_hash}, expected {EXPECTED_UTILS_SHA256}"
        )

    # Extract hyperparameters dict from main.py AST
    tree = ast.parse(main_src)
    hparams = None
    hparams_span = None
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == "hyperparameters"
        ):
            hparams = ast.literal_eval(node.value)
            hparams_span = (node.lineno, node.end_lineno)
            break
    assert hparams is not None

    # Extract EarlyStopping class verbatim from utils/utils.py AST
    utree = ast.parse(utils_src)
    es_cls = None
    es_span = None
    for node in utree.body:
        if isinstance(node, ast.ClassDef) and node.name == "EarlyStopping":
            seg = ast.get_source_segment(utils_src, node)
            assert seg is not None
            ns: dict[str, Any] = {}
            exec(seg, ns)
            es_cls = ns["EarlyStopping"]
            es_span = (node.lineno, node.end_lineno)
            break
    assert es_cls is not None

    # Extract verbatim lines 134-141 from main.py
    main_lines = main_src.splitlines()
    snippet_lines = main_lines[133:141]
    assert "where_k = np.argsort(bc_loss) == top_k" in snippet_lines[2]
    snippet_code = "\n".join(line[8:] for line in snippet_lines)

    return {
        "mode": "upstream_verbatim_numpy",
        "main_sha256": main_hash,
        "utils_sha256": utils_hash,
        "hparams": hparams,
        "hparams_lines": hparams_span,
        "early_stopping_cls": es_cls,
        "early_stopping_lines": es_span,
        "snippet_code": snippet_code,
        "snippet_lines": [134, 141],
    }


def select_upstream(
    evaluations: list[list[float]],
    top_k_arg: int,
    hooks: dict[str, Any] | None,
) -> tuple[int, dict[str, Any]]:
    """Run upstream selection rule (verbatim exec when hooks loaded)."""
    if hooks is not None:
        scores = np.array(evaluations, dtype=float)
        args = types.SimpleNamespace(ms="offline", top_k=top_k_arg)
        ns: dict[str, Any] = {"np": np, "scores": scores, "args": args}
        exec(hooks["snippet_code"], ns)
        where_k = ns["where_k"]
        selected_idx = int(np.flatnonzero(where_k)[0])
        res = {
            k: (float(v) if not isinstance(v, str) else v)
            for k, v in ns["best_res"].items()
        }
        return selected_idx, res

    if HAS_NUMPY:
        scores = np.array(evaluations, dtype=float)
        bc_loss = scores[:, 4]
        top_k = min(len(bc_loss) - 1, top_k_arg)
        where_k = np.argsort(bc_loss) == top_k
        selected_idx = int(np.flatnonzero(where_k)[0])
        row = scores[where_k][0]
    else:
        bc_loss = [row[4] for row in evaluations]
        top_k = min(len(bc_loss) - 1, top_k_arg)
        order = pure_argsort(bc_loss)
        selected_idx = order.index(top_k)
        row = evaluations[selected_idx]

    return selected_idx, {
        "model selection": "offline",
        "epoch": float(row[-1]),
        "best normalized score avg": float(row[2]),
        "best normalized score std": float(row[3]),
        "best raw score avg": float(row[0]),
        "best raw score std": float(row[1]),
    }


def select_paper(
    evaluations: list[list[float]],
    top_k_arg: int,
) -> tuple[int, dict[str, Any]]:
    """Paper-specified rule: pick index argsort(bc_loss)[top_k]."""
    bc_loss = [row[4] for row in evaluations]
    top_k = min(len(bc_loss) - 1, top_k_arg)
    order = np.argsort(np.array(bc_loss, dtype=float)).tolist() if HAS_NUMPY else pure_argsort(bc_loss)
    selected_idx = int(order[top_k])
    row = evaluations[selected_idx]
    return selected_idx, {
        "model selection": "offline",
        "epoch": float(row[-1]),
        "best normalized score avg": float(row[2]),
        "best normalized score std": float(row[3]),
        "best raw score avg": float(row[0]),
        "best raw score std": float(row[1]),
    }


def check_early_stop(bc_losses: list[float], es_cls: Any) -> int | None:
    """Reproduce main.py:75,81,113-117 early stopping loop."""
    stop_check = es_cls(tolerance=1, min_delta=0.0)
    metric = 100.0
    for idx, loss in enumerate(bc_losses):
        if stop_check(metric, loss):
            return idx
        metric = loss
    return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify Diffusion-QL offline model selection (main.py:133-144)."
    )
    parser.add_argument(
        "--repo-dir",
        type=pathlib.Path,
        default=None,
        help="Optional local path to Diffusion-Policies-for-Offline-RL at commit d871f5c6.",
    )
    parser.add_argument(
        "--json",
        type=pathlib.Path,
        default=None,
        help="Optional path to write JSON verification results.",
    )
    args = parser.parse_args()

    hooks = load_upstream_hooks(args.repo_dir) if args.repo_dir is not None else None
    es_cls = hooks["early_stopping_cls"] if hooks is not None else StandaloneEarlyStopping
    mode = hooks["mode"] if hooks is not None else (
        "standalone_numpy" if HAS_NUMPY else "standalone_pure_python"
    )

    # Audit hyperparameters table
    if hooks is not None:
        task_map = {
            k: {
                "eval_freq": int(v["eval_freq"]),
                "num_epochs": int(v["num_epochs"]),
                "top_k": int(v["top_k"]),
            }
            for k, v in hooks["hparams"].items()
        }
        assert task_map == PINNED_TASK_TOP_K, "Pinned task table differs from main.py!"
    else:
        task_map = PINNED_TASK_TOP_K

    top_k_counts = dict(sorted(Counter(v["top_k"] for v in task_map.values()).items()))

    scenarios = [
        (
            "normal_control_monotone_m4",
            "Normal control: strictly decreasing bc_loss (m=4, no early stop)",
            [0.9, 0.5, 0.2, 0.1],
            [20.0, 40.0, 80.0, 90.0],
        ),
        (
            "minimal_counterexample_early_stop_m4_r1",
            "Minimal counterexample: last loss 0.1->0.3 triggers early_stop (m=4, r=1)",
            [0.9, 0.5, 0.2, 0.3],
            [20.0, 40.0, 80.0, 60.0],
        ),
        (
            "counter_evidence_early_stop_m10_r1",
            "Counter-evidence regime: longer early-stop run with slight uptick (m=10, r=1)",
            [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.25],
            [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 75.0],
        ),
        (
            "early_stop_moderate_uptick_m10_r3",
            "Early-stop run with moderate uptick (m=10, r=3)",
            [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.45],
            [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 55.0],
        ),
        (
            "counter_evidence_early_stop_m10_r9",
            "Counter-evidence regime: extreme spike exceeding epoch 0 (m=10, r=9)",
            [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 1.5],
            [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 5.0],
        ),
        (
            "no_early_stop_u_shaped_m20",
            "CLI default (--early_stop=False): U-shaped curve over 1000 epochs (m=20, min at idx 9)",
            [
                1.00, 0.90, 0.80, 0.65, 0.55, 0.45, 0.35, 0.25, 0.16, 0.10,
                0.17, 0.23, 0.30, 0.36, 0.42, 0.48, 0.53, 0.58, 0.64, 0.70,
            ],
            [
                10.0, 20.0, 30.0, 45.0, 55.0, 65.0, 75.0, 85.0, 92.0, 95.0,
                90.0, 82.0, 74.0, 66.0, 58.0, 50.0, 42.0, 35.0, 28.0, 22.0,
            ],
        ),
    ]

    print(f"Diffusion-QL Offline Model Selection Verification")
    print(f"Pinned commit: {PINNED_COMMIT}")
    print(f"Execution mode: {mode}")
    print(f"Python: {sys.version.split()[0]} | NumPy: {NUMPY_VERSION or 'not installed'}")
    if hooks is not None:
        print(f"Verified main.py sha256:        {hooks['main_sha256']}")
        print(f"Verified utils/utils.py sha256: {hooks['utils_sha256']}")
        print(f"Extracted main.py lines:        {hooks['snippet_lines'][0]}-{hooks['snippet_lines'][1]}")
        print(f"Extracted EarlyStopping lines:  {hooks['early_stopping_lines'][0]}-{hooks['early_stopping_lines'][1]}")
    print(f"Task count: {len(task_map)} | top_k distribution: {top_k_counts}")
    print()

    scenario_records: list[dict[str, Any]] = []
    for key, label, losses, nscores in scenarios:
        evals = make_evaluations(losses, nscores)
        order = np.argsort(np.array(losses, dtype=float)).tolist() if HAS_NUMPY else pure_argsort(losses)
        es_idx = check_early_stop(losses, es_cls)
        print(f"[{label}]")
        print(f"  bc_loss = {losses}")
        print(f"  argsort = {order} | EarlyStopping(tolerance=1, min_delta=0) triggers at idx={es_idx}")
        rows = []
        for k in (0, 1, 2):
            p_idx, p_res = select_paper(evals, k)
            u_idx, u_res = select_upstream(evals, k, hooks)
            p_rank = order.index(p_idx)
            u_rank = order.index(u_idx)
            # Confirm algebraic identity: upstream selects inverse permutation pi^{-1}(k)
            assert u_idx == order.index(k)
            assert p_idx == order[k]
            matched = u_idx == p_idx
            rows.append(
                {
                    "top_k": k,
                    "paper_idx": p_idx,
                    "paper_epoch": int(p_res["epoch"]),
                    "paper_loss": losses[p_idx],
                    "paper_rank": p_rank,
                    "paper_norm_score": p_res["best normalized score avg"],
                    "code_idx": u_idx,
                    "code_epoch": int(u_res["epoch"]),
                    "code_loss": losses[u_idx],
                    "code_rank": u_rank,
                    "code_norm_score": u_res["best normalized score avg"],
                    "match": matched,
                }
            )
            status = "MATCH" if matched else "MISMATCH"
            print(
                f"  top_k={k}: paper=idx {p_idx} (ep {int(p_res['epoch'])}, L={losses[p_idx]}, rank {p_rank}) "
                f"| code=idx {u_idx} (ep {int(u_res['epoch'])}, L={losses[u_idx]}, rank {u_rank}) => {status}"
            )
        print()
        scenario_records.append(
            {
                "id": key,
                "label": label,
                "bc_loss": losses,
                "argsort": order,
                "early_stop_trigger_idx": es_idx,
                "results": rows,
            }
        )

    # Exhaustive early-stop valid curves: m in [3..40], r in [1..m-1]
    print("[Exhaustive early-stop curves: m=3..40, r=1..m-1 (779 distinct (m,r) pairs)]")
    early_stop_summary: dict[str, Any] = {}
    for k in (0, 1, 2):
        total = 0
        mismatches = 0
        match_r_max = 0
        match_other: list[list[int]] = []
        for m in range(3, 41):
            for r in range(1, m):
                losses = [float(2 * (m - 2 - i)) for i in range(m - 1)] + [float(2 * r - 1)]
                evals = make_evaluations(losses)
                p_idx, _ = select_paper(evals, k)
                u_idx, _ = select_upstream(evals, k, hooks)
                total += 1
                if u_idx != p_idx:
                    mismatches += 1
                elif r == m - 1:
                    match_r_max += 1
                else:
                    match_other.append([m, r])
        pct = round(100.0 * mismatches / total, 2)
        early_stop_summary[str(k)] = {
            "mismatches": mismatches,
            "total": total,
            "mismatch_pct": pct,
            "matches_when_r_eq_m_minus_1": match_r_max,
            "matches_when_r_lt_m_minus_1": len(match_other),
        }
        print(
            f"  top_k={k}: mismatches={mismatches}/{total} ({pct:.2f}%) "
            f"[matches: r=m-1 -> {match_r_max}, r<m-1 -> {len(match_other)}]"
        )
    print()

    # Exhaustive permutation check for S_m (m=3..7): exact theorem mismatch rate = (m-2)/m
    print("[Exhaustive permutation check over S_m (m=3..7): theorem Pr[pi(k)!=pi^{-1}(k)] = (m-2)/m]")
    perm_summary: dict[str, Any] = {}
    for m in range(3, 8):
        perms = list(itertools.permutations(range(m)))
        total_p = len(perms)
        for k in (0, 1, 2):
            mm = sum(1 for p in perms if p[k] != p.index(k))
            expected = total_p * (m - 2) // m
            assert mm == expected
        perm_summary[str(m)] = {
            "total_permutations": total_p,
            "mismatches_per_k": total_p * (m - 2) // m,
            "exact_ratio": f"{m - 2}/{m}",
            "mismatch_pct": round(100.0 * (m - 2) / m, 2),
        }
        print(
            f"  m={m} ({total_p} perms): mismatches={total_p * (m - 2) // m}/{total_p} "
            f"({m - 2}/{m} = {100.0 * (m - 2) / m:.2f}%) for every k in {{0, 1, 2}}"
        )

    payload = {
        "pinned_commit": PINNED_COMMIT,
        "execution_mode": mode,
        "python_version": sys.version.split()[0],
        "numpy_version": NUMPY_VERSION,
        "verified_sha256": (
            {
                "main.py": hooks["main_sha256"],
                "utils/utils.py": hooks["utils_sha256"],
            }
            if hooks is not None
            else None
        ),
        "task_count": len(task_map),
        "top_k_distribution": top_k_counts,
        "tasks": task_map,
        "scenarios": scenario_records,
        "early_stop_exhaustive_m3_to_40": early_stop_summary,
        "permutations_exhaustive_m3_to_7": perm_summary,
    }

    if args.json is not None:
        args.json.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"\nWrote JSON results to {args.json.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
