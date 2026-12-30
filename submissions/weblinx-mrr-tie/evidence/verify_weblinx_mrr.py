#!/usr/bin/env python3
"""Minimal, dependency-free witness for the pre-fix WebLINX MRR tie case.

The script reimplements only the ranking line under review.  With --upstream it
also extracts the upstream ``mrr`` function from a downloaded fixed-commit file,
checks its SHA-256, and runs that function on the same tiny inputs.  It never
downloads files or imports the upstream package on its own.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


EXPECTED_SOURCES = {
    # MTEB immediately before PR #5136, merge parent d23207f...
    "5b64ee8440c50f109e8874289baf4ca73fa8a1bf67422ae04415fbb989d3b10a": "pre-fix",
    # MTEB PR #5136 merge commit 2922866...
    "cd316fa483fff537891980ce6e253358ef96c436b88bd4c1297a557543b8c137": "fixed",
}


def old_mrr(qrels: dict[str, dict[str, int]], results: dict[str, dict[str, float]], k: int) -> float:
    """Pre-#5136 score-only stable sort."""
    reciprocal_ranks: list[float] = []
    for query_id, doc_scores in results.items():
        ranked = sorted(doc_scores.items(), key=lambda item: item[1], reverse=True)
        relevant = {doc_id for doc_id, grade in qrels[query_id].items() if grade > 0}
        rr = 0.0
        for rank, (doc_id, _score) in enumerate(ranked[:k], start=1):
            if doc_id in relevant:
                rr = 1.0 / rank
                break
        reciprocal_ranks.append(rr)
    return sum(reciprocal_ranks) / len(reciprocal_ranks)


def fixed_mrr(qrels: dict[str, dict[str, int]], results: dict[str, dict[str, float]], k: int) -> float:
    """PR #5136 behavior, matching pytrec_eval's descending doc-id tie break."""
    reciprocal_ranks: list[float] = []
    for query_id, doc_scores in results.items():
        ranked = sorted(doc_scores.items(), key=lambda item: (item[1], item[0]), reverse=True)
        relevant = {doc_id for doc_id, grade in qrels[query_id].items() if grade > 0}
        rr = 0.0
        for rank, (doc_id, _score) in enumerate(ranked[:k], start=1):
            if doc_id in relevant:
                rr = 1.0 / rank
                break
        reciprocal_ranks.append(rr)
    return sum(reciprocal_ranks) / len(reciprocal_ranks)


def ndcg_at_k(qrels: dict[str, dict[str, int]], results: dict[str, dict[str, float]], k: int) -> float:
    """Binary nDCG for the same fixed tie order, for the 11-document witness only."""
    values: list[float] = []
    for query_id, doc_scores in results.items():
        ranked = sorted(doc_scores.items(), key=lambda item: (item[1], item[0]), reverse=True)[:k]
        dcg = sum(
            1.0 / __import__("math").log2(rank + 2)
            for rank, (doc_id, _score) in enumerate(ranked)
            if qrels[query_id].get(doc_id, 0) > 0
        )
        ideal_relevant = sum(1 for grade in qrels[query_id].values() if grade > 0)
        idcg = sum(1.0 / __import__("math").log2(rank + 2) for rank in range(min(k, ideal_relevant)))
        values.append(dcg / idcg if idcg else 0.0)
    return sum(values) / len(values)


def load_upstream_mrr(path: Path) -> tuple[str, Any]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    kind = EXPECTED_SOURCES.get(digest)
    if kind is None:
        raise SystemExit(f"SHA-256 不在固定来源清单中: {digest}")
    module = ast.parse(path.read_text(encoding="utf-8"))
    function = next((node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "mrr"), None)
    if function is None:
        raise SystemExit("固定来源中没有 mrr 函数")
    source = ast.get_source_segment(path.read_text(encoding="utf-8"), function)
    namespace: dict[str, Any] = {}
    exec("from __future__ import annotations\nfrom collections import defaultdict\n" + source, namespace)
    return kind, namespace["mrr"]


def build_cases() -> dict[str, dict[str, dict[str, Any]]]:
    # The positive is inserted first, matching the WebLINX task's reported
    # failure mode.  Every document is scored, and no row is filtered or skipped.
    tie3 = {"d_a": 0.5, "d_b": 0.5, "d_c": 0.5}
    tie3_reversed = {"d_c": 0.5, "d_b": 0.5, "d_a": 0.5}
    tie11 = {"d_a": 0.5, **{f"d_{letter}": 0.5 for letter in "bcdefghijk"}}
    distinct = {"d_a": 1.0, "d_b": 0.5, "d_c": 0.4}
    return {
        "three-way-tie": {"qrels": {"q1": {"d_a": 1}}, "results": {"q1": tie3}, "k": 10},
        "three-way-tie-reversed-insertion": {"qrels": {"q1": {"d_a": 1}}, "results": {"q1": tie3_reversed}, "k": 10},
        "eleven-way-tie": {"qrels": {"q1": {"d_a": 1}}, "results": {"q1": tie11}, "k": 10},
        "distinct-scores-control": {"qrels": {"q1": {"d_a": 1}}, "results": {"q1": distinct}, "k": 10},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, help="fixed retrieval_metrics.py downloaded by the operator")
    args = parser.parse_args()

    cases = build_cases()
    report: dict[str, Any] = {"cases": {}, "upstream": None}
    for name, case in cases.items():
        qrels, results, k = case["qrels"], case["results"], case["k"]
        old = old_mrr(qrels, results, k)
        fixed = fixed_mrr(qrels, results, k)
        row: dict[str, Any] = {"old_mrr_at_10": old, "fixed_mrr_at_10": fixed}
        if name == "eleven-way-tie":
            row["fixed_ndcg_at_10"] = ndcg_at_k(qrels, results, k)
        report["cases"][name] = row

    if args.upstream:
        kind, upstream_mrr = load_upstream_mrr(args.upstream)
        case = cases["three-way-tie"]
        upstream_result = upstream_mrr(case["qrels"], case["results"], [case["k"]])
        report["upstream"] = {"kind": kind, "sha256": hashlib.sha256(args.upstream.read_bytes()).hexdigest(), "mrr_at_10": upstream_result["MRR@10"][0]}

    expected = report["cases"]
    assert expected["three-way-tie"] == {"old_mrr_at_10": 1.0, "fixed_mrr_at_10": 1 / 3}
    assert expected["three-way-tie-reversed-insertion"] == {"old_mrr_at_10": 1 / 3, "fixed_mrr_at_10": 1 / 3}
    assert expected["eleven-way-tie"]["old_mrr_at_10"] == 1.0
    assert expected["eleven-way-tie"]["fixed_mrr_at_10"] == 0.0
    assert expected["eleven-way-tie"]["fixed_ndcg_at_10"] == 0.0
    assert expected["distinct-scores-control"] == {"old_mrr_at_10": 1.0, "fixed_mrr_at_10": 1.0}
    if report["upstream"]:
        if report["upstream"]["kind"] == "pre-fix":
            assert report["upstream"]["mrr_at_10"] == 1.0
        else:
            assert report["upstream"]["mrr_at_10"] == 1 / 3
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
