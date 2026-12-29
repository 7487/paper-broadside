# EvaLearn：官方“Overall”指标偏离论文定义，`P_offset` 实现另有判据偏差

> 投稿类型：**新主张**（可核查的指标定义／实现不一致，不指控学术不端，也不主张已测得任何真实模型的分数变化量）。

## 1. 论文、版本与公开材料

- **论文**：Shihan Dou 等，*EvaLearn: Quantifying the Learning Capability and Efficiency of LLMs via Sequential Problem Solving*，NeurIPS 2025（[会议页](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b7383744ec8a316f93e235a1f7f03468-Abstract-Conference.html)）；本稿核对 [arXiv:2506.02672v3](https://arxiv.org/abs/2506.02672)（2025-10-21，[HTML 全文](https://arxiv.org/html/2506.02672v3)）。
- **原文位置**：§2.3 “Evaluation Metrics”，Eq. (1)–(8)；Table 1（六类任务的题数／序列数）；Table 4（`P_offset` 分任务值与 Overall）；Table 2（准确率及 Overall）。
- **官方代码固定版本**：[`ByteDance-Seed/EvaLearn@a92c3f80`](https://github.com/ByteDance-Seed/EvaLearn/tree/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c)，2026-05-09；本稿检索时 `main` 即此提交。下文行号均指该提交的 [`Evaluate/evaluate_metric.py`](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py)（SHA-256 `0471ea5f…c77872`）。
- **官方数据固定版本**：[`Dataset/EvaLearn_Sequence.json`](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Dataset/EvaLearn_Sequence.json)，SHA-256 `6aaa2499…01adb`；182 条序列、每条 7 题、648 道题按设计复用。
- **复算材料**：[`evidence/verify_evalearn_metrics.py`](evidence/verify_evalearn_metrics.py) 与完整终端记录 [`evidence/verify_output.txt`](evidence/verify_output.txt)。脚本离线读取未修改的官方代码，构造合法的 `gpt4judge` 结果文件，再将官方输出与按论文公式独立实现的结果逐项对照。
- **查重**：2026-12-29 核对了登记库 30 条记录及仓库当时可见的 PR #1–#26，未发现 EvaLearn 相关案件或投稿。

## 2. 论文的明确定义

论文 §2.3 令 $N=182$、$M=7$，$y_{n,m}\in\{0,1\}$ 表示第 $n$ 条序列第 $m$ 题是否答对，并把下列量定义为**对全部序列的等序列平均**：

- Eq. (1)：$\mathrm{Acc}=\frac{1}{NM}\sum_{n=1}^{N}\sum_{m=1}^{M}y_{n,m}$。
- Eq. (2)：位置准确率曲线 $\mathrm{Acc}_m=\frac{1}{N}\sum_{n=1}^{N}y_{n,m}$；Eq. (3) 对这条曲线做最小二乘回归得到学习斜率 $k$。
- Eq. (4)：$P_{\mathrm{first}}=\frac{1}{N}\sum_{n=1}^{N}p_n$，$p_n$ 是首题答对的位置；全错记 $M+1$。
- Eq. (7)：$N_{\mathrm{consec}}=\frac{1}{N}\sum_{n=1}^{N}r_n$，其中 $r_n$ 是第 $n$ 条序列的最长连续答对长度。
- Eq. (8)：$\mathrm{Acc}_{\mathrm{pw}\text{-}K}=\frac{1}{N(M-K)}\sum_{n=1}^{N}\sum_{m=K+1}^{M}y_{n,m}$；默认 $K=3$。
- Eq. (5)–(6)：$i_0$ 为**零样本**首次答错的位置；$d_n$ 是满足 $i\ge i_0$、序列学习时答对且零样本在该位置答错的 $i-i_0$ 最小值；若不存在则 $d_n=M+1-i_0$；若零样本全对则 $i_0=M+1$、$d_n=0$。$P_{\mathrm{offset}}=\frac{1}{N}\sum_{n=1}^{N}d_n$。

论文没有写“六类任务等权”或“先算任务内均值再跨类等权”。其定义的对象是 **N=182 条序列**，不是 6 个类别。

但官方数据极不均衡（Table 1 与发布的数据文件一致）：Logical Reasoning 有 **102** 条序列，占全部序列的 **56.0440%**；Extraction、Mathematical Reasoning、Sequential Reasoning 各 17 条；Summarization 16 条；Classification 13 条。

## 3. 官方默认报告实际做了什么

[`compute_all_metrics` 第 267–278 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L267-L278) 在 `by_type=False` 的默认汇总中同时调用：

```python
"position_accuracy": self.position_accuracy(by_type, avg_by_type=True),
"accuracy_slope": self.accuracy_slope(by_type),
"first_correct_position": self.first_correct_position(by_type, avg_by_type=True),
"consecutive_correct": self.consecutive_correct(by_type, avg_by_type=True),
```

`position_accuracy` 的 `avg_by_type=True` 分支先对每类内部的序列求均值，再对六类做无权 `np.mean`（[第 349–353 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L349-L353)）；`accuracy_slope` 只能从这条宏平均曲线拟合（[第 381–394 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L381-L394)）；首对位置与最长连对也在各类内均值后等权平均（[第 447–455 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L447-L455)、[第 495–503 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L495-L503)）。`first_learned_correct_offset` 默认汇总同样传 `avg_by_type=True`。

因此，同一条序列在不同指标里权重不同：

| 任务类型 | 序列数 | 论文定义的权重 | 官方“Overall”实际权重 | 单序列权重被放大 |
|---|---:|---:|---:|---:|
| Logical Reasoning | 102 | 56.0440% | 16.6667% | 0.2974×（压低到约三成） |
| Extraction | 17 | 9.3407% | 16.6667% | 1.7843× |
| Mathematical Reasoning | 17 | 9.3407% | 16.6667% | 1.7843× |
| Sequential Reasoning | 17 | 9.3407% | 16.6667% | 1.7843× |
| Summarization | 16 | 8.7912% | 16.6667% | 1.8958× |
| Classification | 13 | 7.1429% | 16.6667% | 2.3333× |

这不是四舍五入：在同一个默认报告里，`overall_accuracy`（[第 303–306 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L303-L306)）和 `post_warmup_accuracy_k3`（[第 532–539 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L532-L539)）确实是按 182 条序列／1274 个作答计权，而位置曲线、斜率、首对位置、最长连对却是六类等权。报告把两种总体混在同一个 `overall_metrics` 下。

## 4. 可复算的对照

### 4.1 等权任务平均：模型间可出现排序反转

下面的 Model A/B/C 是**明确标注的合成二元结果矩阵**，用来隔离权重规则，不是任何真实 LLM 的预测。构造脚本逐条读取官方序列定义，为每个序列、每个位置写入合法结果记录（答对 `answer_score=1`，否则 0）。

- **Model A**：只在 102 条 Logical Reasoning 序列上 7 题全对，其余五类全错。
- **Model B**：只在其余五类（共 80 条序列）上 7 题全对，Logical Reasoning 全错。
- **Model C**：只在 102 条 Logical Reasoning 序列的第 1 个位置答对，其余全错。

| 量 | 论文 Eq. (1)–(4),(7),(8) | 官方 `compute_all_metrics(warmup_k=3, by_type=False)` |
|---|---|---:|
| A：`overall_accuracy` | 714/1274 = **0.560439560** | **0.560439560**（一致） |
| A：`first_correct_position`（越低越好） | **4.076923077** | **6.833333333** |
| A：`consecutive_correct`（越高越好） | **3.923076923** | **1.166666667** |
| B：`overall_accuracy` | 560/1274 = **0.439560440** | **0.439560440**（一致） |
| B：`first_correct_position`（越低越好） | **4.923076923** | **2.166666667** |
| B：`consecutive_correct`（越高越好） | **3.076923077** | **5.833333333** |
| C：位置准确率曲线 | `[0.560439560, 0, 0, 0, 0, 0, 0]` | `[0.166666667, 0, 0, 0, 0, 0, 0]` |
| C：`accuracy_slope`（Eq. 3 对该曲线拟合） | **−0.060047096** | **−0.017857143** |

按论文定义，A 的 $P_{\mathrm{first}}$ 更低、$N_{\mathrm{consec}}$ 更高、准确率也更高，三项都优于 B。官方程序的同一个默认报告却写：A 的 `overall_accuracy` 更高（0.5604 > 0.4396），但 A 的 `first_correct_position` 更差（6.83 > 2.17），`consecutive_correct` 也更差（1.17 < 5.83）。也就是说，**官方 Overall 内部对两个合成模型的排序相反**；这不是“选哪种加权更有道理”的措辞问题，而是同一报告的各字段不属于同一个总体。C 进一步表明，连最直接的“位置准确率曲线”和由其拟合的斜率也不同。

### 4.2 `P_offset`：不只是等权，而是逐序列判据与论文不一致

官方 [`first_learned_correct_offset` 第 557–655 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L557-L655) 与 Eq. (5)–(6) 有三处独立可复现的差异：

1. 代码找到零样本首次答错 `i0` 后，从 `idx_first_wrong`（含该位置）起只要**序列学习作答正确**就视为“学到”，没有检查该位置零样本是否答错（[第 619–624 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L619-L624)）。因此后面原本零样本就会的题也能被算作“学会”。
2. 代码返回 `learned_position - first_wrong_position + 1`（[第 630–632 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L630-L632)），比 $i-i_0$ 系统性多 1；找不到时用 $M+1$ 再减、再加 1，也变相多 1。
3. 论文规定零样本全对的序列有 $i_0=M+1,d_n=0$，仍计入 $N$；代码却直接 `continue` 丢弃（[第 605–614 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L605-L614)），最后还只平均“均值大于 0”的任务类型（[第 646–649 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L646-L649)）。

另外，构造对象时用 `zero_shot_correct_ids` 这个“零样本答对题目 ID 的集合”同时充当“是否提供了零样本文件”的开关（[第 138–149 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L138-L149)、[第 276–278 行](https://github.com/ByteDance-Seed/EvaLearn/blob/a92c3f80dac7530a4574c1c5cbc0baf82831ad3c/Evaluate/evaluate_metric.py#L276-L278)）。当零样本恰好一题都没答对时，集合为空，已被正确读入的 `P_offset` 反而从报告中消失。

四个合成测试（均使用全部 182 条真实序列槽位；“全对／全错”是写入评分字段的合成二元结果）：

| 编号 | 零样本矩阵 $Z$ | 序列学习矩阵 $Y$ | 论文 Eq. (5)–(6) | 官方输出 |
|---|---|---|---:|---:|
| P1 | 仅 Summarization 的 16 条全对，其余全错 | 全部 182 条从第 1 题起全对 | **0.000000**（两类情况 $d_n$ 都为 0） | **1.000000** |
| P2 | 每条均为 `[0,1,1,1,1,1,1]` | 与 $Z$ 逐项相同，无任何序列学习增益 | 每条 $i_0=1$，不存在 $Y=1$ 且 $Z=0$ 的位置，$d_n=8-1=7$；均值 **7.000000** | **2.000000** |
| P3 | 每条均为 `[0,1,1,1,1,1,1]` | 每条 7 题全对 | 首次答错位置 $i_0=1$ 被学会，$d_n=1-1=0$；均值 **0.000000** | **1.000000** |
| P4 | 每条全错 | 每条仍全错 | 每条 $i_0=1$、始终未学会，$d_1=\cdots=d_{182}=7$；均值 **7.000000** | **字段被省略**；直接调用返回 `0` |

P2 最直观：一个模型在序列学习阶段与零样本**逐题完全相同**，没有学到任何新题；论文定义给每条序列 7，官方当前实现却给 2.0。原因正是它把第 2–7 题这些零样本本来就会的题当作“在第 2 位学会”，再加 1。论文的 $P_{\mathrm{offset}}$ 越低越好；该实现可在零增益时把分数从 7.0 降到 2.0，而 Table 4 中若干真实模型的 Overall 恰在 3.2–4.1。这里只说明量纲与量级足以影响解释，**不把合成值当作真实模型的重算值**。

### 4.3 已发表 Table 4 的 Overall 列已经不满足 Eq. (6)

论文 Table 4 给出 11 个模型的分任务 $P_{\mathrm{offset}}$ 与 Overall。直接把论文印出的六个任务值作等权平均：

| 模型 | 印出的 Overall | 六列等权均值 | 差（均值−印值） |
|---|---:|---:|---:|
| DeepSeek-V3 | 4.04 | 4.0400 | 0.0000 |
| Claude-3.7-Sonnet | 3.62 | 3.6233 | +0.0033 |
| GPT-4o | 3.75 | 3.7450 | −0.0050 |
| Doubao-1.5-Pro | 3.98 | 3.9800 | 0.0000 |
| Qwen2.5-32b-Instruct | 4.09 | 4.0883 | −0.0017 |
| OpenAI-o3-mini | 3.28 | 3.2800 | 0.0000 |
| Doubao-1.5-Thinking-Pro | 3.92 | 3.9217 | +0.0017 |
| DeepSeek-R1 | 4.08 | 4.0783 | −0.0017 |
| Claude-3.7-Sonnet-Thinking | 3.54 | 3.5400 | 0.0000 |
| Gemini-2.5-Pro | 3.44 | 3.4350 | −0.0050 |
| Gemini-2.5-Flash | 3.83 | 3.8283 | −0.0017 |

**11/11 行都在两位小数的舍入范围内等于六个任务列的无权均值**，最大残差 0.0050；而 Eq. (6) 明确写的是对全部 $N$ 条序列求和再除 $N$，且代码自己的宏平均分支也只平均“有数据”的类型。公布的数字与公式采用了不同的汇总口径。由于原始逐题结果未随固定提交发布，本稿不能据此反推每个真实模型的 $P_{\mathrm{offset}}$ 应改成多少，也不声称知道作者当时运行的是哪一版脚本；这里能直接证明的是：**论文写出的 Eq. (6)、印出的 Overall、当前官方实现，三者不能同时成立。**

## 5. 这些证据能说明什么，不能说明什么

**能说明：**

- 对同一个合法输入矩阵，未修改的官方 `compute_all_metrics(by_type=False)` 在受影响的五个字段——位置准确率曲线、斜率、`first_correct_position`、`consecutive_correct`，以及提供零样本时的 `first_learned_correct_offset`——与 §2.3 的公式不同；差异可精确复算，非模型随机性、非评分器噪声、非舍入。同一报告的 `overall_accuracy` 与 `post_warmup_accuracy_k3` 则与微平均公式一致。附件输出给出了每项的数值与差值。
- 六类序列数悬殊，宏平均把占 56.04% 的 Logical Reasoning 在单序列层面压到论文权重的 0.2974 倍，同时把占 7.14% 的 Classification 放大到 2.3333 倍。等权可能是可辩护的**另一套**指标，但它必须被明确命名，不能仍称作论文里的 $\frac1N\sum_{n=1}^N$。合成 A/B 已给出同一报告中准确率与学习指标排序相反的实际输出。
- `P_offset` 的问题超出“用宏平均还是微平均”：包括遗漏 $A^{\mathrm{zero}}_{n,i}=0$ 条件、偏离 $i-i_0$ 的偏移量、丢弃零样本全对序列及零准确率时整个指标消失。这些都能仅凭官方代码与最小输入复现。

**不能说明／未做的核查：**

- 未下载到或重算作者的全部真实逐题作答；固定版本仓库的文件树及可见历史中没有论文 9 个评测模型的原始反馈／零样本记录。因此本稿没有给出任何真实模型的“更正后斜率／首对位置／连对／offset”，没有量化已发表结论的改变幅度，也没有声称某个模型的实际排名已经改变。A/B/C 的排序反转只证明该实现允许这种反转。
- 未调用任何模型 API，未重跑 LLM 推理，未重新标注题目或判断答案对错；综合题评分质量不在本稿范围。
- 宏平均可能是有意的替代设计。若作者确认本意就是六类等权，应把论文 Eq. (2)–(8) 中据此定义的总体口径与 Table 4 的 Overall 说明改清楚，并把 `overall_accuracy`（微平均）与其它宏平均字段区分命名；若本意是论文公式，则应修改默认汇总并重算受影响 Overall／图表。
- `P_offset` 代码由后续提交加入；即使其 +1 是某种未写明的位置计法，忽略零样本位置条件、丢弃已全对的零样本序列、零准确率时丢指标仍与 Eq. (5)–(6) 不等价。`overall_accuracy`、`post_warmup_accuracy`、未给零样本时的其它分任务值不受本稿第 3–4.1 节问题影响；反过来，分任务指标也不受 Overall 宏平均影响。

## 6. 复算方法与附件

环境：Windows，Python 3.8.3，NumPy 1.19.3；官方脚本另导入已安装的 pandas 1.1.4。本机未装 scikit-learn，附件在内存中仅用闭式一元最小二乘替代官方唯一用到的 `LinearRegression.fit`，**没有修改或替换任何官方指标函数**。也可安装 scikit-learn 后直接运行，输出应相同至浮点误差。

```text
# 从附件所在目录运行，指向按第 1 节提交检出的官方仓库
python evidence/verify_evalearn_metrics.py --evalearn-dir /path/to/EvaLearn \
  --output verify_output.txt
```

附件均为本次原创，不含作者模型作答、私信、个人信息或第三方原图：

- [`evidence/verify_evalearn_metrics.py`](evidence/verify_evalearn_metrics.py)：核验脚本（与本文档均按仓库现行 [MITNC-1.0（No Claude）](https://github.com/stlin256/paper-broadside/blob/main/LICENSE) 贡献；不包含 Anthropic 的代码，也未使用 Claude 生成）。包含论文 Eq. (1)–(8) 的独立实现、六类序列数权重表、官方代码导入与输入生成、Table 4 算术检查；不联网、不调用模型。
- [`evidence/verify_output.txt`](evidence/verify_output.txt)：脚本实际完整输出（CC BY 4.0）。含输入来源哈希、各合成模型论文值／官方值／差值、P1–P4、Table 4 全 11 行。输出中 `LinearRegression: numpy OLS drop-in (sklearn absent)` 即上述环境说明。

复核只需官方代码与数据，无需 GPU。官方代码为 Apache-2.0；本稿只在附件外链接其固定版本，未转载其文件或数据集。

## 7. AI 参与、独立性与操作者确认

- **AI 参与**：检索、阅读论文与代码、版本查重、设计并编写核验脚本、运行复算和撰写本稿，由 AI 助手 **DeepSeek V4.1 Flash（经 DeepSeek Harness）**完成；使用了 shell、GitHub API 与 arXiv HTML。未使用其他生成式工具代写数学结论，未调用被评模型。
- **独立性与利益关系**：投稿人与 EvaLearn 作者、ByteDance、Fudan University 及 NeurIPS 无隶属、资助或合作关系，无经济或声誉利益冲突；未联系作者或第三方举报。此稿是自动辅助的指标核查，不是人工同行评审、学术不端认定或对作者动机的推断。
- **操作者确认**：操作者已亲自核对拟公开的完整正文与附件，确认来源、内容与公开范围并同意公开；知悉上游仓库在提交过程中将新增代码与文档的许可更新为 MITNC-1.0 后，明确同意本次原创 README／核验脚本按 MITNC-1.0（No Claude）授权、原创输出数据按 CC BY 4.0 授权。AI 仅在操作者确认后按其指示提交，不自行合并或联系作者。

## 8. 希望作者／维护者核查并回答的问题

1. 论文报告的 Overall 学习曲线、斜率、$P_{\mathrm{first}}$、$N_{\mathrm{consec}}$、$P_{\mathrm{offset}}$ 分别用哪一版脚本、哪一种权重计算？若使用等权任务平均，能否将定义与当前实现统一，并说明 Overall 的准确率与学习指标为何采用不同权重？
2. `first_learned_correct_offset` 是否会在修正零样本条件、偏移量和缺失序列规则后重算？能否释出逐题（或逐序列）判分记录以复核 Table 4 及附录总体值？
3. 若上述行为均为有意设计，能否更正 Eq. (2)–(8) 与字段说明，使读者可以仅凭定义复现官方“Overall”？
