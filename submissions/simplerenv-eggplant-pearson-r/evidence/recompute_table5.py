#!/usr/bin/env python3
"""独立复算 SimplerEnv (CoRL 2024, PMLR 270 Table 3 / arXiv:2405.05941v1 Table V) 指标。

仅使用 Python 3 标准库，验证：
1. WidowX + Bridge 全部 8 列的 Pearson r（论文 3 位小数、论文真机+精确仿真分数、官方代码真机+精确仿真分数）；
2. Put Eggplant in Yellow Basket 精确分数（1/30 vs 1/20）下的 Pearson r；
3. Figure 4 (PMLR 270, p. 7) / Fig. 7 (arXiv, p. 8) 的 8 列平均 Pearson r；
4. 论文表格与官方代码真机成功率对试次数分母 N=24 / 30 / 20 的兼容性。
"""

from __future__ import annotations

import math
from typing import Iterable, List, Sequence, Tuple


def pearson_r(xs: Sequence[float], ys: Sequence[float]) -> float:
    """计算两个等长数值序列的样本 Pearson 相关系数。

    参数:
        xs: 第一个数值序列（例如真机成功率）。
        ys: 第二个数值序列（例如仿真成功率）。

    返回值:
        float: 区间 [-1.0, 1.0] 内的 Pearson 相关系数。

    异常:
        ValueError: 当两序列长度不等、长度小于 2 或任一序列方差为 0 时抛出。
    """
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("Input sequences must have equal length >= 2.")
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    dx = [x - mx for x in xs]
    dy = [y - my for y in ys]
    num = sum(a * b for a, b in zip(dx, dy))
    den = math.sqrt(sum(a * a for a in dx) * sum(b * b for b in dy))
    if den == 0.0:
        raise ValueError("Zero variance sequence encountered.")
    return num / den


def check_denominator_compat(
    values: Iterable[float], denom: int
) -> Tuple[bool, List[Tuple[float, int, float]]]:
    """检验一组保留三位小数的成功率是否全部与给定试验次数分母兼容。

    判断标准：对每个值 v，存在整数 k ∈ [0, denom] 使得 round(k / denom, 3) == round(v, 3)。

    参数:
        values: 待检验的三位小数成功率序列。
        denom: 候选试验总次数 N（必须为正整数）。

    返回值:
        Tuple[bool, List[Tuple[float, int, float]]]:
            - bool: 是否全部兼容；
            - list: 不兼容项列表，每项为 (原值, 最接近整数分子 k, round(k / denom, 3))。

    异常:
        ValueError: 当 denom <= 0 时抛出。
    """
    if denom <= 0:
        raise ValueError("Denominator must be positive.")
    mismatches: List[Tuple[float, int, float]] = []
    for v in values:
        k = round(v * denom)
        nearest = round(k / denom, 3)
        if nearest != round(v, 3):
            mismatches.append((v, k, nearest))
    return (len(mismatches) == 0), mismatches


def main() -> None:
    """运行全部四项数值一致性复算并打印结构化结果。

    参数:
        无。

    返回值:
        None。

    异常:
        无（内部调用若输入合法则不抛出异常）。
    """
    # 策略顺序固定为: RT-1-X (24 trials), Octo-Base (3 seeds * 24 = 72 trials), Octo-Small (3 seeds * 24 = 72 trials)
    # 8 列完整数据取自 PMLR 270 Table 3 (p. 19) / arXiv:2405.05941v1 Table V (p. 19)
    # 官方代码真机字典取自 simpler-env/SimplerEnv @ eddb5690749a1e34267807c0f7b5eede323918d7:
    #   - tools/calc_metrics_evaluation_videos.py L855-892
    #   - simpler_env/utils/metrics.py L49-68, L112-132
    columns = [
        {
            "name": "Put Spoon - Grasp",
            "paper_real": [0.042, 0.500, 0.542],
            "code_real": [0.042, 0.500, 0.542],
            "paper_sim": [0.167, 0.347, 0.778],
            "exact_sim": [4 / 24, 25 / 72, 56 / 72],
            "reported": 0.778,
        },
        {
            "name": "Put Spoon - Success",
            "paper_real": [0.000, 0.333, 0.417],
            "code_real": [0.000, 0.333, 0.417],
            "paper_sim": [0.000, 0.125, 0.472],
            "exact_sim": [0 / 24, 9 / 72, 34 / 72],
            "reported": 0.827,
        },
        {
            "name": "Put Carrot - Grasp",
            "paper_real": [0.167, 0.500, 0.208],
            "code_real": [0.167, 0.500, 0.208],
            "paper_sim": [0.208, 0.528, 0.278],
            "exact_sim": [5 / 24, 38 / 72, 20 / 72],
            "reported": 0.995,
        },
        {
            "name": "Put Carrot - Success",
            "paper_real": [0.000, 0.250, 0.083],
            "code_real": [0.000, 0.250, 0.083],
            "paper_sim": [0.042, 0.083, 0.097],
            "exact_sim": [1 / 24, 6 / 72, 7 / 72],
            "reported": 0.575,
        },
        {
            "name": "Stack Block - Grasp",
            "paper_real": [0.000, 0.292, 0.583],
            "code_real": [0.000, 0.292, 0.583],
            "paper_sim": [0.083, 0.319, 0.403],
            "exact_sim": [2 / 24, 23 / 72, 29 / 72],
            "reported": 0.964,
        },
        {
            "name": "Stack Block - Success",
            "paper_real": [0.000, 0.000, 0.125],
            "code_real": [0.000, 0.000, 0.125],
            "paper_sim": [0.000, 0.000, 0.042],
            "exact_sim": [0 / 24, 0 / 72, 3 / 72],
            "reported": 1.000,
        },
        {
            "name": "Put Eggplant - Grasp",
            "paper_real": [0.033, 0.400, 0.700],
            "code_real": [0.000, 0.400, 0.600],
            "paper_sim": [0.000, 0.667, 0.875],
            "exact_sim": [0 / 24, 48 / 72, 63 / 72],
            "reported": 0.995,
        },
        {
            "name": "Put Eggplant - Success",
            "paper_real": [0.000, 0.233, 0.433],
            "code_real": [0.000, 0.250, 0.400],
            "paper_sim": [0.000, 0.431, 0.569],
            "exact_sim": [0 / 24, 31 / 72, 41 / 72],
            "reported": 0.990,
        },
    ]

    print("=== 1. Table 3 / Table V Pearson r recomputation (8 columns) ===")
    header = (
        f"{'Column':<24} | {'Paper(3dec)':>11} | {'Paper(exactSim)':>15} "
        f"| {'CodeReal+exSim':>14} | {'Reported':>8}"
    )
    print(header)
    print("-" * len(header))

    r_code_list: List[float] = []
    r_paper_exact_sim_list: List[float] = []
    r_reported_list: List[float] = []

    for col in columns:
        # 校验精确仿真分数四舍五入后与论文表格三位小数完全一致
        assert [round(x, 3) for x in col["exact_sim"]] == col["paper_sim"], col["name"]

        r_p3 = pearson_r(col["paper_real"], col["paper_sim"])
        r_pe = pearson_r(col["paper_real"], col["exact_sim"])
        r_ce = pearson_r(col["code_real"], col["exact_sim"])
        rep = col["reported"]

        r_code_list.append(r_ce)
        r_paper_exact_sim_list.append(r_pe)
        r_reported_list.append(rep)

        print(
            f"{col['name']:<24} | {r_p3:11.6f} | {r_pe:15.6f} "
            f"| {r_ce:14.6f} | {rep:8.3f}"
        )

    print()
    print("=== 2. Put Eggplant exact-fraction check (1/30 vs 1/20) ===")
    egg_grasp_sim = [0 / 24, 48 / 72, 63 / 72]
    egg_succ_sim = [0 / 24, 31 / 72, 41 / 72]

    r_grasp_30 = pearson_r([1 / 30, 12 / 30, 21 / 30], egg_grasp_sim)
    r_succ_30 = pearson_r([0 / 30, 7 / 30, 13 / 30], egg_succ_sim)
    r_grasp_20 = pearson_r([0 / 20, 8 / 20, 12 / 20], egg_grasp_sim)
    r_succ_20 = pearson_r([0 / 20, 5 / 20, 8 / 20], egg_succ_sim)

    print(
        f"Grasp Eggplant (Paper 1/30 vs exact sim): {r_grasp_30:.6f} -> {r_grasp_30:.3f} "
        f"(reported 0.995, diff {r_grasp_30 - 0.995:+.6f})"
    )
    print(
        f"Success        (Paper 1/30 vs exact sim): {r_succ_30:.6f} -> {r_succ_30:.3f} "
        f"(reported 0.990, diff {r_succ_30 - 0.990:+.6f})"
    )
    print(
        f"Grasp Eggplant (Code  1/20 vs exact sim): {r_grasp_20:.6f} -> {r_grasp_20:.3f} "
        f"(reported 0.995, diff {r_grasp_20 - 0.995:+.6f})"
    )
    print(
        f"Success        (Code  1/20 vs exact sim): {r_succ_20:.6f} -> {r_succ_20:.3f} "
        f"(reported 0.990, diff {r_succ_20 - 0.990:+.6f})"
    )

    print()
    print("=== 3. 8-column average Pearson r (Figure 4 in PMLR 270 / Fig. 7 in arXiv) ===")
    mean_reported = sum(r_reported_list) / len(r_reported_list)
    mean_code = sum(r_code_list) / len(r_code_list)
    mean_paper_exact_30 = (sum(r_paper_exact_sim_list[:6]) + r_grasp_30 + r_succ_30) / 8

    print("Reported in Figure (BridgeData V2) : 0.890")
    print(f"Mean of 8 reported r values        : {mean_reported:.6f} -> {mean_reported:.3f}")
    print(f"Mean using Code 1/20 Eggplant real : {mean_code:.6f} -> {mean_code:.3f}")
    print(f"Mean using Paper 1/30 Eggplant real: {mean_paper_exact_30:.6f} -> {mean_paper_exact_30:.3f}")

    print()
    print("=== 4. Trial-count denominator compatibility check (24 vs 30 vs 20) ===")
    paper_egg_vals = [0.033, 0.400, 0.700, 0.000, 0.233, 0.433]
    code_egg_vals = [0.000, 0.400, 0.600, 0.000, 0.250, 0.400]

    for label, vals in [
        ("Paper Table 3/V Eggplant Real", paper_egg_vals),
        ("Official Code Eggplant Real", code_egg_vals),
    ]:
        for denom in (24, 30, 20):
            ok, mismatches = check_denominator_compat(vals, denom)
            print(f"{label} compatible with N={denom}: {ok}")
            if mismatches:
                detail = ", ".join(
                    f"{v:.3f} (nearest {k}/{denom}={nearest:.3f})"
                    for v, k, nearest in mismatches
                )
                print(f"  mismatched values: {detail}")


if __name__ == "__main__":
    main()
