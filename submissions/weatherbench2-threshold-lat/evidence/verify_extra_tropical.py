#!/usr/bin/env python3
"""Zero-dependency AST witness for WeatherBench 2 ExtraTropicalRegion.

The upstream file is supplied by --upstream. This witness verifies its SHA-256,
extracts the real ExtraTropicalRegion.apply method with AST, and executes that
method against small list-like stand-ins. No third-party package is imported.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
from pathlib import Path

EXPECTED_SHA256 = "c7815d9843131d094dec41b56f9d4179d950f2178570d9595d0c8602c29070cf"
UPSTREAM_COMMIT = "d2c6a1553a0c532332d4c2d3be285508c514bfc2"


class Vector:
    def __init__(self, values):
        self.values = list(values)

    def __ge__(self, other):
        return Vector([value >= other for value in self.values])

    def __mul__(self, other):
        if isinstance(other, Vector):
            return Vector([a * b for a, b in zip(self.values, other.values)])
        return Vector([a * other for a in self.values])

    def astype(self, _dtype):
        return Vector([float(value) for value in self.values])

    def __repr__(self):
        return repr(self.values)


class FakeNumpy:
    @staticmethod
    def abs(value):
        return Vector([abs(item) for item in value.values])


class Dataset:
    def __init__(self, latitudes):
        self.latitude = Vector(latitudes)


def load_upstream_apply(path):
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(
            f"SHA256_MISMATCH expected={EXPECTED_SHA256} actual={digest}"
        )
    tree = ast.parse(raw.decode("utf-8"), filename=str(path))
    method = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "ExtraTropicalRegion":
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == "apply":
                    method = ast.fix_missing_locations(item)
                    break
    if method is None:
        raise SystemExit("ExtraTropicalRegion.apply not found")
    # Remove annotations so the extracted method has no dependency on xarray/t.
    method = ast.fix_missing_locations(ast.parse(ast.unparse(method)).body[0])
    method.returns = None
    for arg in [*method.args.posonlyargs, *method.args.args, *method.args.kwonlyargs]:
        arg.annotation = None
    namespace = {"np": FakeNumpy()}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(path), "exec"), namespace)
    return namespace["apply"]


def expected_mask(latitudes, threshold):
    return [float(abs(latitude) >= threshold) for latitude in latitudes]


def run_case(apply, label, threshold, latitudes):
    dataset = Dataset(latitudes)
    weights = Vector([1.0] * len(latitudes))
    # Constructor semantics are represented by the threshold argument. The
    # upstream apply method receives self but uses a literal 20 in its body.
    result = apply(type("Region", (), {"threshold_lat": threshold})(), dataset, weights)
    observed = result[1].values
    expected = expected_mask(latitudes, threshold)
    print(f"{label}: threshold_lat={threshold!r} observed={observed} expected={expected}")
    return observed == expected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True, help="fixed upstream regions.py")
    args = parser.parse_args()
    apply = load_upstream_apply(args.upstream)
    print(f"upstream_commit={UPSTREAM_COMMIT}")
    print(f"verified_sha256={EXPECTED_SHA256}")
    latitudes = [-60, -30, 0, 30, 60]
    results = {
        "normal_default": run_case(apply, "normal_default", 20, latitudes),
        "counterexample_45": run_case(apply, "counterexample_45", 45, latitudes),
        "boundary_0": run_case(apply, "boundary_0", 0, latitudes),
        "boundary_60": run_case(apply, "boundary_60", 60, latitudes),
    }
    print("pass_normal_default=%s" % results["normal_default"])
    print("pass_counterexample_45=%s" % results["counterexample_45"])
    print("pass_boundary_0=%s" % results["boundary_0"])
    print("pass_boundary_60=%s" % results["boundary_60"])
    if not results["normal_default"] or any(
        results[name] for name in ("counterexample_45", "boundary_0", "boundary_60")
    ):
        raise SystemExit("witness expectation failed")


if __name__ == "__main__":
    main()
