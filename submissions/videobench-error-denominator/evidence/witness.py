#!/usr/bin/env python3
"""Stdlib AST witness for Video-Bench's static-quality error denominator.

Usage:
  PYTHONDONTWRITEBYTECODE=1 python evidence/witness.py --upstream fixed_staticquality.py
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import re
from pathlib import Path

EXPECTED_SHA256 = "02795b1785e631cdaf3755a4d47fcbbcef4b4686bdce23789111cbe5ecad0ae0"


def module_of(node: ast.AST) -> ast.Module:
    return ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[]))


def find_nodes(tree: ast.AST):
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "eval")
    match_assign = next(n for n in ast.walk(fn)
                        if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == "match" for t in n.targets))
    branch = next(n for n in ast.walk(fn)
                  if isinstance(n, ast.If)
                  and isinstance(n.test, ast.Name) and n.test.id == "match")
    aug = [n for n in ast.walk(fn) if isinstance(n, ast.AugAssign)]
    total_aug = next(n for n in aug if isinstance(n.op, ast.Add) and "total_score" in ast.unparse(n.target))
    count_aug = next(n for n in aug if isinstance(n.op, ast.Add) and "count" in ast.unparse(n.target))
    return match_assign, branch, total_aug, count_aug


def execute_upstream_step(nodes, response: str, total: float = 0.0, count: int = 0):
    match_assign, branch, total_aug, count_aug = nodes
    env = {
        "re": re,
        "response_content": response,
        "modelname": "demo",
        "i": 0,
        "results": {0: {}},
        "model_scores": {"demo": {"total_score": total, "count": count}},
    }
    try:
        exec(compile(module_of(match_assign), "<upstream AST>", "exec"), env, env)
        exec(compile(module_of(branch), "<upstream AST>", "exec"), env, env)
        env["results"][0]["demo"] = env["video_score"]
        exec(compile(module_of(total_aug), "<upstream AST>", "exec"), env, env)
        exec(compile(module_of(count_aug), "<upstream AST>", "exec"), env, env)
        return {
            "response": response,
            "match": bool(env["match"]),
            "video_score": env["video_score"],
            "stored_result": env["results"][0]["demo"],
            "total_score": env["model_scores"]["demo"]["total_score"],
            "count": env["model_scores"]["demo"]["count"],
            "exception": None,
        }
    except Exception as exc:
        # This mirrors lines 96-98: the outer per-video try/except stores Error,
        # while the accumulator remains unchanged because += count was never reached.
        env["results"][0]["demo"] = "Error"
        return {
            "response": response,
            "match": bool(env.get("match")),
            "video_score": env.get("video_score"),
            "stored_result": env["results"][0]["demo"],
            "total_score": env["model_scores"]["demo"]["total_score"],
            "count": env["model_scores"]["demo"]["count"],
            "exception": type(exc).__name__ + ": " + str(exc),
        }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", required=True)
    args = ap.parse_args()
    path = Path(args.upstream)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"SHA-256 mismatch: {digest} != {EXPECTED_SHA256}")
    tree = ast.parse(raw.decode("utf-8"), filename=str(path))
    nodes = find_nodes(tree)

    cases = [
        ("normal_low", "- video: 1 ,because clear"),
        ("normal_high", "- video: 5 ,because sharp"),
        ("malformed_no_digits", "- video: x ,because unclear"),
        ("empty_response", ""),
    ]
    results = []
    for name, response in cases:
        result = execute_upstream_step(nodes, response)
        result["case"] = name
        results.append(result)

    # One good video followed by one malformed video. The code's reported mean
    # is 5/1 because the malformed item never increments count. Counting it as a
    # zero-result failure would give 5/2 = 2.5 under the paper's all-video mean.
    first = execute_upstream_step(nodes, "- video: 5 ,because good")
    second = execute_upstream_step(nodes, "- video: x ,because malformed",
                                   first["total_score"], first["count"])
    actual_mean = first["total_score"] / first["count"]
    all_video_zero_mean = first["total_score"] / 2
    results.append({
        "case": "two_video_denominator",
        "first": first,
        "second": second,
        "reported_mean_after_outer_loop": actual_mean,
        "all_video_mean_if_error_counts_zero": all_video_zero_mean,
        "difference": actual_mean - all_video_zero_mean,
    })

    out = {
        "upstream_sha256": digest,
        "ast_executed": ["match assignment", "if match branch", "total_score += video_score", "count += 1"],
        "cases": results,
        "conclusion": "A no-digit response assigns Error and raises TypeError at total_score += video_score; the outer handler stores Error but leaves count unchanged, so the later mean excludes that video.",
    }
    out_path = path.parent / "witness-results.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
