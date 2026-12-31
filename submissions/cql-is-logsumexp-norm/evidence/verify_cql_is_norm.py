#!/usr/bin/env python3
"""Independent verification for CQL (NeurIPS 2020 / arXiv:2006.04779v3)
importance-sampled log-sum-exp normalization omission in aviralkumar2907/CQL.

License: MITNC-1.0 (No Claude) — original verification script by contributor.
Zero external dependencies (Python 3.9+ standard library only).
"""

from __future__ import annotations

import argparse
import ast
import csv
import math
import pathlib
import random
import subprocess
import sys
from typing import Callable, List, Sequence, Tuple


def logsumexp(values: Sequence[float]) -> float:
    m = max(values)
    return m + math.log(sum(math.exp(v - m) for v in values))


def central_diff(fn: Callable[[float], float], x: float, h: float) -> float:
    return (fn(x + h) - fn(x - h)) / (2.0 * h)


def tanh_normal_sample_and_log_prob(
    rng: random.Random, dim: int, mean: float = 0.0, std: float = 1.0, eps: float = 1e-6
) -> Tuple[List[float], float]:
    """Matches d4rl/rlkit/torch/distributions.py:TanhNormal (eps=1e-6)."""
    actions: List[float] = []
    log_prob = 0.0
    log_norm_const = -0.5 * math.log(2.0 * math.pi) - math.log(std)
    for _ in range(dim):
        z = rng.gauss(mean, std)
        a = math.tanh(z)
        lp_normal = log_norm_const - 0.5 * ((z - mean) / std) ** 2
        lp_jac = math.log(1.0 - a * a + eps)
        actions.append(a)
        log_prob += lp_normal - lp_jac
    return actions, log_prob


def cql_gap_estimators(
    q_rand: Sequence[float],
    q_curr: Sequence[float],
    logp_curr: Sequence[float],
    q_next: Sequence[float],
    logp_next: Sequence[float],
    q_data: float,
    action_dim: int,
    temp: float = 1.0,
) -> dict:
    """Compare paper 2-proposal IS, 3-proposal normalized IS, and cql.py:253-268."""
    random_density = math.log(0.5**action_dim)

    terms_rand = [q - random_density for q in q_rand]
    terms_curr = [q - lp for q, lp in zip(q_curr, logp_curr)]
    terms_next = [q - lp for q, lp in zip(q_next, logp_next)]

    cat_2 = terms_rand + terms_curr
    cat_3 = terms_rand + terms_next + terms_curr

    n2 = len(cat_2)
    n3 = len(cat_3)

    # Paper Appendix F (p. 29): log( (1/(2N)) sum exp(Q-log Unif) + (1/(2N)) sum exp(Q-log pi) )
    lse_paper_2 = (logsumexp([v / temp for v in cat_2]) - math.log(n2)) * temp
    # 3-proposal normalized IS (adding pi(.|s') as in cql.py, properly normalized by 1/(3N))
    lse_norm_3 = (logsumexp([v / temp for v in cat_3]) - math.log(n3)) * temp
    # Official cql.py:263: torch.logsumexp(cat_q1 / self.temp, dim=1) * self.temp (no -log(3N))
    lse_code_3 = logsumexp([v / temp for v in cat_3]) * temp

    return {
        "n2": n2,
        "n3": n3,
        "lse_paper_2": lse_paper_2,
        "lse_norm_3": lse_norm_3,
        "lse_code_3": lse_code_3,
        "gap_paper_2": lse_paper_2 - q_data,
        "gap_norm_3": lse_norm_3 - q_data,
        "gap_code_3": lse_code_3 - q_data,
        "bias_code_vs_norm3": lse_code_3 - lse_norm_3,
    }


def run_static_repo_check(repo_path: pathlib.Path) -> None:
    print("=== [Static Source Check] ===")
    try:
        sha = subprocess.check_output(
            ["git", "-C", str(repo_path), "rev-parse", "HEAD"], text=True
        ).strip()
        print(f"Pinned commit SHA: {sha}")
        assert sha == "d67dbe9cf5d2b96e3b462b6146f249b3d6569796", f"Unexpected SHA: {sha}"
    except Exception as exc:
        print(f"Warning: could not read git SHA ({exc})")

    cql_file = repo_path / "d4rl/rlkit/torch/sac/cql.py"
    src = cql_file.read_text(encoding="utf-8")
    lines = src.splitlines()
    tree = ast.parse(src)

    # Locate CQLTrainer.train_from_torch
    train_fn = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "train_from_torch":
            train_fn = node
            break
    assert train_fn is not None, "train_from_torch not found"

    # Confirm min_q_version == 3 block concatenates 3 proposals and logsumexp omits -log(3N)
    found_ver3_cat = False
    found_lse_assign = False
    found_lagrange = False
    for node in ast.walk(train_fn):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            seg = ast.get_source_segment(src, node.test) or ""
            if "self.min_q_version == 3" in seg:
                body_src = "\n".join(lines[node.lineno - 1 : node.end_lineno])
                assert "q1_rand - random_density" in body_src
                assert "q1_next_actions - new_log_pis.detach()" in body_src
                assert "q1_curr_actions - curr_log_pis.detach()" in body_src
                found_ver3_cat = True
        if isinstance(node, ast.Assign):
            seg = ast.get_source_segment(src, node) or ""
            if seg.startswith("min_qf1_loss = torch.logsumexp"):
                assert "log(" not in seg and "num_random" not in seg and "shape" not in seg
                found_lse_assign = True
                print(f"cql.py:{node.lineno}: {seg}")
        if isinstance(node, ast.If):
            seg = ast.get_source_segment(src, node.test) or ""
            if seg == "self.with_lagrange":
                body_src = "\n".join(lines[node.lineno - 1 : node.end_lineno])
                if "alpha_prime_loss =" in body_src:
                    assert "min_qf1_loss - self.target_action_gap" in body_src
                    assert "alpha_prime_loss = (-min_qf1_loss - min_qf2_loss)*0.5" in body_src
                    found_lagrange = True
                    print(f"cql.py:{node.lineno}-{node.end_lineno}: with_lagrange block verified")

    assert found_ver3_cat and found_lse_assign and found_lagrange

    for ex in ["d4rl/examples/cql_mujoco_new.py", "d4rl/examples/cql_antmaze_new.py"]:
        ex_src = (repo_path / ex).read_text(encoding="utf-8")
        assert "with_lagrange=True" in ex_src
        assert "min_q_version=3" in ex_src
        assert "num_random=10" in ex_src
        assert "default=5.0" in ex_src and "--lagrange_thresh" in ex_src
        print(f"{ex}: defaults verified (min_q_version=3, num_random=10, with_lagrange=True, --lagrange_thresh=5.0)")

    atari_file = repo_path / "atari/batch_rl/multi_head/quantile_agent.py"
    atari_src = atari_file.read_text(encoding="utf-8")
    assert "tf.reduce_logsumexp(self._replay_net_outputs.q_values, 1)" in atari_src
    print("atari/batch_rl/multi_head/quantile_agent.py: exact discrete logsumexp confirmed (unaffected)\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify CQL IS logsumexp normalization discrepancy.")
    parser.add_argument("--repo-path", type=pathlib.Path, default=None, help="Optional local aviralkumar2907/CQL clone")
    parser.add_argument("--csv-out", type=pathlib.Path, default=None, help="Optional path to write summary CSV")
    args = parser.parse_args()

    if args.repo_path is not None:
        run_static_repo_check(args.repo_path)

    rows = []

    # ------------------------------------------------------------------
    # Test 1: Normal Control (single total sample M=1, ln(1)=0)
    # ------------------------------------------------------------------
    d = 3
    tau = 5.0
    random_density = math.log(0.5**d)  # -3*ln(2)
    single_term = 0.0 - random_density
    lse_m1_norm = logsumexp([single_term]) - math.log(1)
    lse_m1_code = logsumexp([single_term])
    diff_m1 = lse_m1_code - lse_m1_norm
    print("=== [Test 1: Normal Control — Single Sample M=1, d=3, Q=0, tau=5.0] ===")
    print(f"Exact integral ln(2^3) = {d * math.log(2.0):.6f}")
    print(f"Normalized IS (M=1)    = {lse_m1_norm:.6f}, gap - tau = {lse_m1_norm - tau:+.6f}")
    print(f"Unnormalized LSE (M=1) = {lse_m1_code:.6f}, gap - tau = {lse_m1_code - tau:+.6f}")
    print(f"Difference             = {diff_m1:.6e}\n")
    assert abs(diff_m1) == 0.0
    rows.append({
        "test": "normal_control_M1",
        "action_dim": d,
        "N_per_proposal": 1,
        "total_samples": 1,
        "tau": tau,
        "min_q_weight": 1.0,
        "exact_gap": f"{d * math.log(2.0):.6f}",
        "paper_norm2_gap": f"{lse_m1_norm:.6f}",
        "norm3_gap": f"{lse_m1_norm:.6f}",
        "code_unnorm_gap": f"{lse_m1_code:.6f}",
        "bias_code_minus_norm3": f"{diff_m1:.6f}",
        "paper_dual_grad_log_alpha": f"{-(lse_m1_norm - tau):+.6f}",
        "code_dual_grad_log_alpha": f"{-(lse_m1_code - tau):+.6f}",
    })

    # ------------------------------------------------------------------
    # Test 2: Minimal Counterexample (default N=10, d=3, tau=5.0, Q=0, pi=Unif)
    # ------------------------------------------------------------------
    N = 10
    res2 = cql_gap_estimators(
        q_rand=[0.0] * N,
        q_curr=[0.0] * N,
        logp_curr=[random_density] * N,
        q_next=[0.0] * N,
        logp_next=[random_density] * N,
        q_data=0.0,
        action_dim=d,
        temp=1.0,
    )
    print("=== [Test 2: Minimal Counterexample — Default N=10, d=3 (Hopper), Q=0, pi=Unif, tau=5.0] ===")
    print(f"Exact integral 3*ln(2)           = {d * math.log(2.0):.6f}")
    print(f"Paper App. F (2N=20, -ln 20)     = {res2['gap_paper_2']:.6f}, residual (gap-tau) = {res2['gap_paper_2'] - tau:+.6f}")
    print(f"3-prop normalized (3N=30, -ln30) = {res2['gap_norm_3']:.6f}, residual (gap-tau) = {res2['gap_norm_3'] - tau:+.6f}")
    print(f"Official cql.py (3N=30, no -ln30)= {res2['gap_code_3']:.6f}, residual (gap-tau) = {res2['gap_code_3'] - tau:+.6f}")
    print(f"Positive bias (+ln 30)           = {res2['bias_code_vs_norm3']:+.6f}")

    # Central finite-difference check on alpha_prime_loss wrt log_alpha_prime at 0.0 (alpha'=1.0)
    def alpha_loss_paper(log_a: float) -> float:
        return -math.exp(log_a) * (res2["gap_paper_2"] - tau)

    def alpha_loss_code(log_a: float) -> float:
        return -math.exp(log_a) * (res2["gap_code_3"] - tau)

    print("Central finite-difference check for d(alpha_prime_loss)/d(log_alpha_prime) at log_alpha_prime=0:")
    for h in (1e-4, 1e-6, 1e-8):
        gp = central_diff(alpha_loss_paper, 0.0, h)
        gc = central_diff(alpha_loss_code, 0.0, h)
        print(f"  h={h:.0e}: paper={gp:+.8f} (alpha' shrinks), code={gc:+.8f} (alpha' GROWS — sign flipped!)")
        assert abs(gp - (-(res2["gap_paper_2"] - tau))) < 1e-6
        assert abs(gc - (-(res2["gap_code_3"] - tau))) < 1e-6
        assert gp > 0.0 and gc < 0.0
    print()

    rows.append({
        "test": "minimal_counterexample_N10_d3_tau5",
        "action_dim": d,
        "N_per_proposal": N,
        "total_samples": 3 * N,
        "tau": tau,
        "min_q_weight": 1.0,
        "exact_gap": f"{d * math.log(2.0):.6f}",
        "paper_norm2_gap": f"{res2['gap_paper_2']:.6f}",
        "norm3_gap": f"{res2['gap_norm_3']:.6f}",
        "code_unnorm_gap": f"{res2['gap_code_3']:.6f}",
        "bias_code_minus_norm3": f"{res2['bias_code_vs_norm3']:.6f}",
        "paper_dual_grad_log_alpha": f"{-(res2['gap_paper_2'] - tau):+.6f}",
        "code_dual_grad_log_alpha": f"{-(res2['gap_code_3'] - tau):+.6f}",
    })

    # ------------------------------------------------------------------
    # Test 3: Counter-evidence / Scope Boundary (with_lagrange=False, fixed alpha)
    # ------------------------------------------------------------------
    print("=== [Test 3: Scope Boundary — Fixed alpha (with_lagrange=False, min_q_weight=5.0)] ===")
    rng = random.Random(2020)
    a_rand = [[rng.uniform(-1.0, 1.0) for _ in range(d)] for _ in range(N)]
    curr_pairs = [tanh_normal_sample_and_log_prob(rng, d) for _ in range(N)]
    next_pairs = [tanh_normal_sample_and_log_prob(rng, d) for _ in range(N)]
    a_data = [0.25, -0.5, 0.1]
    w_fixed = 5.0

    def q_lin(a: Sequence[float], theta0: float, theta1: float) -> float:
        return theta0 + theta1 * a[0]

    def loss_fixed(theta0: float, theta1: float, normalized: bool) -> float:
        r = cql_gap_estimators(
            q_rand=[q_lin(a, theta0, theta1) for a in a_rand],
            q_curr=[q_lin(a, theta0, theta1) for a, _ in curr_pairs],
            logp_curr=[lp for _, lp in curr_pairs],
            q_next=[q_lin(a, theta0, theta1) for a, _ in next_pairs],
            logp_next=[lp for _, lp in next_pairs],
            q_data=q_lin(a_data, theta0, theta1),
            action_dim=d,
        )
        gap = r["gap_norm_3"] if normalized else r["gap_code_3"]
        return w_fixed * gap

    t0, t1 = 0.7, 1.3
    scalar_diff = loss_fixed(t0, t1, False) - loss_fixed(t0, t1, True)
    print(f"Scalar loss difference (code - norm3) = {scalar_diff:+.8f} (expected 5*ln(30) = {5.0*math.log(30):+.8f})")
    for h in (1e-4, 1e-6, 1e-8):
        g0_norm = central_diff(lambda x: loss_fixed(x, t1, True), t0, h)
        g0_code = central_diff(lambda x: loss_fixed(x, t1, False), t0, h)
        g1_norm = central_diff(lambda x: loss_fixed(t0, x, True), t1, h)
        g1_code = central_diff(lambda x: loss_fixed(t0, x, False), t1, h)
        max_gdiff = max(abs(g0_code - g0_norm), abs(g1_code - g1_norm))
        print(f"  h={h:.0e}: grad_theta0 norm={g0_norm:+.8f} code={g0_code:+.8f} | grad_theta1 norm={g1_norm:+.8f} code={g1_code:+.8f} | max_diff={max_gdiff:.2e}")
        tol = 1e-8 if h >= 1e-6 else 1e-6
        assert max_gdiff < tol
    print("Confirmed: under with_lagrange=False, Q-parameter gradients are IDENTICAL.\n")

    # ------------------------------------------------------------------
    # Test 4: Non-constant Q(s,a) = -||a||^2 with TanhNormal(0,1) across N
    # ------------------------------------------------------------------
    # Exact integral: int_{-1}^1 exp(-x^2) dx = sqrt(pi) * erf(1)
    exact_1d = math.sqrt(math.pi) * math.erf(1.0)
    exact_log_int = d * math.log(exact_1d)
    q_data_quad = 0.0  # a_data = (0, 0, 0) -> Q = 0
    print("=== [Test 4: Non-Constant Q(s,a) = -||a||^2 with TanhNormal(0,1), d=3, a_data=0] ===")
    print(f"Exact log integral ln((sqrt(pi)*erf(1))^3) = {exact_log_int:.6f}")
    print(f"{'N':>6s} | {'3N':>6s} | {'Paper(2N)':>10s} | {'Norm(3N)':>10s} | {'Code(3N)':>10s} | {'Code-Exact':>10s}")
    for n_samp in (1, 10, 50, 200, 1000, 5000):
        rng_n = random.Random(1000 + n_samp)
        ar = [[rng_n.uniform(-1.0, 1.0) for _ in range(d)] for _ in range(n_samp)]
        cp = [tanh_normal_sample_and_log_prob(rng_n, d) for _ in range(n_samp)]
        np_ = [tanh_normal_sample_and_log_prob(rng_n, d) for _ in range(n_samp)]
        res_n = cql_gap_estimators(
            q_rand=[-sum(x * x for x in a) for a in ar],
            q_curr=[-sum(x * x for x in a) for a, _ in cp],
            logp_curr=[lp for _, lp in cp],
            q_next=[-sum(x * x for x in a) for a, _ in np_],
            logp_next=[lp for _, lp in np_],
            q_data=q_data_quad,
            action_dim=d,
        )
        print(
            f"{n_samp:6d} | {3*n_samp:6d} | {res_n['gap_paper_2']:10.6f} | "
            f"{res_n['gap_norm_3']:10.6f} | {res_n['gap_code_3']:10.6f} | {res_n['gap_code_3'] - exact_log_int:+10.6f}"
        )
        rows.append({
            "test": f"quad_tanhnormal_N{n_samp}",
            "action_dim": d,
            "N_per_proposal": n_samp,
            "total_samples": 3 * n_samp,
            "tau": tau,
            "min_q_weight": 1.0,
            "exact_gap": f"{exact_log_int:.6f}",
            "paper_norm2_gap": f"{res_n['gap_paper_2']:.6f}",
            "norm3_gap": f"{res_n['gap_norm_3']:.6f}",
            "code_unnorm_gap": f"{res_n['gap_code_3']:.6f}",
            "bias_code_minus_norm3": f"{res_n['bias_code_vs_norm3']:.6f}",
            "paper_dual_grad_log_alpha": f"{-(res_n['gap_paper_2'] - tau):+.6f}",
            "code_dual_grad_log_alpha": f"{-(res_n['gap_code_3'] - tau):+.6f}",
        })
    print()

    # ------------------------------------------------------------------
    # Test 5: Effective Lagrange Threshold Table across D4RL settings (N=10)
    # ------------------------------------------------------------------
    print("=== [Test 5: Effective Lagrange Threshold tau_eff = tau/w - ln(30) at N=10] ===")
    print(f"{'Setting':34s} | {'d':>2s} | {'tau':>5s} | {'w':>4s} | {'d*ln2':>7s} | {'tau_eff':>8s} | {'flat Q residual (paper vs code)'}")
    configs = [
        ("Hopper (CLI default, w=1)", 3, 5.0, 1.0),
        ("HalfCheetah/Walker2d (CLI, w=1)", 6, 5.0, 1.0),
        ("HalfCheetah/Walker2d (arXiv v3)", 6, 10.0, 1.0),
        ("AntMaze (CLI default, w=1)", 8, 5.0, 1.0),
        ("AntMaze (README w=5, typo fixed)", 8, 5.0, 5.0),
        ("Franka Kitchen (App. F, w=1)", 9, 5.0, 1.0),
        ("Adroit (App. F, w=1)", 24, 5.0, 1.0),
        ("App. F prelim tau=2.0 (d=3, w=1)", 3, 2.0, 1.0),
    ]
    for label, dim_c, tau_c, w_c in configs:
        flat_exact = dim_c * math.log(2.0)
        flat_code_unscaled = flat_exact + math.log(30.0)
        tau_eff = tau_c / w_c - math.log(30.0)
        res_paper = flat_exact - tau_c
        res_code = w_c * flat_code_unscaled - tau_c
        print(
            f"{label:34s} | {dim_c:2d} | {tau_c:5.1f} | {w_c:4.1f} | "
            f"{flat_exact:7.3f} | {tau_eff:+8.4f} | paper={res_paper:+8.3f}, code={res_code:+8.3f}"
        )

    if args.csv_out is not None:
        args.csv_out.parent.mkdir(parents=True, exist_ok=True)
        with args.csv_out.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nWrote CSV summary to {args.csv_out}")


if __name__ == "__main__":
    main()
