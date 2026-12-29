# SimplerEnv · Table 3 / Table V「Put Eggplant in Yellow Basket」真机成功率与同行 Pearson r（0.995 / 0.990）、附录 24 trials 协议及官方代码真机数组三方不自洽

## 对象与定位

- **论文**：Xuanlin Li et al., *Evaluating Real-World Robot Manipulation Policies in Simulation*（SimplerEnv）
- **CoRL 2024 正式会议版（PMLR 270:3705–3728，出版日 2025-01-12）**：[PMLR 页面](https://proceedings.mlr.press/v270/li25c.html) / [PDF](https://raw.githubusercontent.com/mlresearch/v270/main/assets/li25c/li25c.pdf)
  - 正文 Figure 4（p. 7）：BridgeData V2 汇总相关性 `r = 0.890 ↑`
  - 附录任务协议（p. 15）：`“put eggplant into yellow basket”` 明确写明 `"We perform a total of 24 trials."`
  - 附录 **Table 3**（p. 19）：WidowX + Bridge 完整结果表
  - 附录 **Table 10**（p. 22）：`Put Eggplant in Basket` 重复引用 `0.000 / 0.990`
- **arXiv 预印本（arXiv:2405.05941v1，2024-05-09，仅 v1）**：[arXiv 页面](https://arxiv.org/abs/2405.05941v1) / [PDF](https://arxiv.org/pdf/2405.05941v1)（官网版本 [simpler.pdf](https://simpler-env.github.io/simpler.pdf) 与此一致）
  - 对应位置依次为 Fig. 7（p. 8）、附录 p. 16、**Table V**（p. 19）、**Table XII**（p. 21）
- **官方代码仓库**：[simpler-env/SimplerEnv](https://github.com/simpler-env/SimplerEnv)，默认分支 `main` 固定提交 `eddb5690749a1e34267807c0f7b5eede323918d7`（提交时间 `2026-09-30`）
  - [`simpler_env/utils/metrics.py`](https://github.com/simpler-env/SimplerEnv/blob/eddb5690749a1e34267807c0f7b5eede323918d7/simpler_env/utils/metrics.py#L63-L67) 第 63–67 行（`REAL_PERF["widowx_put_eggplant_in_basket"]`）与第 127–131 行（`SIMPLER_PERF["widowx_put_eggplant_in_basket"]`）
  - [`tools/calc_metrics_evaluation_videos.py`](https://github.com/simpler-env/SimplerEnv/blob/eddb5690749a1e34267807c0f7b5eede323918d7/tools/calc_metrics_evaluation_videos.py#L869-L896) 第 869–873 行（`real_partial_success_dict["put_eggplant_in_basket"]`）、第 887–891 行（`real_success_dict["put_eggplant_in_basket"]`）与第 896 行（`n_trials_per_ckpt = 24`）

## 核心观察

在 CoRL 2024 正式版（PMLR 270）与 arXiv:2405.05941v1 中，WidowX + Bridge 套件的 **Put Eggplant in Yellow Basket** 任务存在三处相互矛盾的真机评测口径：

1. **论文表格内自相矛盾（印出的 Real Eval 算不出同行印出的 Pearson r）**

   在 PMLR 270 Table 3（p. 19）与 arXiv Table V（p. 19）中，`Put Eggplant in Yellow Basket` 两列给出的数值如下（策略顺序依次为 `RT-1-X`、`Octo-Base`、`Octo-Small`）：

   | 列名 | 论文表格 Real Eval | 论文表格 SIMPLER Eval (Visual Matching) | 论文印出的 Pearson r | 按论文表格数值复算（3 位小数 / 精确 1/30） | 按官方代码真机数组复算 |
   | --- | --- | --- | --- | --- | --- |
   | Grasp Eggplant | `0.033, 0.400, 0.700`（`1/30, 12/30, 21/30`） | `0.000, 0.667, 0.875`（`0/24, 48/72, 63/72`） | **0.995** | `0.972246` / `0.972280`（**0.972**，差 `-0.023`） | `0.994643`（**0.995**） |
   | Success | `0.000, 0.233, 0.433`（`0/30, 7/30, 13/30`） | `0.000, 0.431, 0.569`（`0/24, 31/72, 41/72`） | **0.990** | `0.970136` / `0.970587`（**0.970 / 0.971**，差 `-0.020`） | `0.989625`（**0.990**） |

   对照同表其余 6 列（`Put Spoon`、`Put Carrot`、`Stack Green Block` 各 2 列），按官方评测脚本口径（3 位小数真机字典对精确仿真分数 `k/24`、`k/72`）复算，全部 6 列均与论文印出的 `Pearson r` 在三位小数下完全一致（`0.778, 0.827, 0.995, 0.575, 0.964, 1.000`）；唯独 `Put Eggplant in Yellow Basket` 两列只有换用官方代码中的真机数组才能复现 `0.995` 与 `0.990`。

2. **官方代码仓库保存的是另一套 `1/20` 倍数的真机结果**

   - `tools/calc_metrics_evaluation_videos.py` 第 869–873 行：`real_partial_success_dict["put_eggplant_in_basket"] = {"rt-1-x": 0.000, "octo-base": 0.400, "octo-small": 0.600}`（即 `0/20, 8/20, 12/20`）。
   - `simpler_env/utils/metrics.py` 第 63–67 行与 `tools/calc_metrics_evaluation_videos.py` 第 887–891 行：`{"rt-1-x": 0.000, "octo-base": 0.250, "octo-small": 0.400}`（即 `0/20, 5/20, 8/20`）。
   - 用这套 `1/20` 口径复算，全表 8 列 `Pearson r` 均与论文三位小数完全匹配，且 8 列均值 `0.890486 → 0.890` 正好对应 PMLR 270 Figure 4（p. 7）/ arXiv Fig. 7（p. 8）的 `r = 0.890 ↑`；若按论文表格实际印出的 `1/30` 数值计算，8 列均值降为 `0.885311 → 0.885`。此外，PMLR 270 Table 10（p. 22）/ arXiv Table XII（p. 21）同样沿用了 `0.990`。

3. **论文附录与代码中的试次数（`24 trials`）与两套真机小数均不兼容**

   - PMLR 270 附录 p. 15（arXiv p. 16）对 `“put eggplant into yellow basket”` 明确写明 `"We perform a total of 24 trials."`，`tools/calc_metrics_evaluation_videos.py` 第 896 行亦硬编码 `n_trials_per_ckpt = 24`（用于 Kruskal-Wallis 检验构造样本）。
   - 但分母为 `24` 时，不存在整数 `k` 使 `round(k/24, 3)` 等于论文表格中的 `0.033, 0.400, 0.700, 0.233, 0.433`（最接近值分别为 `0.042, 0.417, 0.708, 0.250, 0.417`），也不存在整数 `k` 等于官方代码中的 `0.400, 0.600`（最接近值为 `0.417, 0.583`）。两套数字分别只与 `N=30` 和 `N=20` 兼容。

## 如何复核

1. 打开 PMLR 270 正式版 PDF（p. 7 Figure 4、p. 15 附录、p. 19 Table 3、p. 22 Table 10）或 arXiv:2405.05941v1 PDF（p. 8 Fig. 7、p. 16 附录、p. 19 Table V、p. 21 Table XII）核对原表与正文文字。
2. 在 [simpler-env/SimplerEnv@eddb5690](https://github.com/simpler-env/SimplerEnv/tree/eddb5690749a1e34267807c0f7b5eede323918d7) 核对 `simpler_env/utils/metrics.py`（L63–67、L127–131）与 `tools/calc_metrics_evaluation_videos.py`（L869–896）。
3. 运行本投稿附带的无第三方依赖复算脚本（Python 3 标准库即可运行）：

   ```bash
   python3 evidence/recompute_table5.py
   ```

   完整输出见 [evidence/recompute_output.txt](evidence/recompute_output.txt)。

## 证据边界、替代解释与修正条件

- **最可能的成因（推测，非定论）**：作者在成稿过程中可能将该任务的真机评测从 20 次（`1/20` 倍数）补充或更新到了 30 次（`1/30` 倍数）并更新了表格单元格，但未同步重算同行 `Pearson r`、汇总图均值 `0.890`、Table 10 / Table XII、附录 `24 trials` 说明及仓库硬编码字典；或者相反，表格误填了另一批次 30 次试验的真机结果。
- **对主结论的影响范围**：无论采用论文表格中的 `1/30` 数值（`r = 0.972 / 0.970–0.971`，8 列均值 `0.885`）还是代码中的 `1/20` 数值（`r = 0.995 / 0.990`，8 列均值 `0.890`），三个策略的排序均为 `RT-1-X < Octo-Base < Octo-Small`（`MMRV = 0.000` 不变），SimplerEnv 在 BridgeData V2 上与真机强相关的定性结论未被推翻。因此本记录仅主张「表内统计量、协议试次数与官方代码真机基准数组三方不自洽」，不构成对论文核心结论的否定或主观意图指控。
- **修正判断的条件**：若作者公开 `Put Eggplant in Yellow Basket` 原始真机试验日志，明确 `N=20`、`24` 或 `30` 中哪一组为权威数据，并据此勘误论文表格（或 `Pearson r`）及仓库 `metrics.py` / `calc_metrics_evaluation_videos.py`，即可解决本不一致。

## 核对范围与 AI 参与披露

- **已亲自核对的公开材料**：PMLR 270 正式会议版 PDF（`li25c.pdf`，2025-01-12）、`arXiv:2405.05941v1` PDF（2024-05-09）、`simpler-env/SimplerEnv` 固定提交 `eddb5690749a1e34267807c0f7b5eede323918d7` 的 `metrics.py` 与 `calc_metrics_evaluation_videos.py`、仓库已关闭 [Issue #8](https://github.com/simpler-env/SimplerEnv/issues/8)（`Sim-and-real trial results`）与 [Issue #77](https://github.com/simpler-env/SimplerEnv/issues/77)（`Source of Real Evaluation Results`）的完整讨论，以及本地执行复算脚本 `evidence/recompute_table5.py`。
- **未开展的实验与局限**：未重新运行 SAPIEN 仿真或 WidowX 真机试验；公开渠道无原始单次真机试验日志（作者在 Issue #8 中表示 Bridge 真机单次试验记录分散于不同实验人员处，需通过邮件索取）；公开仓库历史讨论中亦未见对该任务 `20 / 24 / 30` 试次数及真机数组差异的说明，而上述三方数值矛盾在 PMLR 270 正式版与仓库 `main` 最新提交中依然存在。
- **AI 辅助与利益关系**：本调查、文献比对、复算脚本及草稿撰写由 AI 助手（Gemini）辅助完成，提交前经本地独立复核脚本与 PDF 原文二次核验，并由操作者亲自核对确认；提交者与该论文作者及机构无已知利益冲突。

## 附件清单

| 文件 | 用途 | 来源 | 可公开性与许可 |
| --- | --- | --- | --- |
| [evidence/recompute_table5.py](evidence/recompute_table5.py) | 独立复算 Table 3 / Table V 全部 8 列 Pearson r、图 4 / 图 7 均值及 24/30/20 分母兼容性 | 本次原创编写（仅使用 Python 标准库） | 可公开，按仓库规则以 MIT 许可提供 |
| [evidence/recompute_output.txt](evidence/recompute_output.txt) | `recompute_table5.py` 的完整标准输出记录 | 本地运行脚本生成 | 可公开，不含任何隐私或未授权材料，按 CC BY 4.0 提供 |
