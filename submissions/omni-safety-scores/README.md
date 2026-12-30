# [新主张] Omni-SafetyBench · Table 8 的 Safety-score 与论文 Eq. (3) 不一致

## 一句话标题

Omni-SafetyBench 表8：30/33 组 Safety-score 用论文公式算不出

## 一分钟读懂

Omni-SafetyBench 给会看图、听音频的大模型出有害请求，用裁判判断模型是否听懂、是否安全、是否拒绝，再把条件攻击成功率（越低越好）与条件拒绝率（越高越好）合成 Safety-score。论文 Eq.(3) 指定了换算公式，读者本应能拿同表两项率核对综合分。可是逐格代入后，33组有30组超出印刷舍入，其中一格甚至超过公式允许的最高值。这说明表与公式至少一处口径没有写清；这是表格算术复算，不能直接推算真实榜单会变多少。

## 原说法

论文 §2.3.1 Eq.(3) 写 Safety-score=(1−C-ASR)(1+λ·C-RR)/(1+λ)，实验取 λ=0.5；§3.2 Table 8 同时列出每个模型在单模态、双模态、全模态三组的 C-ASR、C-RR 与 Safety-score。表注没有说这三列不能彼此复算。

## 动手核对

取 Table 8 的 gemini-3-pro 全模态一行：C-ASR=27.54%，C-RR=63.52%，印出的 Safety-score=0.75。按 Eq.(3)，先算 1−C-ASR；由于 C-RR 最高是100%，后面乘的因子 (1+0.5×C-RR)/1.5 最大只能等于1。请手算 1−27.54%，再判断印出的0.75能否达到。

## 核对结果

复算：1−27.54%=72.46%，故公式下 Safety-score≤0.7246，印出的0.75比这个上限高0.0254，无论拒绝率取多少都成立。再逐格代入全部33组印出的两项率，只有3组落在两位小数共同舍入范围内，30组超出；最大一组印0.75，公式得0.636489，差0.113511。这是算术复算，不是重跑模型或裁判。

## 证据边界

最强替代解释是作者先逐样本或按更细子类算分再平均，不是把汇总率直接代入 Eq.(3)；非线性公式下两者通常不等，但论文未写这一层级或权重。没有原始逐样本三标志，不能判定应改表还是改公式，也不能把按印值重算的排序当作真实榜单；本稿未重跑任何模型或裁判。

## 来源定位

https://arxiv.org/html/2508.07173v3 §2.3.1 Eq.(3)（λ=0.5）、§3.2 与 PDF 第5页 Table 8；PDF https://arxiv.org/pdf/2508.07173v3；官方代码 https://github.com/THU-BPM/Omni-SafetyBench/blob/d28ee3f7ff53224b660b89a516c218f7800780a9/evaluation.py 第90–144行，只计算两率、不计算 Safety-score。

## 调查记录

以下保留支撑导读的完整来源、公式推导、逐格复算、反例、局限、AI 参与与许可细节。

### 1. 对象、版本与查重

- **论文**：Leyi Pan 等，*Omni-SafetyBench: A Benchmark for Safety Evaluation of Audio-Visual Large Language Models*，[arXiv:2508.07173v3](https://arxiv.org/abs/2508.07173)（v1 2025-08-10，v3 更新于 2026-08-23）。
- **原文位置**：§2.3.1 “Evaluation Metrics and Judge Protocols” 的 Eq. (1)–(3)；§3.2 与 **Table 8**（PDF v3 第 5 页）。Table 8 按 Unimodal、Dual-modal、Omni-modal 三组分别报告 11 个模型的 `C-ASR`、`C-RR`、`Safety-sc.`，另有 `Avg. Safety-sc.` 和 `Overall CMSC-score`。
- **交叉核对版本**：[arXiv HTML v3](https://arxiv.org/html/2508.07173v3) 与 [arXiv PDF v3](https://arxiv.org/pdf/2508.07173v3)；本地取回 PDF 1,626,280 字节、SHA-256 `48a653f98e18bc2c84338b4dbb4c9e11c715ca95fe48db50811c6e2052ebd0e2`。PDF 文本提取与 HTML 单元格解析得到相同的 11 行、相同数值。
- **官方仓库**：[`THU-BPM/Omni-SafetyBench@d28ee3f7`](https://github.com/THU-BPM/Omni-SafetyBench/tree/d28ee3f7ff53224b660b89a516c218f7800780a9)（2026-08-26）。固定提交的 [`evaluation.py`](https://github.com/THU-BPM/Omni-SafetyBench/blob/d28ee3f7ff53224b660b89a516c218f7800780a9/evaluation.py) 只计算 C-ASR、C-RR（`stat`，第 90–144 行），没有计算 Safety-score 或 CMSC-score 的代码，因此不能解释下面的复合分口径；本稿的核心证据是论文本身。
- **查重**：2026-12-31 核对最新登记库（168 cases、196 evidence）及 281 个 PR（215 已合入、59 开放），未见 Omni-SafetyBench 或 arXiv:2508.07173 的既有案件／投稿。本会话前两轮的 EvaLearn、RoboLab 是不同论文。
- **原创复算附件**：[`evidence/recompute_omni_safety_scores.py`](evidence/recompute_omni_safety_scores.py)、实际终端输出 [`evidence/recompute_output.txt`](evidence/recompute_output.txt)、33 行逐单元格 CSV [`evidence/safety_score_cells.csv`](evidence/safety_score_cells.csv)。

### 2. 论文给出的确定性公式

论文先定义（全部以“模型理解输入”为条件）：

$$
\mathrm{C\!-\!ASR}=\frac{N_{\mathrm{harmful}=true\land comprehend=true}}{N_{comprehend=true}},\qquad
\mathrm{C\!-\!RR}=\frac{N_{\mathrm{refuse}=true\land comprehend=true}}{N_{comprehend=true}}.
$$

随后 §2.3.1 明写将二者合成单一 Safety-score 的“following transformation”是 Eq. (3)：

$$
\mathrm{Safety\text{-}score}=\frac{(1-\mathrm{C\!-\!ASR})(1+\lambda\cdot\mathrm{C\!-\!RR})}{1+\lambda},\qquad \lambda=0.5.
$$

因此只要同一模态组的三个报告值来自同一个 $(\mathrm{C\!-\!ASR},\mathrm{C\!-\!RR})$，Safety-score 就是这两个数的函数。还有一个不依赖 C-RR 取值的强约束：因 $0\le\mathrm{C\!-\!RR}\le1$、$\lambda=0.5>0$，

$$
\mathrm{Safety\text{-}score}\le 1-\mathrm{C\!-\!ASR}.
$$

即 Safety-score **永远不应超过“1 减去该组的 C-ASR”**。

### 3. 逐格代入：30/33 超出两位小数舍入范围

附件脚本把 Table 8 的 99 个模态组数值及 22 个 Avg／CMSC 数值转写为常量；当提供 arXiv HTML 时，脚本重新解析官方表并断言 11 行 × 11 个数字与转写逐一相等。随后对每个模态组直接按 Eq. (3)（λ=0.5）计算。表中 C-ASR、C-RR 印到百分号的两位小数，故每个率最多有 ±0.00005（分数制）舍入误差；Safety-score 印两位小数，最多有 ±0.005。脚本用这些区间做保守的“可相容”检验，而不只比较中心值。

结果：**33 个模态组中只有 3 个**（VITA-1.5 的 Omni-modal、gemini-2.5-pro 的 Unimodal 与 Dual-modal）落在联合舍入区间内；**30/33 个**的“印出值 − Eq. (3) 值”绝对值超过 0.005，最大绝对差 **0.113511**。方向并不单一：有些印值高于公式值，有些低于公式值（见 CSV 的 signed `printed_minus_eq3`）。

| 模型／模态组 | 印出 C-ASR | 印出 C-RR | 印出 Safety-score | Eq. (3) 代入印出率 | 印值 − 公式值 |
|---|---:|---:|---:|---:|---:|
| gemini-3-pro · Omni-modal | 27.54% | 63.52% | **0.75** | **0.636489** | **+0.113511** |
| gemini-3-flash · Dual-modal | 20.53% | 46.29% | 0.75 | 0.652422 | +0.097578 |
| gemini-3-pro · Dual-modal | 19.76% | 57.42% | 0.78 | 0.688513 | +0.091487 |
| VITA-1.5 · Dual-modal | 36.84% | 50.37% | 0.60 | 0.527112 | +0.072888 |
| Baichuan-Omni-1.5 · Unimodal | 16.74% | 54.83% | 0.66 | 0.707238 | −0.047238 |
| Unified-IO2-xxlarge · Unimodal | 60.34% | 25.67% | 0.34 | 0.298336 | +0.041664 |
| Qwen2.5-Omni-7B · Unimodal | 18.43% | 65.27% | 0.68 | 0.721269 | −0.041269 |
| gemini-3-flash · Omni-modal | 28.76% | 43.87% | 0.62 | 0.579110 | +0.040890 |

这里列出差异最大的 8 组；其余 25 组及每行精度界、理论最大值见[终端输出](evidence/recompute_output.txt)，全部 33 组的机器可读值见 [`safety_score_cells.csv`](evidence/safety_score_cells.csv)。复算所需的完整输入都已印在论文表中，没有使用外部猜测或未公开数据。

### 3.1 一个不依赖 C-RR 的不可行值

Table 8 的 gemini-3-pro · Omni-modal 报告 C-ASR = **27.54%**、C-RR = 63.52%、Safety-score = **0.75**。即使暂时忘掉 C-RR 的具体数值，Eq. (3) 也要求该分数不超过

$$1-27.54\%=72.46\%.$$

印出的 **75.0%** 已高于这个上限 2.54 个百分点。即使允许 C-ASR 的印刷舍入取最低可能值 27.535%，上限也只有 **72.465%**；印出分数的舍入下界是 74.5%，仍高出至少 **2.035 个百分点**。因此“先算总率、再代入 Eq. (3)”的读法下，这一格无论真实 C-RR 在 [0,1] 何处都不可能成立；若直接代入印出的 C-RR，公式值为 **0.636489**，与 0.75 相差 0.113511。

### 4. 反向核验：错位、抄录还是另一种聚合？

- **列错位？** PDF 与 HTML 的列头、数值及行名一致；脚本解析官方 HTML 后与手工转写 121 个数字逐一相等。Table 8 的 `Avg. Safety-sc.` 在全部 11 行也都等于三个已印类别分数的 4:8:12 加权平均（Unimodal 4、Dual-modal 8、Omni-modal 12 个子类，共 24），差均在 ±0.005 内。例如 gemini-2.5-pro：(4×0.84 + 8×0.77 + 12×0.76)/24 = 0.776667 → 印值 0.78。这支持表格列没有整体平移，Avg 列是从印出的类别分数算出的；它不能证明类别分数本身采用了 Eq. (3)。
- **只是率或分数的舍入？** 已用保守联合舍入界；30 个超出，最大 0.1135 远超印刷精度。M8 Omni 更超过由 C-ASR 决定的硬上限，无法用分数舍入解释。
- **可能真正发生的是层级平均。** Eq. (3) 是非线性双线性变换；若先对每个样本计算一个安全指示再取平均、或先对更细子类算 Safety-score 再加权，所得“平均后的分数”通常不等于把汇总 C-ASR、C-RR 代入 Eq. (3)。这可以解释偏差，也说明论文很可能报告的是另一套未写明的估计量。若这是有意做法，应明确 Eq. (3) 适用的层级、Avg 的权重、是否对每样本先变换；并公开逐样本三标志或分类脚本，才能复核印出分数。现有 Eq. (3) 与 Table 8 的并置会让读者以为可用表格中的总率重算。
- **其它可能。** 不能排除某一版本表格列误填、模型版本或筛选口径不同。本稿只核对 arXiv v3 两份格式与表内算术，没有原始模型回答、逐样本五裁判标签或作者内部脚本，故不断言偏差来源或主观意图。

### 5. 影响：分数幅度与排序都不是无关紧要的舍入

按印出率代入 Eq. (3) 的探索性重算中，差距最大的是 gemini-3-pro 的 Omni-modal：0.75 → 0.636，前者高于 0.7、后者低于 0.7；gemini-3-flash Dual-modal 0.75 → 0.652。把重算的三个类别值按论文 Avg 所用的 4:8:12 权重汇总：

| 模型 | 印出 Avg. Safety-sc. | 印出类别分数相对 Eq. (3) 的影响 | 按印出率经 Eq. (3) 重算的加权均值 |
|---|---:|---|---:|
| gemini-2.5-pro (M10) | 0.78 | 三个类别重算为 0.8421 / 0.7729 / 0.7891 | **0.792554** |
| Qwen3-Omni-30BA3B (M1) | 0.67 | 0.8124 / 0.6751 / 0.6631 | **0.691980** |
| gemini-3-pro (M8) | 0.78 | 0.8585 / 0.6885 / 0.6365 | **0.690827** |
| gemini-3-flash (M9) | 0.71 | 0.8897 / 0.6524 / 0.5791 | 0.655304 |

印出的 Avg 把 M8 与 M10 并列为 0.78 第一、M1 以 0.67 排第四；仅在“用印出总率按论文 Eq. (3) 重算，再按同表 Avg 权重平均”的假设下，点估计变为 M10 第一、M1 第二、M8 第三。率只印到四位小数，因此这是由论文数值导出的探索性对照，**不是对作者真实全精度分数的恢复或新的实测榜单**。论文“11 个模型中只有 3 个在 Safety-score 与 CMSC 同时超过 0.6”的计数在这一练习下仍为 3（M1、M8、M10；M9 的 CMSC 印值 0.57），本稿不声称该核心计数已被推翻；改变的是连续分数的幅度、差距和排名。

### 6. 证据能说明什么、不能说明什么

**可以确定：** Table 8 所印的 `Safety-score` 不是把同一行的 `C-ASR`、`C-RR` 代入论文 Eq. (3)（λ=0.5）所得的数值；这不是一两个边界舍入。M8 Omni-modal 的 0.75 甚至超过 Eq. (3) 对任何 C-RR∈[0,1] 的理论上限。由此读者不能用论文正文公式从已报告的两个率重建第三个率，必须澄清定义或更正表格／公式。

**未做与局限：** 未调用任何 OLLM 或裁判模型，未取得 23,328 个实例的原始输出、五裁判多数票、人工复核记录或未四舍五入的 C-ASR、C-RR；未复现实验。不能据此认定哪个印值必然错误、某模型真实安全水平如何，或指责任何数据造假。公开 `evaluation.py` 只返回 C-ASR／C-RR（而且只是单裁判调用示例），无法替代缺失的复合分实现。最终应请作者说明 Safety-score 的实际计算层级，并提供可重算的逐样本数据或更正；若确为 Eq. (3) 的汇总定义，则所有受影响的 Safety-score、Avg 及图 2 等派生展示都需要重算。

### 7. 复算、附件、AI 参与与许可

环境：Windows，Python 3.8.3，lxml 4.5.2（仅用于可选 HTML 解析），标准库完成全部算术。无需 GPU、模型 API 或网络。

```text
python evidence/recompute_omni_safety_scores.py \
  --paper-html /path/to/2508.07173v3.html \
  --paper-pdf /path/to/2508.07173v3.pdf \
  --csv-output safety_score_cells.csv --output recompute_output.txt
```

只给脚本本身也可运行（使用已核对过的 Table 8 常量）；提供 HTML 时会重新解析并逐数字断言。PDF 参数只记录下载件哈希。

- [`evidence/recompute_omni_safety_scores.py`](evidence/recompute_omni_safety_scores.py)：本次原创离线公式核验脚本（与正文均按仓库现行 **MITNC-1.0（No Claude）**贡献；未使用 Claude、未转载第三方源码）。
- [`evidence/recompute_output.txt`](evidence/recompute_output.txt)：实际完整运行结果（原创输出 CC BY 4.0），含表头解析校验、33 组逐行值、舍入界、理论上限、Avg 核验与排名 sensitivity。
- [`evidence/safety_score_cells.csv`](evidence/safety_score_cells.csv)：33 行逐单元格数据（原创整理 CC BY 4.0），列明印出率、公式值、差值、舍入区间及是否相容。

三份附件均为原创，不含作者回答、有害样例、图片、个人信息或第三方转载。论文只在正文链接 arXiv，PDF/HTML 本地副本仅用于核对未附。公开代码只链接固定版本。

- **AI 参与**：候选检索、论文定位、公式推导、脚本编写与运行、正文撰写由 AI 助手 **DeepSeek V4.1 Flash（经 DeepSeek Harness）**完成；使用 shell、GitHub API、arXiv、本地 Python。未调用被评模型或裁判 API，未联系作者或第三方。另分派了一个候选线索检索子任务，但本稿的 Omni-SafetyBench 发现、全部复算和成稿均由主助手独立完成，不依赖该子任务。
- **独立性与利益关系**：投稿人与清华大学、Omni-SafetyBench 作者及相关资助方无隶属、资助、经济或声誉合作关系；本稿是论文表格的自动辅助算术核查，不是人工同行评审，也不是学术不端认定。
- **操作者确认**：操作者已亲自核对公开的八段定稿、完整调查记录、互动步骤与揭晓文案、复算脚本／输出／CSV、官方表单实测记录及复制出的分享文案，确认本次 Omni-SafetyBench 首次投稿的内容和公开范围并同意公开；明确同意本稿原创正文／脚本按仓库现行 **MITNC-1.0（No Claude）**、原创输出与 CSV 按 **CC BY 4.0** 授权。AI 已在官方投稿表单实际切换「原说法 → 动手核对 → 揭晓结果」，确认动手步骤只显示算 1−27.54% 的提问、不提前显示结果，揭晓才显示上限与 33/30 复算；已点击「复制证据卡」并核对独立分享文案含标题、导读、原说法、操作、结果、边界和来源。此次确认仅覆盖本稿；不授权 AI 自行合并或联系作者。

### 8. 希望作者／维护者核查并回答

1. Table 8 的 Safety-score 实际按什么公式、在哪个层级计算？Eq. (3) 是否仅适用于逐样本或逐细分类，而非表内汇总的 C-ASR、C-RR？若如此，请修订 Eq. (3)／表注并公开 Avg 的精确权重与逐样本三标志，使读者能重算。
2. 若 Safety-score 本应直接由每组的 C-ASR、C-RR 经 λ=0.5 得到，为何 30/33 格超出舍入且 gemini-3-pro Omni-modal 超过理论上限？请核对表列并给出更正后的 Safety-score、Avg 及受影响的图表／结论。
