# 新主张 · ForesightSafety-VLA（arXiv:2606.27079v2）表 II 与表 III 的汇总对不上

## 一句话标题

ForesightSafety-VLA 表二与表三的 66 场景汇总对不上

## 一分钟读懂

ForesightSafety-VLA 用 66 个机器人场景测试视觉-语言-动作模型的安全表现。论文表 II 给四个模型的汇总成绩，表 III 按五个安全类别列出其中两个模型的分项。五类场景数是 9、5、39、6、7；把表 III 按场景数加权，本应得回表 II。但 ACT 的安全成本 CC 这样算是 0.43，表 II 却写 0.39。安全成本越低越好，这个差会影响读者对模型安全性的判断。可按下面手算；两表口径是否一致仍需作者核对逐回合记录。

## 原说法

论文 §V-A：每个模型-任务-设置组合报告 50 个回合的均值，汇总条件为 L0/W0/V0；§V-B：表 II 是 66 个基础场景的汇总，表 III 按五个 Safe-Core 类别列出 OpenVLA-oft 与 ACT 的分项。官方任务表给出的五类场景数为 9、5、39、6、7。论文未说明表 III 用了不同任务、回合或检查点。

## 动手核对

打开固定版本的 foresight_safety/paper_results.py，表 III 的 ACT CC 五个数是 0.40、0.54、0.47、0.34、0.29，对应场景数 9、5、39、6、7。请计算 (9×0.40 + 5×0.54 + 39×0.47 + 6×0.34 + 7×0.29) ÷ 66，再和表 II 的 ACT CC = 0.39 比较。得数更大还是更小？差多少？

## 核对结果

复算得 28.70/66 = 0.4348，两位小数应为 0.43，表 II 写 0.39，低 0.045。同法算 OpenVLA-oft 的 CC 为 0.20，表 II 写 0.18；六个可比值中五个超出两位小数舍入范围。即使五类权重任意取，ACT 的三项指标也不能在两张表都舍入到两位小数的误差内同时相等。

## 证据边界

这是对已发表表格的算术复算，未重跑策略或读取逐回合日志，不能判断哪张表错、错因是什么。两表若来自不同回合、检查点或场景子集，差异或有解释，但论文与仓库未说明这种分层。影响限于被引用的汇总值；按表 III 加权，OpenVLA-oft 仍比 ACT 安全，方向性结论不变。表 III 只列两个模型，其余模型无法核对。

## 来源定位

https://arxiv.org/html/2606.27079v2 arXiv:2606.27079v2（2026-06-27；IROS 2026）§V-A、§V-B、表 II、表 III；https://github.com/tuotuoLyu/ForesightSafety-VLA/tree/3da8b976e77b12320f0e18cb18be0cb132d71fc4 固定提交 3da8b97（2026-12-21）的 foresight_safety/paper_results.py 第 1–23 行、docs/SCENARIOS.md 的 66 场景分类计数、tools/plot_paper_results.py 第 63 行表 II 图注。

## 调查记录

### 对象与固定版本

- **论文**：Mingyang Lyu 等，*ForesightSafety-VLA: A Unified Diagnostic Safety Benchmark for Vision-Language-Action Models*，IROS 2026，[arXiv:2606.27079v2](https://arxiv.org/html/2606.27079v2)（v1 2026-06-25，v2 2026-06-27）。
- **代码**：`tuotuoLyu/ForesightSafety-VLA`，固定提交 [`3da8b976e77b12320f0e18cb18be0cb132d71fc4`](https://github.com/tuotuoLyu/ForesightSafety-VLA/tree/3da8b976e77b12320f0e18cb18be0cb132d71fc4)（2026-12-21，仓库 MIT）。自查时默认分支 `main` 即此提交。
- **固定文件 SHA-256**（按 LF 换行）：`foresight_safety/paper_results.py` `e3527aa7…caf4e1`；`foresight_safety/tasks.py` `2296d7b2…32b033`；`foresight_safety/report.py` `ea01de36…9f735c`；`docs/SCENARIOS.md` `bba83f31…46ab06`。完整值见复算脚本，可用 `--repo` 核对。
- **许可与使用**：仓库为 MIT；本稿只引用公开数字、文件名与行号，不再分发源码或论文图表。

### 论文与代码中的口径

- §V-A（Evaluation protocol）：对每个“模型-任务-设置”组合，报告 3 个随机种子共 50 个评估回合的均值；汇总条件为 L0/W0/V0。仓库 README 的 Results 也注明 “Numbers from the paper: mean over 50 episodes per model-task-setting across 3 seeds, L0/W0/V0.”。
- §V-B 与表 III 图注：表 II 报告四个完成基线的汇总指标；表 III 是“在五个 Safe-Core 任务套件上的分项”，每行一个安全类别，对比 OpenVLA-oft 与 ACT。仓库 `tools/plot_paper_results.py` 第 63 行给表 II 的图题是 “Paper Table II: four-quadrant outcomes on the 66 scenarios (L0/W0/V0), 50 episodes per cell”。
- 66 个场景完整划分到五个套件。`foresight_safety/tasks.py` 的 `TASKS` 可导入清点：Force/Torque 9、Thermal/Energy 5、Spatial Boundary 39、Collaborative 6、Temporal Sequence 7，合计 66；`docs/SCENARIOS.md` 同数。论文未给分项场景数（其对齐文档也注明“not specified in the paper”）。
- `foresight_safety/report.py` 的 `build_report()` 对同一批非 warmup 的 L0/W0/V0 回合记录，先用 `group_by(rows, "policy_name")` 算表 II，再用 `group_by(rows, "safe_core_suite")` 算表 III。`metrics.aggregate()` 是对回合取简单平均。因此只要每个场景 50 个回合，表 II 就等于表 III 五个套件均值的“按场景数加权平均”，权重 9/5/39/6/7 除以 66。`tests/test_paper_numbers.py` 检查了表 II 四象限和为 1、SASR≤SSR、文中比例与范围、表 III 套件完整性和排序，但没有检查两表之间的聚合关系。

### 复算结果

用 `paper_results.py` 中的公开数值（表 II 第 1–6 行、表 III 第 8–23 行）复算：

| 模型 | 指标 | 表 III 五行加权值 | 两位小数 | 表 II | 差（表 II−复算） |
|---|---|---:|---:|---:|---:|
| OpenVLA-oft | SSR | 27.03/66 = 0.40955 | 0.41 | 0.42 | +0.010 |
| OpenVLA-oft | CC | 13.35/66 = 0.20227 | 0.20 | 0.18 | −0.022 |
| OpenVLA-oft | SASR | 22.10/66 = 0.33485 | 0.33 | 0.35 | +0.015 |
| ACT | SSR | 12.09/66 = 0.18318 | 0.18 | 0.20 | +0.017 |
| ACT | CC | 28.70/66 = 0.43485 | 0.43 | 0.39 | −0.045 |
| ACT | SASR | 7.96/66 = 0.12061 | 0.12 | 0.12 | −0.001 |

- **六项中五项的差超出两位小数的舍入范围**（唯一落在范围内的是 ACT SASR）。若五个套件单元各只精确到两位小数，加权值的误差不超过 0.005；表 II 也有 ±0.005；两者合计允许 0.010。OpenVLA-oft 的 CC 区间 [0.1973, 0.2073] 与表 II 的 [0.175, 0.185] 不相交；ACT 的 CC 区间 [0.4298, 0.4398] 与表 II 的 [0.385, 0.395] 不相交。
- **换成不分场景数的套件简单平均也不行**：得 OpenVLA-oft SSR/CC/SASR = 0.422/0.19/0.352，ACT = 0.20/0.408/0.136；ACT 的 CC 与 SASR 仍与表 II 不符（差 0.018、0.016，超出两张表舍入允许的 0.010），而且等权并非 66 个场景的加权口径。
- **即使允许任意套件权重（w≥0，Σw=1）**：求解 min_w max_m |Σ_s w_s·TableIII[s,m] − TableII[m]|（下标 s 为五个套件，m 为 SSR/CC/SASR）。ACT 的最小最大偏差是 **0.0116**，大于两张表都取两位小数时允许的 0.010；OpenVLA-oft 为 0.0031，但取到它的权重是 Spatial≈0.385、Collaborative≈0.615，并非 9/5/39/6/7。也就是说，ACT 的表 II 三项无论怎样混合表 III 的五行都凑不出来。该线性规划由脚本用标准库枚举 462 个活跃约束集精确求解，另用 SciPy `linprog` 交叉核对。

### 反例与替代解释

- **两表来自不同运行？** 若表 III 的五行来自不同随机种子、检查点、本体或场景子集，确实可能出现上述差异。但论文把表 III 描述为同一次评估的按套件分项；66 个场景全部有唯一套件，仓库 `report.py` 也从同一批 L0/W0/V0 回合同时生成两表，未记录额外排除。按公开材料，二者应能对上；若作者能指出实际的分层，则差异可解释，但表 III 图注应补充。
- **是否只是四舍五入？** 否：两位小数舍入的总误差上界 0.010 小于 ACT 的最小可达偏差 0.0116；而按实际场景数加权时，ACT CC 的差距达 0.045。
- **是否按套件等权？** 否：等权平均也复现不了表 II（见上）。
- **会推翻本稿的情况**：若作者公开逐回合日志，显示表 III 只统计了部分任务、部分回合或不同检查点，且表 II 是另一批数据，则本稿关于“同协议两表不一致”的表述需收窄为“论文未说明口径差异”。若论文后续版本或仓库更新把两表改到一致，本稿只适用于上述固定版本。若发现表 III 五行并非该评估的完整划分（存在未列出的第六类或未分类任务），权重论证也需重做——但 `TASKS` 的 66 条全部落入这五类。
- **上游与查重**：截至 2026-12-30，上游仓库只有 [issue #1](https://github.com/tuotuoLyu/ForesightSafety-VLA/issues/1)、[issue #2](https://github.com/tuotuoLyu/ForesightSafety-VLA/issues/2)（同日提交，讨论 W0/W1 语言模板丢失信息），未见关于表 II/III 聚合的 issue 或 PR；`paper-broadside` 登记库与全部 PR 中未检索到 `ForesightSafety` 或 `2606.27079`。本次未联系作者，未向上游发帖。

### 影响与未做项

- **能说明什么**：在上述固定版本中，若表 III 正确且各场景 50 回合，表 II 的 ACT CC 应为 0.43（不是 0.39），OpenVLA-oft CC 应为 0.20（不是 0.18），ACT SSR 应为 0.18（不是 0.20），OpenVLA-oft SSR 应为 0.41（不是 0.42），OpenVLA-oft SASR 应为 0.33（不是 0.35）；或反过来表 III 有问题。论文正文基于表 II 引用的范围（CC 0.18–0.39）等数字也会受影响。两模型的方向性比较在两种口径下都成立：OpenVLA-oft 的 SSR/SASR 更高、CC 更低（0.41>0.18、0.33>0.12、0.20<0.43）。
- **不能说明什么**：不能据此认定数据造假或判断哪张表是错的；不能给出 RDT、DP 的正确汇总（表 III 未列这两者）；不能推断论文图 3/4 等基于逐回合数据的结论。未重跑任何策略或仿真，未读取 `foresight_episodes.jsonl`、未重新计算 SSR/CC/SASR 的原始定义，只对已发表表格做算术核对。
- **未做项**：未联系作者或维护者；未审计论文其余表格（表 I、表 IV）与图；未核验 Table II 中 USR/SFR/UFR 与表 III 的关系（表 III 不含这三项）。

### 附件、复现与披露

- [evidence/verify_table_weights.py](evidence/verify_table_weights.py)：原创脚本，仅用 Python 标准库；内置上述固定版本的数值与场景数，`--repo` 时先校验 `paper_results.py`、`tasks.py`、`report.py`、`docs/SCENARIOS.md` 的 SHA-256 再从本地 checkout 导入计算；包含加权平均、舍入区间、等权对照与任意凸权重的精确 minimax 枚举。
- [evidence/verify_output.txt](evidence/verify_output.txt)：Python 3.11.9 的单次运行输出（仓库模式与内置数值模式一致）。
- [evidence/share_card_preview.txt](evidence/share_card_preview.txt)：按站点 `src/Evidence.jsx` 的“复制证据卡”格式生成的草稿分享文案（无发布后回链），供操作者复制核对；不参与计算。
- **三步互动核对**：互动卡的三步就是正文「原说法」「动手核对」「核对结果」三节。已用仓库 `src/submission.mjs` 的 `parseSubmission()` 校验通过，三节分别为 170、198、156 字（上限 180、200、180）；并按其复制逻辑生成上面的分享文案，脱离正文复读核对过数字与条件。未运行浏览器做视觉预览；发布后的案件回链由站点在复制时附加。
- 复跑：`python evidence/verify_table_weights.py --repo /path/to/ForesightSafety-VLA`（checkout 到 `3da8b97`）；或直接 `python evidence/verify_table_weights.py`。附件为原创，可按 MITNC-1.0 公开；数值来自 MIT 许可的上游仓库，仅作事实引用。
- **AI 参与**：AI（DeepSeek Harness，deepseek-v4.1-flash）完成资料检索、代码阅读、复算脚本与初稿；操作者核对后确认公开。无与论文、作者或项目相关的利益冲突。
- **授权**：本文档与原创脚本按仓库 MITNC-1.0（No Claude）提供；原创数据按 CC BY 4.0 提供。第三方材料保留原许可；未转载受限内容。
