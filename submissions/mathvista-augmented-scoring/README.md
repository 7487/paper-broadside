# MathVista 表 2 中，增强模型的第一名取决于如何给未作答的选择题计分吗？

Lu 等的 *MathVista: Evaluating Mathematical Reasoning of Foundation Models in Visual Contexts* 在 [ICLR 2024 正式版第 6 页表 2](https://proceedings.iclr.cc/paper_files/paper/2024/file/663bce02a0050c4a11f1eb8a7f1429d3-Paper-Conference.pdf#page=6) 列出五组使用图像描述和 OCR 文本的 2-shot 模型。[第 7 页 §3.3](https://proceedings.iclr.cc/paper_files/paper/2024/file/663bce02a0050c4a11f1eb8a7f1429d3-Paper-Conference.pdf#page=7) 据此指出，GPT-4 配合程序推理（PoT）以 33.9% 在增强模型中居首，领先三组思维链（CoT）各 0.7 个百分点。对应预印本为 [arXiv:2310.02255v3](https://arxiv.org/abs/2310.02255v3)（2024-01-21，表 2 在第 7 页）。

**复算能还原这五个总分。** 保持每组 1,000 题、原始提取结果和自由回答题判分不变，仅改变选择题里没有提取出答案时的处理方式，第一名就会变化。希望核实论文实验当时采用的具体评分版本，以及表 2 的组内比较应附带哪些评分条件。

## 用同一批预测比较三种规则

按题号将[官方 testmini](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/data/testmini.json) 与下表五份存档对齐。各组的题干、选项、答案、题型、答案类型和精度均一致。逐题比较 `prediction` 和 `answer`，全部 5,000 个对错标记均吻合。每组含 540 道选择题、460 道自由回答题。

| 公开记录 | 存档准确率 | 空提取选择题中计对数 / 空提取数 | 仅空串计错 | 扩大未作答判定 |
| --- | ---: | ---: | ---: | ---: |
| [Claude-2 CoT](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/results/claude/output_claude_2shot_solution_use_caption_ocr.json) | 33.2% | 无空串 | **33.2%** | **32.4%** |
| [ChatGPT CoT](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/results/chatgpt/output_chatgpt_2shot_solution_use_caption_ocr.json) | 33.2% | 无空串 | **33.2%** | 31.7% |
| [GPT-4 CoT](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/results/gpt4/output_gpt4_2shot_solution_use_caption_ocr.json) | 33.2% | 无空串 | **33.2%** | 26.1% |
| [ChatGPT PoT](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/results/chatgpt/output_chatgpt_2shot_code_use_caption_ocr.json) | 26.8% | 31 / 163 | 23.7% | 23.7% |
| [GPT-4 PoT](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/results/gpt4/output_gpt4_2shot_code_use_caption_ocr.json) | **33.9%** | 29 / 89 | 31.0% | 30.9% |

- **存档**。按[同期评分代码](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/evaluation/calculate_score.py#L14-L52)，选择题无法识别为选项字母时，取编辑距离最小的选项，并列时取第一个。空串到任一选项的编辑距离就是该选项的字符数。两组 PoT 共 252 条空提取选择题，保存的预测全部等于第一个最短选项。
- **仅空串计错**。在选择题中按[上游 PR #22 合入时的可选规则](https://github.com/lupantech/MathVista/blob/c8221f04042cf2ae36624a4b01b4f05a828372c6/evaluation/calculate_score.py#L27-L61)将空提取记错，分母不变。GPT-4 PoT 少计 29 题，三组 CoT 并列第一。
- **扩大判定**。按[上游 PR #42 的选择题规则](https://github.com/lupantech/MathVista/blob/5f6b4deca69ecd1b8a1a4f338cee085e50524e4b/evaluation/calculate_score.py#L16-L96)再处理表示无法回答的文本及越界选项字母。规则会保留本身就是合法选项的同名文本。GPT-4 CoT 虽无空串，仍有 71 条原先计对的记录失分，GPT-4 PoT 此时又高于 GPT-4 CoT。五组中 Claude-2 CoT 居首。

这里的空串指 `extraction == ""`。[项目运行说明](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/README.md#L424-L495)中，PoT 从程序执行结果提取答案，CoT 从模型回复提取。GPT-4 PoT 的 89 条记录均有非空 `response`，其中 88 条的 `execution` 也为空，有 28 条计对。另 1 条的执行结果与标准答案相同。即使保留这一分，只改两字段均为空的记录，GPT-4 PoT 仍为 311 / 1,000。无法由提取字段单独判断模型是否已经得出了答案。

## 为什么要固定自由回答题的判分

直接对全部提取值应用[同期代码的整数转换](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/evaluation/calculate_score.py#L54-L72)，五组共有 100 条整数题预测与存档不同，其中 33 条由错变对。新增的 33 分中，31 分来自数值为整数的字符串，只有 2 分来自对非整数的截断。GPT-4 PoT 单组有 36 条不同、16 条新增计对，得到 35.5%。全部 2,090 条整数题的存档预测与直接用 `int(x)` 转换、失败记空值的结果相符。同期代码则先用 `float(x)` 解析再取整。这个对照只能说明两种实现的结果差异，不能确定当年实际运行了哪一版。

为检查结论是否依赖于固定存档，再把五组全部按同一版本的归一化函数重算。下表为每千题正确数，比较的是**同一行内**关闭和开启 `--ignore_empty_extractions` 的变化。

| 评分版本 | 默认第一名 | 开启选项后的第一名 | 开启后 GPT-4 PoT |
| --- | --- | --- | ---: |
| [#22 合入点](https://github.com/lupantech/MathVista/blob/c8221f04042cf2ae36624a4b01b4f05a828372c6/evaluation/calculate_score.py#L27-L82) | GPT-4 PoT 355 | ChatGPT CoT 335 | 326 |
| [#42 合入点](https://github.com/lupantech/MathVista/blob/5f6b4deca69ecd1b8a1a4f338cee085e50524e4b/evaluation/calculate_score.py#L53-L118) | GPT-4 PoT 355 | Claude-2 CoT 与 GPT-4 PoT 各 325 | 325 |
| [含 #46 的版本](https://github.com/lupantech/MathVista/blob/b531183393c4b74459a274c4795dc29e2ebe3133/evaluation/calculate_score.py#L53-L119) | GPT-4 PoT 354 | Claude-2 CoT 325 | 324 |

[#46](https://github.com/lupantech/MathVista/pull/46) 改为拒绝非整数数值。最后一行两者仅差一题，上一行则并列。因此不能把其中一种排名当成模型能力的确定顺序，也不宜把前一张表的结果直接当作某版完整评分器的输出。

## 既有报告、适用范围和复核

[Issue #19](https://github.com/lupantech/MathVista/issues/19) 已报告空串匹配问题。[作者对 Issue #41 的说明](https://github.com/lupantech/MathVista/issues/41#issuecomment-6619172007)解释了近似匹配的用途，指出保留默认规则是为了可比性，并建议新评测启用扩展选项。本次补充的是表 2 五组增强模型的逐题复算和跨版本对照。同论文已有案件 [PIR-2026-000047](https://stlin256.github.io/paper-broadside/cases/PIR-2026-000047/)（[PR #29](https://github.com/stlin256/paper-broadside/pull/29)）核查纯文本组的示例题重合。本稿所查的五组增强模型和计分问题均不同。

本次未重新生成回复、执行模型给出的程序或调用答案提取模型。未取得历史运行日志。若原始评分器、运行配置或逐题文件另有版本，请以同一版本重新核对。结论仅涉及 testmini 的五行，无法外推至完整测试集、GPT-4V 或训练数据泄漏。

唯一附件 [`evidence/recount.py`](evidence/recount.py) 为本次编写的复算脚本。在此目录用 Git 和 Python 3.12 运行以下命令。

```sh
git clone --no-checkout https://github.com/lupantech/MathVista.git
python evidence/recount.py MathVista
```

脚本从本地 Git 对象读取固定版本的六份 JSON 和 #42 合入点的正则表达式，不执行上游脚本或模型代码。每行三组数字依次采用存档自由回答判分、先转浮点再取整、仅接受整数值。组内依次为默认、仅空串、扩大判定。末尾按版本汇总开关前后的最高分。脚本只输出汇总数。

本次由 OpenAI Codex（GPT-6）核对论文、公开讨论和代码，编写及运行复算脚本，并用所列版本的归一化函数交叉核对后起草。材料来自同一研究项目，未作独立模型实验。利益关系见 PR 声明。原创代码和文档按 MIT、原创统计汇总按 CC BY 4.0 提供。未附题目、图像、逐题答案或模型回复，第三方材料沿用[原许可](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/README.md#L540-L552)。
