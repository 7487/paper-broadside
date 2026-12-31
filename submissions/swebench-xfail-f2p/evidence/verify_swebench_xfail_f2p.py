#!/usr/bin/env python3
"""Run pinned SWE-bench grading logic on a real Verified instance's test IDs.

This is original witness code. It does not copy SWE-bench source. At run time
it loads grading.py from --upstream after checking its SHA-256, then calls the
upstream get_eval_tests_report function. Import-only stubs satisfy the optional
log-parser registry because this witness exercises the report path, not log
parsing or Docker.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import types
from pathlib import Path

EXPECTED_GRADING_SHA256 = "a095273010175001a6779e365b3b77abb8657c7ac2e4f80b4bc360faa6f09483"
GRADING_RELATIVE = Path("swebench/harness/grading.py")

# Published FAIL_TO_PASS / PASS_TO_PASS values for the real
# SWE-bench_Verified instance scikit-learn__scikit-learn-14141.
INSTANCE_ID = "scikit-learn__scikit-learn-14141"
F2P = "sklearn/utils/tests/test_show_versions.py::test_get_deps_info"
P2P = [
    "sklearn/utils/tests/test_show_versions.py::test_get_sys_info",
    "sklearn/utils/tests/test_show_versions.py::test_show_versions_with_blas",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_upstream_grading(root: Path):
    """Load grading.py without importing Docker or the full parser registry."""
    package = types.ModuleType("swebench")
    package.__path__ = [str(root / "swebench")]
    harness = types.ModuleType("swebench.harness")
    harness.__path__ = [str(root / "swebench" / "harness")]
    sys.modules["swebench"] = package
    sys.modules["swebench.harness"] = harness

    load_module("swebench.harness.constants", root / "swebench/harness/constants/__init__.py")
    load_module("swebench.harness.infra_failure", root / "swebench/harness/infra_failure.py")
    load_module("swebench.types", root / "swebench/types.py")

    # get_eval_tests_report never consults PARSER_REGISTRY. This stub avoids
    # optional parser dependencies while leaving target functions untouched.
    parser_registry = types.ModuleType("swebench.harness.log_parsers")
    parser_registry.PARSER_REGISTRY = {}
    sys.modules["swebench.harness.log_parsers"] = parser_registry

    return load_module("swebench.harness.grading", root / GRADING_RELATIVE)


def status_map(status: str | None, p2p_status: str = "PASSED") -> dict[str, str]:
    values = {name: p2p_status for name in P2P}
    if status is not None:
        values[F2P] = status
    return values


def summarize(report: dict) -> dict:
    return {
        "f2p_success": report["FAIL_TO_PASS"]["success"],
        "f2p_failure": report["FAIL_TO_PASS"]["failure"],
        "p2p_success": report["PASS_TO_PASS"]["success"],
        "p2p_failure": report["PASS_TO_PASS"]["failure"],
    }


def run_case(grading, name: str, statuses: dict[str, str], eval_type, expected_f2p: str) -> dict:
    gold = {"FAIL_TO_PASS": [F2P], "PASS_TO_PASS": P2P}
    report = grading.get_eval_tests_report(statuses, gold, eval_type=eval_type)
    out = summarize(report)
    observed = "success" if F2P in out["f2p_success"] else "failure"
    if observed != expected_f2p:
        raise AssertionError(f"{name}: expected {expected_f2p}, got {observed}: {out}")
    return {
        "name": name,
        "eval_type": eval_type.value,
        "status_map": statuses,
        "report": out,
        "resolution_status": grading.get_resolution_status(report),
        "expected_f2p": expected_f2p,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", required=True, help="root of SWE-bench checkout at the pinned commit")
    parser.add_argument("--output-dir", required=True, help="new directory for this run's JSON and log")
    args = parser.parse_args()
    root = Path(args.upstream).expanduser().resolve()
    output = Path(args.output_dir).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    grading_path = root / GRADING_RELATIVE
    actual_sha = sha256(grading_path)
    if actual_sha != EXPECTED_GRADING_SHA256:
        raise SystemExit(f"grading.py SHA-256 mismatch: {actual_sha} != {EXPECTED_GRADING_SHA256}")
    grading = load_upstream_grading(root)
    c = grading.TestStatus
    e = grading.EvalType

    # Every case uses the real test IDs above. Status variations exercise the
    # fixed report branches, not invented task names or altered test text.
    cases = [
        run_case(grading, "xfail_f2p_real_instance", status_map(c.XFAIL.value), e.PASS_AND_FAIL, "success"),
        run_case(grading, "passed_f2p_normal_control", status_map(c.PASSED.value), e.PASS_AND_FAIL, "success"),
        run_case(grading, "skipped_f2p_boundary", status_map(c.SKIPPED.value), e.PASS_AND_FAIL, "failure"),
        run_case(grading, "failed_f2p_boundary", status_map(c.FAILED.value), e.PASS_AND_FAIL, "failure"),
        run_case(grading, "error_f2p_boundary", status_map(c.ERROR.value), e.PASS_AND_FAIL, "failure"),
        run_case(grading, "missing_f2p_boundary", status_map(None), e.PASS_AND_FAIL, "failure"),
        run_case(grading, "xfail_p2p_is_maintained", status_map(c.PASSED.value, c.XFAIL.value), e.PASS_AND_FAIL, "success"),
        run_case(grading, "skipped_p2p_is_maintained", status_map(c.PASSED.value, c.SKIPPED.value), e.PASS_AND_FAIL, "success"),
        run_case(grading, "fail_only_xfail_boundary", status_map(c.XFAIL.value), e.FAIL_ONLY, "success"),
        run_case(grading, "fail_only_skipped_boundary", status_map(c.SKIPPED.value), e.FAIL_ONLY, "success"),
    ]

    payload = {
        "upstream_commit": "02e7a74ffd0b707aab73d203fe87bdc7c76afc8e",
        "grading_relative_path": str(GRADING_RELATIVE),
        "grading_sha256": actual_sha,
        "instance_id": INSTANCE_ID,
        "real_fail_to_pass": F2P,
        "real_pass_to_pass": P2P,
        "cases": cases,
        "notes": [
            "The first case uses the issue-reported pytest outcome XFAIL for the real F2P test.",
            "The other cases vary only the upstream enum status to cover report branches with the same real test IDs.",
            "No Docker, pytest, model, or log parser was run. The target report function is loaded from pinned grading.py.",
        ],
    }
    (output / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
