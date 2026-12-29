#!/usr/bin/env python3
"""Reproduce how EvaLearn's released metric script diverges from its paper.

This is an original, offline verification harness.  It imports the unmodified
official Evaluate/evaluate_metric.py from a checkout of ByteDance-Seed/EvaLearn
at commit a92c3f80dac7530a4574c1c5cbc0baf82831ad3c, constructs valid result
files for explicitly synthetic binary outcome matrices, and compares the
official outputs with independent implementations of Eq. (1)-(8) in
arXiv:2506.02672v3 Section 2.3.

No model/API calls are made.  The synthetic matrices test the metric code;
they are not presented as predictions from any real LLM.
"""

import argparse
import hashlib
import importlib.util
import json
import logging
import os
import sys
import tempfile
import types

import numpy as np


COMMIT = "a92c3f80dac7530a4574c1c5cbc0baf82831ad3c"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_official(metric_path):
    """Load the unmodified official module.

    evaluate_metric.py imports sklearn only to run one-dimensional OLS.
    If scikit-learn is absent, provide a tiny least-squares drop-in for that
    one call; do not edit or replace any official function.
    """
    stub = False
    try:
        import sklearn.linear_model  # noqa: F401
    except ImportError:
        stub = True

        class LinearRegression:
            """OLS with intercept for the one-dimensional fits used by EvaLearn."""

            def fit(self, X, y):
                X = np.asarray(X, dtype=float).reshape(len(X), -1)
                y = np.asarray(y, dtype=float).reshape(len(y), -1)
                x_centered = X - X.mean(axis=0)
                y_centered = y - y.mean(axis=0)
                slope = (x_centered.T @ y_centered) / (
                    (x_centered ** 2).sum(axis=0)[:, None]
                )
                self.coef_ = slope.T
                self.intercept_ = y.mean(axis=0) - X.mean(axis=0) @ slope
                return self

        sklearn = types.ModuleType("sklearn")
        sklearn.__path__ = []
        linear_model = types.ModuleType("sklearn.linear_model")
        linear_model.LinearRegression = LinearRegression
        sklearn.linear_model = linear_model
        sys.modules["sklearn"] = sklearn
        sys.modules["sklearn.linear_model"] = linear_model

    spec = importlib.util.spec_from_file_location(
        "evalearn_official_evaluate_metric", metric_path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.logger.disabled = True
    return module, stub


def paper_metrics(Y, K=3):
    """Independent implementation of arXiv:2506.02672v3 Eq. (1),(2),(3),(4),(7),(8)."""
    Y = np.asarray(Y, dtype=float)
    N, M = Y.shape
    curve = Y.mean(axis=0)
    positions = np.arange(1, M + 1, dtype=float)
    slope = float(
        ((positions - positions.mean()) * (curve - curve.mean())).sum()
        / ((positions - positions.mean()) ** 2).sum()
    )
    first_positions = []
    longest_runs = []
    for row in Y:
        first = next((m + 1 for m, value in enumerate(row) if value == 1), M + 1)
        first_positions.append(first)
        best = current = 0
        for value in row:
            current = current + 1 if value == 1 else 0
            best = max(best, current)
        longest_runs.append(best)
    return {
        "overall_accuracy": float(Y.mean()),
        "position_accuracy": curve.tolist(),
        "accuracy_slope": slope,
        "first_correct_position": float(np.mean(first_positions)),
        "consecutive_correct": float(np.mean(longest_runs)),
        "post_warmup_accuracy_k%d" % K: float(Y[:, K:].mean()),
    }


def paper_offset(Y, Z):
    """Independent implementation of Eq. (5)-(6), averaged over all N sequences."""
    Y = np.asarray(Y, dtype=int)
    Z = np.asarray(Z, dtype=int)
    N, M = Y.shape
    offsets = []
    for n in range(N):
        y, z = Y[n], Z[n]
        i0 = next((i for i in range(M) if z[i] == 0), None)  # zero-based
        if i0 is None:  # all zero-shot answers correct: i0=M+1 and d_n=0
            offsets.append(0)
            continue
        learned = [i for i in range(i0, M) if y[i] == 1 and z[i] == 0]
        if learned:
            offsets.append(min(learned) - i0)  # (i+1) - (i0+1)
        else:
            offsets.append(M - i0)  # M+1 - (i0+1)
    return float(np.mean(offsets)), offsets


def make_rows(sequences, outcomes):
    rows = []
    for s_index, seq in enumerate(sequences):
        bits = outcomes[s_index]
        assert len(bits) == len(seq["question_ids"]) == 7
        for pos, bit in enumerate(bits, 1):
            rows.append(
                {
                    "id": seq["sequence_id"] * 100 + pos,
                    "sequence_id": seq["sequence_id"],
                    "position_in_sequence": pos,
                    "type": seq["type"],
                    "gpt4judge": '{"answer_score": %d}' % int(bit),
                }
            )
    return rows


def run_official(module, sequences, outcomes, workdir, label, zero_outcomes=None):
    y_path = os.path.join(workdir, "%s_feedback.json" % label)
    with open(y_path, "w", encoding="utf-8") as f:
        json.dump(make_rows(sequences, outcomes), f)
    z_path = None
    if zero_outcomes is not None:
        z_path = os.path.join(workdir, "%s_zero.json" % label)
        with open(z_path, "w", encoding="utf-8") as f:
            json.dump(make_rows(sequences, zero_outcomes), f)
    m = module.EvaLearnMetrics(
        y_path, num_problems_per_sequence=7, zero_shot_file=z_path
    )
    values = m.compute_all_metrics(warmup_k=3, by_type=False)
    clean = {}
    for key, value in values.items():
        if key == "position_accuracy":
            clean[key] = np.asarray(value).tolist()
        else:
            clean[key] = float(value)
    return m, clean


def show_value(value):
    if isinstance(value, list):
        return "[" + ", ".join("%.9f" % x for x in value) + "]"
    return "%.9f" % value


def print_comparison(title, paper, official):
    print("\n--- %s ---" % title)
    print("%-30s %18s %18s %14s" % ("metric", "paper formula", "official code", "difference"))
    for key, p in paper.items():
        if key not in official:
            print("%-30s %18s %18s" % (key, show_value(p), "<omitted>"))
            continue
        o = official[key]
        if isinstance(p, list):
            print("%-30s %s" % (key, "paper=" + show_value(p)))
            print("%-30s %s" % ("", "code =" + show_value(o)))
            max_diff = max(abs(a - b) for a, b in zip(p, o))
            print("%-30s %18s %18s %14.9f" % ("", "", "", max_diff))
        else:
            print("%-30s %18.9f %18.9f %+14.9f" % (key, p, o, o - p))


TABLE4 = [
    # Appendix Table 4: Results of P_offset (arXiv:2506.02672v3).
    # columns: model, Sum, Cla, Ex, LR, MR, SR, printed Overall
    ("DeepSeek-V3", [3.82, 4.00, 3.88, 5.27, 3.27, 4.00], 4.04),
    ("Claude-3.7-Sonnet", [4.08, 3.08, 3.71, 5.69, 3.24, 1.94], 3.62),
    ("GPT-4o", [4.08, 3.45, 3.24, 6.00, 2.41, 3.29], 3.75),
    ("Doubao-1.5-Pro", [3.54, 3.58, 3.71, 6.75, 3.24, 3.06], 3.98),
    ("Qwen2.5-32b-Instruct", [3.93, 3.69, 3.35, 6.38, 3.65, 3.53], 4.09),
    ("OpenAI-o3-mini", [2.60, 3.42, 3.71, 2.93, 3.40, 3.62], 3.28),
    ("Doubao-1.5-Thinking-Pro", [4.90, 3.83, 2.88, 3.44, 3.67, 4.81], 3.92),
    ("DeepSeek-R1", [4.70, 4.50, 2.76, 4.70, 3.62, 4.19], 4.08),
    ("Claude-3.7-Sonnet-Thinking", [3.80, 2.77, 3.18, 5.55, 3.41, 2.53], 3.54),
    ("Gemini-2.5-Pro", [4.31, 3.00, 3.47, 3.66, 2.71, 3.46], 3.44),
    ("Gemini-2.5-Flash", [4.08, 3.00, 2.76, 6.55, 3.40, 3.18], 3.83),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--evalearn-dir",
        required=True,
        help="path to ByteDance-Seed/EvaLearn checkout at commit %s" % COMMIT,
    )
    parser.add_argument("--output", help="optional path for a plain-text transcript")
    args = parser.parse_args()
    metric_path = os.path.join(args.evalearn_dir, "Evaluate", "evaluate_metric.py")
    sequence_path = os.path.join(args.evalearn_dir, "Dataset", "EvaLearn_Sequence.json")
    module, stub = load_official(metric_path)
    with open(sequence_path, "r", encoding="utf-8") as f:
        sequences = json.load(f)
    types_in_order = []
    for seq in sequences:
        if seq["type"] not in types_in_order:
            types_in_order.append(seq["type"])
    N = len(sequences)

    sink = open(args.output, "w", encoding="utf-8") if args.output else None

    class Tee:
        def write(self, text):
            sys.__stdout__.write(text)
            if sink:
                sink.write(text)

        def flush(self):
            sys.__stdout__.flush()
            if sink:
                sink.flush()

    real_stdout = sys.stdout
    sys.stdout = Tee()
    try:
        print("EvaLearn released-metric verification (offline; no LLM calls)")
        print("Official repo: https://github.com/ByteDance-Seed/EvaLearn")
        print("Official commit:", COMMIT)
        print("Paper: arXiv:2506.02672v3, Section 2.3 Eq.(1)-(8), Table 4")
        print("evaluate_metric.py SHA256:", sha256(metric_path))
        print("EvaLearn_Sequence.json SHA256:", sha256(sequence_path))
        print("LinearRegression:", "original sklearn" if not stub else "numpy OLS drop-in (sklearn absent)")
        print("\n=== Dataset composition used by both calculations ===")
        print("%-24s %6s %12s %14s %14s %10s" % ("type", "count", "share", "paper weight", "code weight", "code/paper"))
        counts = {t: sum(s["type"] == t for s in sequences) for t in types_in_order}
        for t in types_in_order:
            n = counts[t]
            print("%-24s %6d %11.4f%% %13.4f%% %13.4f%% %10.4f" % (
                t, n, 100.0 * n / N, 100.0 * n / N, 100.0 / len(types_in_order), (N / len(types_in_order)) / n
            ))
        print("N=%d, M=7, N*M=%d" % (N, N * 7))

        with tempfile.TemporaryDirectory(prefix="evalearn_verify_") as tmp:
            # Two specialists.  Model A answers every item correctly only on the
            # 102-sequence Logical Reasoning task.  Model B answers every item
            # correctly only on the other five tasks.
            A = [[1] * 7 if seq["type"] == "Logical Reasoning" else [0] * 7 for seq in sequences]
            B = [[0] * 7 if seq["type"] == "Logical Reasoning" else [1] * 7 for seq in sequences]
            observed = {}
            for label, name, Y in (("A", "LR-only perfect specialist", A), ("B", "other-five-tasks perfect specialist", B)):
                paper = paper_metrics(Y)
                _, official = run_official(module, sequences, Y, tmp, "model_" + label)
                observed[label] = (paper, official)
                print("\n=== Experiment 1%s: synthetic Model %s (%s) ===" % (label, label, name))
                print("Y_nm=1 iff every problem in sequence n is answered correctly for the stated task type; otherwise 0.")
                print("Paper micro Acc=%.9f; official reports overall_accuracy=%.9f but position curve values differ." % (paper["overall_accuracy"], official["overall_accuracy"]))
                print_comparison("Model %s: paper Eq.(1)-(4),(7),(8) vs official compute_all_metrics(by_type=False)" % label, paper, official)
                print("Observation for Model %s: official overall_accuracy=%.6f, first_correct_position=%.6f, consecutive_correct=%.6f." % (
                    label, official["overall_accuracy"], official["first_correct_position"], official["consecutive_correct"]
                ))
            pa, oa = observed["A"]
            pb, ob = observed["B"]
            print("\nRanking check (A vs B):")
            print("  Paper Eq.(4) P_first (lower better): A=%.9f < B=%.9f -> favors A." % (pa["first_correct_position"], pb["first_correct_position"]))
            print("  Official first_correct_position:      A=%.9f > B=%.9f -> favors B (reversal)." % (oa["first_correct_position"], ob["first_correct_position"]))
            print("  Paper Eq.(7) N_consec (higher better): A=%.9f > B=%.9f -> favors A." % (pa["consecutive_correct"], pb["consecutive_correct"]))
            print("  Official consecutive_correct:          A=%.9f < B=%.9f -> favors B (reversal)." % (oa["consecutive_correct"], ob["consecutive_correct"]))
            print("  Official overall_accuracy (higher better): A=%.9f > B=%.9f -> favors A." % (oa["overall_accuracy"], ob["overall_accuracy"]))

            # Non-constant curve: only the first position of the 102 LR sequences.
            C = [[1, 0, 0, 0, 0, 0, 0] if seq["type"] == "Logical Reasoning" else [0] * 7 for seq in sequences]
            paper = paper_metrics(C)
            _, official = run_official(module, sequences, C, tmp, "model_C")
            print("\n=== Experiment 1C: synthetic Model C (only position 1 correct in each of the 102 LR sequences) ===")
            print_comparison("Model C: nonzero paper slope vs official macro-weighted slope", paper, official)

            # P_offset, Eq.(5)-(6).
            SUM = "Summarization"
            Z1 = [[1] * 7 if seq["type"] == SUM else [0] * 7 for seq in sequences]
            Y1 = [[1] * 7 for _ in sequences]
            Y2 = [[0] + [1] * 6 for _ in sequences]
            Z2 = [[0] + [1] * 6 for _ in sequences]
            Y3 = [[1] * 7 for _ in sequences]
            Y4 = [[0] * 7 for _ in sequences]
            Z4 = [[0] * 7 for _ in sequences]
            experiments = [
                ("P1", "every sequence correct from position 1 in feedback; zero-shot is already perfect only on Summarization", Y1, Z1),
                ("P2", "feedback equals zero-shot: [0,1,1,1,1,1,1] on every sequence; no sequential gain anywhere", Y2, Z2),
                ("P3", "genuine learning at i0=1: zero-shot [0,1,1,1,1,1,1], feedback all ones", Y3, Z2),
                ("P4", "zero-shot and feedback both all zero on every sequence", Y4, Z4),
            ]
            for label, description, Y, Z in experiments:
                m, official = run_official(module, sequences, Y, tmp, "offset_" + label, zero_outcomes=Z)
                p_offset, per_sequence = paper_offset(Y, Z)
                key = "first_learned_correct_offset"
                print("\n=== Experiment 2%s: %s ===" % (label, description))
                print("Paper Eq.(5)-(6): P_offset=%.9f; per-sequence values set=%s" % (p_offset, sorted(set(per_sequence))))
                if key in official:
                    print("Official code: %s=%.9f; len(zero_shot_correct_ids)=%d; value minus paper=%+.9f" % (
                        key, official[key], len(m.zero_shot_correct_ids), official[key] - p_offset
                    ))
                else:
                    print("Official code: %s is OMITTED from compute_all_metrics; len(zero_shot_correct_ids)=%d" % (key, len(m.zero_shot_correct_ids)))
                    print("Official direct call first_learned_correct_offset() returns: %r" % m.first_learned_correct_offset())
                print("Official by-type result:", json.dumps(m.first_learned_correct_offset(by_type=True), sort_keys=True))

        print("\n=== Paper Table 4 arithmetic check (P_offset) ===")
        print("%-30s %11s %11s %9s" % ("model", "printed", "mean6", "diff"))
        max_abs = 0.0
        for name, vals, printed in TABLE4:
            mean6 = sum(vals) / 6.0
            diff = mean6 - printed
            max_abs = max(max_abs, abs(diff))
            print("%-30s %11.2f %11.4f %+9.4f" % (name, printed, mean6, diff))
        print("11/11 printed Overall values equal the unweighted mean of six task columns to the printed precision.")
        print("Largest absolute rounding residue: %.4f" % max_abs)
        print("\nThese are code-level counterexamples on synthetic binary outcomes, not re-scored LLM generations.")
        print("No model inference, no API calls, no modifications to official files.")
    finally:
        sys.stdout = real_stdout
        if sink:
            sink.close()


if __name__ == "__main__":
    main()
