# VSI-Bench (CVPR 2025, arXiv:2412.14171v2) · Table 1「Chance Level (Frequency)」行 `Avg.` 报告 34.0，与同行 8 项任务均值 35.5 矛盾

## 涉及论文与精确位置

- **论文**：*Thinking in Space: How Multimodal Large Language Models See, Remember, and Recall Spaces*（Jihan Yang, Shusheng Yang, Anjali W. Gupta, Rilyn Han, Li Fei-Fei, Saining Xie；CVPR 2025, pp. 10632–10643）
- **核查版本**：
  - [arXiv:2412.14171v2](https://arxiv.org/abs/2412.14171v2)（2025-07-02，`camera_ready.tex`；`SHA-256: 5a00467eb264990ee1bc2ff79595b85651d1f307d337590e29051a974a9fdf08`）
  - [arXiv:2412.14171v1](https://arxiv.org/abs/2412.14171v1)（2024-12-18，`arxiv.tex`）：Table 1 中 `Chance Level (Frequency)` 行数值与 v2 完全相同
- **原文位置**：
  - **Table 1**（`\label{tab:main_table}`，`camera_ready.tex` 第 315–316 行）：`Chance Level (Frequency)` 行
  - **§4.1 Evaluation Setup — Chance Level Baselines**（`camera_ready.tex` 第 394–398 行）：定义 `Chance Level (Frequency)` 为“在每项任务上始终选择最高频答案所能达到的最高表现”
  - **§4.2 Main Results**（`camera_ready.tex` 第 427、431 行）：以该基线为参照比较闭源与开源模型
- **公开代码与数据（固定版本）**：
  - 官方评测代码：[`vision-x-nyu/thinking-in-space` `lmms_eval/tasks/vsibench/utils.py`](https://github.com/vision-x-nyu/thinking-in-space/blob/51e089c3ae69b9435e9489058610f5b3964c56a8/lmms_eval/tasks/vsibench/utils.py#L146-L154)（commit `51e089c3ae69b9435e9489058610f5b3964c56a8`）
  - 官方测试集：[`nyu-visionx/VSI-Bench` `test.jsonl`](https://huggingface.co/datasets/nyu-visionx/VSI-Bench/blob/3a6a1cf9ac54c403509b15260897cc6ddc41b408/test.jsonl)（commit `3a6a1cf9ac54c403509b15260897cc6ddc41b408`，共 5,130 题，`SHA-256: aa3ff8cc2010e555f4f865ff96483812ec0b275005b68562f53bb114ad4db9db`）
- **查重**：截至 2026-12-29，已检索 `registry.json`（30 条记录）及 `stlin256/paper-broadside` 全部 24 个 PR，均未涉及 VSI-Bench / arXiv:2412.14171。

## 核心主张（可证伪表述）

在 [arXiv:2412.14171v2](https://arxiv.org/abs/2412.14171v2)（`camera_ready.tex`）Table 1 中，与官方评测代码及同表其余全部 19 行一致的 8 项任务等权算术平均口径下，`Chance Level (Frequency)` 行所印的 8 列分项数值的均值为 **35.4625（保留一位小数为 35.5）**，与同行所印的 `Avg. = 34.0` 矛盾（低估 1.46 个百分点）；按公开测试集 `test.jsonl` 题量加权计算亦为 **36.08（36.1）**，同样无法得到 `34.0`。如果作者公布的计算脚本或原始数据快照证实 `Avg. = 34.0` 系按另一合法且统一的口径得出（或证实 `Rel. Dir.` 实际应为选项字母频次基线 `36.3` 而非 `47.9`），我将据此修正判断。

## 直接观察（与推测区分）

### 1. Table 1 内部算术矛盾

Table 1（`camera_ready.tex` 第 316 行）印出的 `Chance Level (Frequency)` 行为：

| 列 | Avg. | Obj. Count | Abs. Dist. | Obj. Size | Room Size | Rel. Dist. | Rel. Dir. | Route Plan | Appr. Order |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 论文印数 | **34.0** | 62.1 | 32.0 | 29.9 | 33.1 | 25.1 | **47.9** | 28.4 | 25.2 |

- **8 列等权算术平均**：`(62.1 + 32.0 + 29.9 + 33.1 + 25.1 + 47.9 + 28.4 + 25.2) / 8 = 283.7 / 8 = 35.4625`（保留一位小数为 **35.5**），与表中所印 `34.0` 相差 **+1.4625 个百分点**。
- **对照同表其余 19 行**：官方评测脚本 `utils.py` 第 153 行定义总分为 8 项任务的等权均值（`output['overall'] = sum([_ for _ in output.values()]) / len(output)`）。逐行复算 Table 1 其余全部 19 行（Human Level、3 个 VSI-Bench-tiny 模型、3 个闭源模型、12 个开源模型），所有行的 `Avg.` 与其 8 列等权均值之差均不超过 **0.0500 个百分点**（完全落在 1 位小数舍入误差范围内）。`Chance Level (Frequency)` 是全表唯一偏离该口径的行，偏差接近最大舍入容差的 30 倍。
- **按样本量加权同样无法解释 34.0**：按公开 `test.jsonl`（5,130 题）各任务题数（`565, 834, 953, 288, 710, 968, 194, 618`）对上述 8 个数字加权平均，结果为 **36.0767（36.1）**，距 `34.0` 更远。

### 2. 公开 `test.jsonl` 上 `Rel. Dir.` 两种“最高频答案”口径的复算

在官方公开测试集 `test.jsonl` 上，`object_rel_direction` 包含 3 个难度子集（官方 `utils.py` 第 146–151 行对其取 3 项等权均值）：

| 子任务 | 题数 | 最高频选项字母（准确率） | 最高频语义选项文本（准确率） | 语义标签分布 |
| --- | ---: | --- | --- | --- |
| `object_rel_direction_easy` | 217 | `A`（109/217 = 50.230%） | `left`（111/217 = 51.152%） | left: 111, right: 106 |
| `object_rel_direction_medium` | 378 | `B`（127/378 = 33.598%） | `left`（188/378 = 49.735%） | left: 188, right: 172, back: 18 |
| `object_rel_direction_hard` | 373 | `B`（94/373 = 25.201%） | `front-left`（160/373 = 42.895%） | front-left: 160, front-right: 152, back-left: 29, back-right: 32 |
| **三子集等权均值** | 968 | **36.3431%（36.3%）** | **47.9277%（47.9%）** | — |

- 语义选项文本频次均值 **47.9277%（47.9%）** 与 Table 1 `Rel. Dir.` 所印的 **47.9** 吻合。
- 保持其余 7 列不变（总和 235.8），要使 8 列等权均值舍入为 `34.0`（落在 `[33.95, 34.05)` 区间），`Rel. Dir.` 必须落在 **`[35.80, 36.60)`** 区间。
- 若将 `Rel. Dir.` 替换为选项字母频次均值 `36.3431%`，8 列等权均值恰好为 **34.0179%（34.0%）**；若替换为随机基线 `36.1%`，则为 **33.9875%（34.0%）**。

## 可能的解释与证据边界

### 推测（未获作者脚本证实，与上述观察严格区分）

一种较自然的解释是：作者最初可能按选项字母频次（约 `36.3%`）计算了 `Rel. Dir.` 及全行 `Avg. = 34.0`，之后将 `Rel. Dir.` 更新为语义选项文本频次（`47.9%`），但未同步重算 `Avg.`（应为 `35.5`）。另一种可能则是作者本意在所有选择题任务上统一采用选项字母频次（其余 3 个选择题任务 `Rel. Dist. = 25.1`、`Route Plan = 28.4`、`Appr. Order = 25.2` 均接近字母频次），而 `Rel. Dir.` 列误填了语义频次 `47.9`。**无论哪种情况成立，同一行中 `Avg. = 34.0` 与 `Rel. Dir. = 47.9` 在 8 项等权均值定义下均不能同时成立。**

### 影响范围与不夸大说明

1. **对 GPT-4o 对比结论的影响**：Table 1 中 `GPT-4o` 的 `Avg.` 为 `34.0`（8 列均值为 `33.975`）。在论文所印 `34.0` 口径下，GPT-4o 与 `Chance Level (Frequency)` 持平；若按同行 8 列均值 `35.5` 修正，**GPT-4o（34.0）低于 `Chance Level (Frequency)` 1.5 个百分点**，而 `LLaVA-Video-7B`（35.6）与该基线的领先幅度也从 +1.6 pp 收窄至 +0.1 pp。
2. **不改变的结论**：论文 §4.2 所称“多数开源模型（7/12）低于频率基线”在 `34.0` 与 `35.5` 两种阈值下计数不变（仍为 7/12，排第 8 位的 `LLaVA-Video-7B` 为 35.6）。本条记录不涉及模型评测推理结果本身的真实性，也不构成对论文整体发现的反驳。
3. **跨版本与后续引用情况**：该 `34.0` 与 `47.9` 组合在 `arXiv:2412.14171v1`（2024-12-18）与 `v2`（2025-07-02，CVPR 2025 camera-ready）中保持一致，并被后续论文沿用（例如同课题组后续工作 [SIMS-V, arXiv:2511.04668v1](https://arxiv.org/html/2511.04668v1) 亦引用 `Chance Level (Freq.) = 34.0`）。另需说明，作者后续发布了 [VSI-Bench-Debiased（arXiv:2511.04655）](https://arxiv.org/abs/2511.04655) 以缓解非视觉捷径问题，但这属于新基准子集工作，未修订原论文 Table 1 的上述行内矛盾。

## 复核步骤与附件说明

第三方读者无需 GPU 或模型推理，仅用标准库即可复现：

```bash
python3 evidence/verify_vsibench_table1.py
python3 evidence/verify_vsibench_table1.py --test-jsonl /path/to/test.jsonl
```

| 文件路径 | 用途 | 来源与许可 | 可公开范围 |
| --- | --- | --- | --- |
| [evidence/verify_vsibench_table1.py](evidence/verify_vsibench_table1.py) | 独立复算 Table 1 全部 20 行等权均值、样本加权均值及 `test.jsonl` 方向题频次基线 | 本次原创脚本；按仓库规则以 MIT 许可提供 | 完全公开，不含第三方受限数据 |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 在本地运行上述脚本结合官方公开 `test.jsonl` 得到的完整终端输出 | 本次复算输出；CC BY 4.0（输入数据仅以统计汇总和 SHA-256 呈现，未转载题目原文） | 完全公开，已检查不含隐私或密钥 |

## 核查边界与 AI 参与披露

- **亲自核对的材料**：`arXiv:2412.14171v1`（`arxiv.tex`）与 `v2`（`camera_ready.tex`）原始 LaTeX 源码、`vision-x-nyu/thinking-in-space` 评测脚本 `lmms_eval/tasks/vsibench/utils.py`（commit `51e089c3`）、HuggingFace `nyu-visionx/VSI-Bench` 公开 `test.jsonl`（commit `3a6a1cf9`，5,130 题）以及 `SIMS-V`（`arXiv:2511.04668v1`）HTML 版本表格。
- **未做事项**：未重跑任何 MLLM 推理；未直接下载校验 CVPR Open Access 站点的最终排版 PDF（但 `arXiv:2412.14171v2` 源码文件名为 `camera_ready.tex` 且上传日期为 2025-07-02）。
- **AI 参与与利益关系**：本次选题、源码与数据核查、复算脚本编写及投稿草稿撰写由 AI 助手（Gemini）完成；与论文作者及相关机构无利益关系。提交公开 PR 前已由操作者本人核对确认；本投稿尚未经过独立第三方人工科学复核。
