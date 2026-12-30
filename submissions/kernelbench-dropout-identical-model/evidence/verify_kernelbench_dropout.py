#!/usr/bin/env python3
"""Reproduce the KernelBench training-mode Dropout correctness failure (CPU only).

Target: ScalingIntelligence/KernelBench, commit 423217d9fda91e0c2d67e4a43bf62f96f6d104f1.
What it checks:
  1. src/kernelbench/eval.py never calls .eval()/.train() on either model, runs the
     reference forward before the candidate forward with no RNG restore in between,
     and uses atol=rtol=1e-4 for fp32.
  2. For KernelBench/level2/66_Matmul_Dropout_Softmax.py, an IDENTICAL ModelNew
     (same class, same seeded weights) fails the evaluator's fp32 allclose check on
     every trial of this CPU reduced-batch run in the default training mode, and
     passes every trial after .eval(). This is a single fixed-setting counterexample,
     not a claim about all seeds, equivalent implementations or devices.
  3. Contrast: the only other Level 1-3 problem containing nn.Dropout with p>0,
     level2/83_Conv3d_GroupNorm_Min_Clamp_Dropout.py, has a reference whose output is
     identically zero (min(x, 0.0) followed by clamp(min=0.0)), so Dropout never
     changes its output and the identical ModelNew passes in both modes. It is
     therefore NOT counted as affected by the Dropout bug.

Only torch and the Python standard library are required. No GPU is needed.

Usage:
  python verify_kernelbench_dropout.py                 # fetch pinned raw files from GitHub
  python verify_kernelbench_dropout.py --repo PATH     # read files from a local clone at COMMIT
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import urllib.request

import torch

COMMIT = "423217d9fda91e0c2d67e4a43bf62f96f6d104f1"
RAW = "https://raw.githubusercontent.com/ScalingIntelligence/KernelBench/{commit}/{path}"
# SHA-256 of the git blob (LF line endings) at COMMIT.
SHA256 = {
    "src/kernelbench/eval.py": "b42ce1268ec64ee7274db307ab98945c1e868792b54689554014b28c41787ee6",
    "KernelBench/level2/66_Matmul_Dropout_Softmax.py": "7a8bcefb75586bbf0acfcdeb0e8391c8881548fe9b55844c0033a96e9f898a29",
    "KernelBench/level2/83_Conv3d_GroupNorm_Min_Clamp_Dropout.py": "223d45d8423c55369bd0b1277abca1d358a28ad77cf7661f1c6e602c856a694a",
    "README.md": "5428d91bcdebbfb09fbe97608177d485a3babfe0ea6dac7ab3c0dee809fa4196",
}
PROBLEMS = {
    "L2-66 Matmul-Dropout-Softmax": ("KernelBench/level2/66_Matmul_Dropout_Softmax.py", 8),
    "L2-83 Conv3d-GroupNorm-Min-Clamp-Dropout (contrast, reference is constant zero)": (
        "KernelBench/level2/83_Conv3d_GroupNorm_Min_Clamp_Dropout.py",
        2,
    ),
}
NUM_TRIALS = 5
NUM_CORRECT_TRIALS_DEFAULT = 5


def load_sources(repo: str | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for path, want in SHA256.items():
        if repo:
            head = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip()
            data = subprocess.check_output(["git", "-C", repo, "show", f"{COMMIT}:{path}"])
            origin = f"git {repo} @ {head[:7]} (blob at {COMMIT[:7]})"
        else:
            url = RAW.format(commit=COMMIT, path=path)
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
            origin = url
        got = hashlib.sha256(data).hexdigest()
        if got != want:
            raise SystemExit(f"SHA-256 mismatch for {path} from {origin}: {got} != {want}")
        out[path] = data.decode("utf-8")
        print(f"OK  sha256={got[:16]}...  {path}")
    return out


def static_checks(src: dict[str, str]) -> None:
    ev = src["src/kernelbench/eval.py"]
    lines = ev.splitlines()

    def find(needle: str, start: int = 0) -> int:
        for i in range(start, len(lines)):
            if needle in lines[i]:
                return i + 1
        raise AssertionError(f"not found: {needle}")

    eval_train = [
        (i + 1, l.strip())
        for i, l in enumerate(lines)
        if ".eval()" in l or ".train()" in l or "model.eval" in l or "model_new.eval" in l
    ]
    print(f"[static] occurrences of .eval()/.train() in eval.py: {len(eval_train)}")
    assert not eval_train, eval_train

    l_seed = find("def set_seed")
    l_tol = find("torch.float32: 1e-4")
    l_run = find("def run_and_check_correctness")
    l_ref = find("output = model(*inputs)")
    l_new = find("output_new = model_new(*inputs)")
    l_close = find("if not torch.allclose(")
    between = "\n".join(lines[l_ref:l_new])
    assert "set_seed" not in between and "manual_seed" not in between
    assert "torch.cuda.manual_seed" in ev  # set_seed only reseeds CPU+CUDA; no RNG save/restore

    readme = src["README.md"]
    for needle in (
        "check against reference torch operators `n_correctness` times on randomized inputs",
        "`fast_0` is the fraction of tasks that LM-generated kernels are **correct**. (same as correctness rate)",
        "**Level 1", "**Level 2", "**Level 3",
    ):
        assert needle in readme, needle

    def ln_of(needle: str) -> int:
        for i, l in enumerate(readme.splitlines()):
            if needle in l:
                return i + 1
        raise AssertionError(needle)

    print(
        f"[static] eval.py: set_seed L{l_seed}; run_and_check_correctness L{l_run}; "
        f"reference forward L{l_ref}; candidate forward L{l_new}; allclose L{l_close}; "
        f"fp32 tolerance L{l_tol} = 1e-4; no reseed between the two forwards"
    )
    print(
        "[static] README.md: correctness sentence L"
        f"{ln_of('check against reference torch operators')}; fast_0 L"
        f"{ln_of('same as correctness rate')}; level sizes L{ln_of('**Level 1')}/"
        f"{ln_of('**Level 2')}/{ln_of('**Level 3')}"
    )


def run_problem(label: str, problem_src: str, reduced_batch: int) -> tuple[int, int, bool]:
    ns: dict = {}
    exec(compile(problem_src, f"<{label}>", "exec"), ns)
    Model, get_init_inputs, get_inputs = ns["Model"], ns["get_init_inputs"], ns["get_inputs"]
    init_inputs = get_init_inputs()

    # Mirror eval_kernel_against_ref: set_seed(seed_num) before each construction.
    torch.manual_seed(42)
    ref = Model(*init_inputs)
    torch.manual_seed(42)
    new = Model(*init_inputs)
    same_params = all(torch.equal(a, b) for a, b in zip(ref.parameters(), new.parameters()))
    print(
        f"\n[{label}] reduced batch={reduced_batch}; init_inputs={init_inputs}; "
        f"identical weights={same_params}; training flags ref={ref.training} new={new.training}"
    )
    assert same_params and ref.training and new.training

    # Mirror run_and_check_correctness: manual_seed(seed), draw NUM_TRIALS trial seeds.
    torch.manual_seed(42)
    trial_seeds = [torch.randint(0, 2**32 - 1, (1,)).item() for _ in range(NUM_TRIALS)]
    tolerance = 1e-4

    def trials() -> list[tuple[float, bool]]:
        results = []
        with torch.no_grad():
            for trial_seed in trial_seeds:
                # evaluator: set_seed(trial_seed); inputs = get_inputs_fn()
                torch.manual_seed(trial_seed)
                x = get_inputs()[0][:reduced_batch].contiguous()
                # evaluator: set_seed(trial_seed); model(...); [RNG advanced]; model_new(...)
                torch.manual_seed(trial_seed)
                out_ref = ref(x)
                out_new = new(x)
                ok = bool(torch.allclose(out_ref, out_new, atol=tolerance, rtol=tolerance))
                diff = float((out_ref - out_new).abs().max().item())
                results.append((diff, ok))
                if len(results) == 1:
                    zero.append(bool(torch.count_nonzero(out_ref).item() == 0))
        return results

    zero: list[bool] = []
    print("  default mode (training=True, as in eval.py):")
    train = trials()
    for i, (diff, ok) in enumerate(train):
        print(f"    trial {i}: allclose={ok}  max_abs_diff={diff:.3e}")
    train_pass = sum(ok for _, ok in train)

    ref.eval()
    new.eval()
    print("  control after ref.eval(); new.eval():")
    ctrl = trials()
    for i, (diff, ok) in enumerate(ctrl):
        print(f"    trial {i}: allclose={ok}  max_abs_diff={diff:.3e}")
    eval_pass = sum(ok for _, ok in ctrl)

    print(f"  identical ModelNew, training mode: {train_pass}/{NUM_TRIALS} passed")
    print(f"  identical ModelNew, eval mode    : {eval_pass}/{NUM_TRIALS} passed")
    print(f"  reference output identically zero on trial 0: {zero[0]}")
    assert eval_pass == NUM_TRIALS, (label, eval_pass)
    return train_pass, eval_pass, zero[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=None, help="local KernelBench git clone")
    args = ap.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    print(f"python={sys.version.split()[0]} torch={torch.__version__} cuda_available={torch.cuda.is_available()}")
    print(f"KernelBench commit={COMMIT}")
    src = load_sources(args.repo)
    static_checks(src)
    print(f"[scope] paper (arXiv:2502.10517v1) Levels 1-3 = 100+100+50 = 250 problems; "
          f"NUM_CORRECT_TRIALS_DEFAULT={NUM_CORRECT_TRIALS_DEFAULT} in eval.py (run_and_check_correctness default num_correct_trials)")
    print("[scope] affected problems in Levels 1-3: L2-66 only (uses nn.Dropout(dropout_p), dropout_p=0.2); "
          "L1 has no dropout; the other 23 Level-3 files mentioning dropout instantiate it with p=0/0.0 (manual review)")
    results = {}
    for label, (path, batch) in PROBLEMS.items():
        results[label] = run_problem(label, src[path], batch)
    primary = results["L2-66 Matmul-Dropout-Softmax"]
    contrast = list(results.values())[1]
    assert primary[0] == 0, primary
    assert primary[2] is False  # reference output is not constant zero; dropout is the reason it fails
    assert contrast[0] == NUM_TRIALS and contrast[2] is True, contrast
    print(f"\nSUMMARY: on L2-66 an identical ModelNew passes {primary[0]}/{NUM_TRIALS} trials in the evaluator's "
          f"default training mode and {primary[1]}/{NUM_TRIALS} after .eval().")
    print("SUMMARY: L2-83 is not affected: its reference is identically zero, so both modes pass 5/5 "
          "(and a zero-returning candidate would pass it too -- a separate issue, not claimed here).")
    print("SUMMARY: in this CPU reduced-batch contrast, L2-66 rejects an identical ModelNew in the evaluator's default "
          "training mode (0/5) while .eval() passes (5/5).")
    print("SUMMARY: if this failure held for all seeds/implementations/devices and the other 249 of the paper's 250 "
          "problems all passed, the conditional ceiling on fast_0/fast_p would be 249/250 (99.6%); this run does not "
          "establish that generality.")
    print("REPRODUCED")


if __name__ == "__main__":
    main()
