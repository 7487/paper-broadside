#!/usr/bin/env python3
"""Standard-library AST witness for OmniAnomaly adjust_predicts() line-59 index-0 omission.

Reads --upstream <UPSTREAM_ROOT>/omni_anomaly/eval_methods.py, verifies its SHA-256,
extracts adjust_predicts and calc_point2point via AST (never copying upstream source),
and compares t=0 anomaly segments against shifted t=1 controls.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path

EXPECTED_SHA256 = "814b5649e74cf5b8d256b3967f61fb90ffc29bee9523c75e79abc11be7396bd3"


class MiniArray:
    """Minimal list-backed 1D array implementing only operations used by upstream functions."""

    def __init__(self, data):
        self.data = list(data)

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        return self.data[idx]

    def __setitem__(self, idx, val):
        self.data[idx] = val

    def __lt__(self, other):
        return MiniArray([x < other for x in self.data])

    def __gt__(self, other):
        return MiniArray([x > other for x in self.data])

    def __mul__(self, other):
        if isinstance(other, MiniArray):
            return MiniArray([float(a) * float(b) for a, b in zip(self.data, other.data)])
        return MiniArray([float(a) * float(other) for a in self.data])

    def __rmul__(self, other):
        return self.__mul__(other)

    def __rsub__(self, other):
        return MiniArray([float(other) - float(a) for a in self.data])

    def tolist(self):
        return [bool(x) if isinstance(x, bool) else x for x in self.data]


class MiniNumpy:
    @staticmethod
    def asarray(x):
        if isinstance(x, MiniArray):
            return MiniArray(x.data)
        return MiniArray(x)

    @staticmethod
    def sum(x):
        if isinstance(x, MiniArray):
            return float(sum(x.data))
        return float(sum(x))


def load_upstream(path: Path):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"SHA-256 mismatch: expected {EXPECTED_SHA256}, got {digest}")
    tree = ast.parse(raw.decode("utf-8"), filename=str(path))
    wanted = {"adjust_predicts", "calc_point2point"}
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    if len(nodes) != 2:
        raise SystemExit("Expected adjust_predicts and calc_point2point in upstream file")
    mod = ast.Module(body=nodes, type_ignores=[])
    ast.fix_missing_locations(mod)
    ns = {"np": MiniNumpy}
    exec(compile(mod, filename="<upstream eval_methods.py AST>", mode="exec"), ns)
    return ns["adjust_predicts"], ns["calc_point2point"], digest


def reference_point_adjust(score, label, threshold):
    """Exact paper §5.1 point-adjust: backfill all indices down to 0 inclusive."""
    pred = [s < threshold for s in score]
    actual = [y > 0.1 for y in label]
    state = False
    count = 0
    latency = 0
    for i in range(len(score)):
        if actual[i] and pred[i] and not state:
            state = True
            count += 1
            for j in range(i, -1, -1):
                if not actual[j]:
                    break
                if not pred[j]:
                    pred[j] = True
                    latency += 1
        elif not actual[i]:
            state = False
        if state:
            pred[i] = True
    return pred, latency / (count + 1e-4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", required=True, type=Path)
    ap.add_argument("--json-out", type=Path)
    args = ap.parse_args()

    adjust_predicts, calc_point2point, digest = load_upstream(args.upstream)

    specs = [
        ("t0_two_point_hit_at_1", [0.20, 0.05], [1, 1], 0.10),
        ("t1_shifted_control_hit_at_2", [0.20, 0.20, 0.05], [0, 1, 1], 0.10),
        ("t0_three_point_hit_at_2", [0.20, 0.20, 0.05], [1, 1, 1], 0.10),
        ("t0_hit_at_0_forward_fill_control", [0.05, 0.20], [1, 1], 0.10),
        ("no_anomaly_control", [0.20, 0.20], [0, 0], 0.10),
        ("exact_threshold_strict_lt_boundary", [0.10, 0.10], [1, 1], 0.10),
    ]
    rows = []
    for name, score, label, thr in specs:
        up_pred, up_lat = adjust_predicts(score, label, threshold=thr, calc_latency=True)
        up_f1, up_p, up_r, *_ = calc_point2point(up_pred, MiniArray(label))
        ref_pred, ref_lat = reference_point_adjust(score, label, thr)
        ref_f1, ref_p, ref_r, *_ = calc_point2point(MiniArray(ref_pred), MiniArray(label))
        rows.append({
            "case": name,
            "score": score,
            "label": label,
            "threshold": thr,
            "upstream_pred": up_pred.tolist(),
            "reference_pred": ref_pred,
            "upstream_f1": round(up_f1, 6),
            "reference_f1": round(ref_f1, 6),
            "upstream_recall": round(up_r, 6),
            "reference_recall": round(ref_r, 6),
            "upstream_latency": round(up_lat, 6),
            "reference_latency": round(ref_lat, 6),
            "matches_paper_definition": up_pred.tolist() == ref_pred,
        })

    # Additional branch coverage: calc_latency=False, pred override, length mismatch
    no_lat = adjust_predicts([0.20, 0.05], [1, 1], threshold=0.10, calc_latency=False).tolist()
    pred_override = adjust_predicts([0.99, 0.99], [1, 1], threshold=0.10, pred=MiniArray([False, True])).tolist()
    try:
        adjust_predicts([0.20], [1, 1], threshold=0.10)
        len_guard = "unexpectedly accepted"
    except ValueError as exc:
        len_guard = f"ValueError: {exc}"

    out = {
        "upstream_commit": "7fb0e0acf89ea49908896bcc9f9e80fcfff6baf4",
        "upstream_sha256": digest,
        "bug_line": "omni_anomaly/eval_methods.py:59 uses range(i, 0, -1) instead of range(i, -1, -1)",
        "cases": rows,
        "extra_branches": {
            "calc_latency_false_t0": no_lat,
            "pred_override_t0": pred_override,
            "length_mismatch_guard": len_guard,
        },
    }
    encoded = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    if args.json_out:
        args.json_out.write_text(encoded, encoding="utf-8")
    print(encoded, end="")


if __name__ == "__main__":
    main()
