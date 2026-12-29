# ALFRED 的目标条件成功率：论文按回合平均，公开评测代码按条件数加权

[ALFRED: A Benchmark for Interpreting Grounded Instructions for Everyday Tasks](https://openaccess.thecvf.com/content_CVPR_2020/papers/Shridhar_ALFRED_A_Benchmark_for_Interpreting_Grounded_Instructions_for_Everyday_Tasks_CVPR_2020_paper.pdf)（CVPR 2020，第 10745 页 §5.1，另见 [arXiv:1912.01734v2](https://arxiv.org/abs/1912.01734v2)，2020-03-31）把 Goal-Condition Success 的最终分数定义为各回合目标条件完成率的平均值。公开的本地验证脚本先把已完成条件数相加，再除以全部条件数。因任务所需条件数不同，同一批结果可得到不同分数，甚至出现相反排序。

这里仅核查表 3 对应的普通 Goal-Cond 指标，不涉及括号内的路径加权指标、整任务成功率或表 4 的子目标评测。

## 哪里不同

令第 $i$ 个回合完成 $c_i$ 个条件，共需 $d_i$ 个条件，$r_i=c_i/d_i$。在相同的 $N$ 个已记录回合上，两种算法为

$$
G_{\mathrm{paper}}=\frac{1}{N}\sum_i r_i,
\qquad
G_{\mathrm{code}}=\frac{\sum_i c_i}{\sum_i d_i}
=\sum_i\frac{d_i}{\sum_j d_j}r_i.
$$

[本地评测入口说明](https://github.com/askforalfred/alfred/blob/f91f4c0c96c7a29f33d0557f86b0a21035379b3b/models/README.md#L20-L32)通过[默认任务分支](https://github.com/askforalfred/alfred/blob/f91f4c0c96c7a29f33d0557f86b0a21035379b3b/models/eval/eval_seq2seq.py#L51-L58)调用 EvalTask。[单回合记录](https://github.com/askforalfred/alfred/blob/f91f4c0c96c7a29f33d0557f86b0a21035379b3b/models/eval/eval_task.py#L109-L151)保存了分子、分母和比例。汇总时 [EvalTask.get_metrics](https://github.com/askforalfred/alfred/blob/f91f4c0c96c7a29f33d0557f86b0a21035379b3b/models/eval/eval_task.py#L170-L206) 使用分子之和与分母之和，第 187 行计算的 pc 进入最终结果。四条件回合的权重是单条件回合的四倍。回合等权回答的是随机抽一条指令时平均完成多少比例，条件等权回答的是随机抽一个条件时完成的概率。

[2020-03-28 的代码](https://github.com/askforalfred/alfred/blob/cd2364252b146361e4cc860faeecdec5888a1eb0/models/eval/eval_task.py#L170-L206)使用 postcondition 这个名称，采取同一算法。[官方勘误](https://github.com/askforalfred/alfred/blob/f91f4c0c96c7a29f33d0557f86b0a21035379b3b/models/ERRATA.md)修订了表 4 的 Goto 判据，未涉及这里的汇总。

## 真实的验证集权重

固定 [oct21.json](https://github.com/askforalfred/alfred/blob/f91f4c0c96c7a29f33d0557f86b0a21035379b3b/data/splits/oct21.json)，每个 (task, repeat_idx) 计一个回合，同一示范的不同语言标注分别计数。[七类任务的条件计数](https://github.com/askforalfred/alfred/blob/f91f4c0c96c7a29f33d0557f86b0a21035379b3b/env/tasks.py#L138-L464)取决于任务类型和是否要求切片。简单放置基础值为 1，放置两个对象和灯下观察为 2，其余为 3。要求切片时，放置两个对象增加 2，其余增加 1。

| 划分 | 示范 | 回合 | 1 条件 | 2 条件 | 3 条件 | 4 条件 | 总条件 |
|---|---:|---:|---:|---:|---:|---:|---:|
| valid_seen | 251 | 820 | 142 | 212 | 321 | 145 | 2109 |
| valid_unseen | 255 | 821 | 100 | 239 | 386 | 96 | 2120 |

用[官方 JSON 包说明](https://github.com/askforalfred/alfred/blob/f91f4c0c96c7a29f33d0557f86b0a21035379b3b/data/download_data.sh#L14-L20)指向的 2.1.0 数据复核。两个验证集共 506 份轨迹，逐份读取 task_type 和 pddl_params，调用对应任务类的 goal_conditions_met。传入只含一个空容器、空物品栏和空处理记录的模拟状态，只取返回的条件总数。按划分展开后的 1,641 个分母都与下方路径算法一致。此处没有用模拟状态估计真实模型的完成率。

## 同一批回合可以得到相反排序

以下是构造的计分测试，只有分母来自真实划分。对 valid_unseen 全部 821 个回合，A 只在单条件回合全部完成，B 只在四条件回合全部完成，其余均完成 0 个条件。

| 构造记录 | 论文逐回合平均 | 代码合并条件 |
|---|---:|---:|
| A | 100 ÷ 821 = 12.18% | 100 ÷ 2120 = 4.72% |
| B | 96 ÷ 821 = 11.69% | 384 ÷ 2120 = 18.11% |

逐回合平均时 A 领先 0.49 个百分点，合并条件后 B 领先 13.40 个百分点。单独运行上述两个版本的 get_metrics，输入对应成功与失败列表，返回值与右列一致。路径权重统一置 1，未用于 pc。全成功与全失败两个对照在两版均为 100% 和 0%。

还能算出仅由权重造成的最大绝对差。两个权重向量之差的总和为零，且每个完成率都在 0 和 1 之间。让正差项完成率为 1、负差项为 0 即达到上界，反过来达到相反方向的界。

$$
\max_{0\le r_i\le1}|G_{\mathrm{paper}}-G_{\mathrm{code}}|
=\frac12\sum_i\left|\frac1N-\frac{d_i}{\sum_j d_j}\right|.
$$

两折的平均条件数都在 2 和 3 之间，因此只完成一、二条件回合的构造 C 即可达到上界。valid_seen 为 16.33 个百分点，valid_unseen 为 14.03 个百分点。这是计分函数允许的极值，不代表任何实测模型的偏差，也未证明这样的策略能在模拟器中实现。

## 复核及边界

在固定提交的仓库根目录运行以下 Python 3 代码，只需划分文件。输出依次为计数、三组构造的两种得分（百分数）和上界（百分点）。

~~~python
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

splits = json.loads(Path("data/splits/oct21.json").read_text())
ids = {k: {r["task"].split("/")[-1] for r in rows} for k, rows in splits.items()}
assert all(not (a & b) for a, b in combinations(ids.values(), 2))
base = {
    "pick_and_place_simple": 1, "pick_two_obj_and_place": 2,
    "look_at_obj_in_light": 2, "pick_and_place_with_movable_recep": 3,
    "pick_clean_then_place_in_recep": 3, "pick_heat_then_place_in_recep": 3,
    "pick_cool_then_place_in_recep": 3,
}

def denominator(row):
    task, obj, *_ = row["task"].split("/")[0].split("-")
    extra = 2 if task == "pick_two_obj_and_place" else 1
    return base[task] + extra * obj.endswith("Sliced")

for fold in ("valid_seen", "valid_unseen"):
    ds = list(map(denominator, splits[fold]))
    n, total = len(ds), sum(ds)
    print(fold, n, Counter(ds), total)
    for name, bins in [("A", {1}), ("B", {4}), ("C", {1, 2})]:
        episode = sum(d in bins for d in ds) / n
        pooled = sum(d for d in ds if d in bins) / total
        print(name, round(100 * episode, 4), round(100 * pooled, 4))
    print("max gap (pp)", round(50 * sum(abs(1/n - d/total) for d in ds), 4))
~~~

若按条件等权是作者本意，明确这一点即可消除复现歧义。两种得分之差等于回合条件数与完成率的总体协方差除以平均条件数（代码减论文）。条件数更多的任务完成率更高时，代码得分更高，反之更低。差值可以为零。

本次没有取得表 3 所用的逐回合完成记录，没有运行模型、THOR 或私有排行榜。无法从公开代码推断表 3 当时采用哪一种汇总，也不能断言真实模型分数被高估或排名已反转。若能提供当时的评测提交和每个回合的完成数及总数，就可直接核查。建议在同一批回合上并列报告两项，并注明缺失回合的处理方式。

Codex 完成选题、材料检索、代码核对、计算、构造测试和起草。两个代码版本及数据均来自同一作者项目，未做独立模型复现。第三方材料仅链接，沿用原许可。原创文档和代码按 MIT 提供，原创统计按 CC BY 4.0 提供。
