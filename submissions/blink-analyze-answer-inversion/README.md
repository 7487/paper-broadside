# BLINK (ECCV 2024, arXiv:2404.12390v4) · `analyze_answer` 空白分词交集与未归一化回退在 Jigsaw 与 Visual Similarity 上将 GPT-4o 逾两成回答误抽或反判

## 1. 核查对象与原文位置

- **论文**：Xingyu Fu, Yushi Hu, Bangzheng Li, Yu Feng, Haoyu Wang, Xudong Lin, Dan Roth, Noah A. Smith, Wei-Chiu Ma, Ranjay Krishna. *BLINK: Multimodal Large Language Models Can See but Not Perceive*.
  - **ECCV 2024 正式会议版**：LNCS pp. 148–166（DOI [`10.1007/978-3-031-73337-6_9`](https://doi.org/10.1007/978-3-031-73337-6_9)；[ECVA 公开 PDF](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/03356.pdf)，**§4.1 p. 11** 与 **Table 1 p. 12**）。
  - **arXiv 预印本（含完整附录）**：[`arXiv:2404.12390v4`](https://arxiv.org/abs/2404.12390v4)（2024-07-03，[PDF](https://arxiv.org/pdf/2404.12390v4)），**§4.1 p. 11**、**Table 1 p. 12**（测试集）、**Appendix `Evaluation Prompts` pp. 21–22**、**Table 4 p. 24**（验证集分任务明细，对应源码 `Tables/val_results.tex`）。
- **论文报告的关键数值（GPT-4o 对比 GPT-4V / GPT-4 Turbo）**：
  - **Table 1（测试集，p. 12）**：GPT-4o 在 `Validation (1,901)` 均值 **60.04%**、`Test (1,906)` 均值 **59.03%**；但在两项三图二选一任务上显著落后于同系列前代模型——`Visual Similarity (136)` 仅 **65.44%**（GPT-4V 与 GPT-4 Turbo 均为 **83.09%**），`Jigsaw (150)` 仅 **58.00%**（GPT-4V 为 **62.67%**，GPT-4 Turbo 为 **66.00%**）。
  - **Table 4（验证集，arXiv v4 p. 24）**：GPT-4o 的 `Jigsaw (150)` 仅 **55.33%**（GPT-4V **70.00%**，GPT-4 Turbo **69.33%**），`Visual Similarity (135)` 仅 **72.59%**（GPT-4V **78.52%**，GPT-4 Turbo **80.74%**），14 任务宏平均 **60.04%**。
- **官方代码与公开输出（固定提交 `529b0ba0`）**：[`zeyofu/BLINK_Benchmark`](https://github.com/zeyofu/BLINK_Benchmark/tree/529b0ba055416dea5df79d594e7f62a910d8a308)（Apache-2.0）
  - [`eval/test_benchmark.py#L10-L44`](https://github.com/zeyofu/BLINK_Benchmark/blob/529b0ba055416dea5df79d594e7f62a910d8a308/eval/test_benchmark.py#L10-L44)（`analyze_answer`，自 2024-04-18/05-15 起保持该规则逻辑，早于 2024-07-02 合入 GPT-4o / GPT-4 Turbo 输出的提交 `90490185a7`）
  - [`eval/evaluate.py#L48-L55`](https://github.com/zeyofu/BLINK_Benchmark/blob/529b0ba055416dea5df79d594e7f62a910d8a308/eval/evaluate.py#L48-L55)（严格字符串相等 `predictions[idx] == gold_answer`）
  - [`eval/multiple_choice.py`](https://github.com/zeyofu/BLINK_Benchmark/blob/529b0ba055416dea5df79d594e7f62a910d8a308/eval/multiple_choice.py)（`match_multiple_choice`）
  - [`eval/val_answers.json`](https://github.com/zeyofu/BLINK_Benchmark/blob/529b0ba055416dea5df79d594e7f62a910d8a308/eval/val_answers.json) 与 [`eval/saved_outputs/`](https://github.com/zeyofu/BLINK_Benchmark/tree/529b0ba055416dea5df79d594e7f62a910d8a308/eval/saved_outputs) 全部 19 个模型的原始输出与抽取结果（重点：[`GPT4o/Jigsaw.json`](https://github.com/zeyofu/BLINK_Benchmark/blob/529b0ba055416dea5df79d594e7f62a910d8a308/eval/saved_outputs/GPT4o/Jigsaw.json)、[`GPT4o/Visual_Similarity.json`](https://github.com/zeyofu/BLINK_Benchmark/blob/529b0ba055416dea5df79d594e7f62a910d8a308/eval/saved_outputs/GPT4o/Visual_Similarity.json)）。
- **查重与边界**：截至 2026-12-29，已核对 `stlin256/paper-broadside` 登记库与全部已有 PR（#1–#75），未见涉及 BLINK（`arXiv:2404.12390`）的记录；亦已核对 `zeyofu/BLINK_Benchmark` 全部 15 条 Issues（#1–#15），未见针对 `analyze_answer` 空白分词反判的讨论。本次核查仅审计官方答案抽取与严格匹配评分链路，未重新调用任何模型推理 API，亦未触及未公开的测试集标准答案。

---

## 2. 核心主张（可检验、可推翻）

在 BLINK（ECCV 2024 / `arXiv:2404.12390v4`）及其固定版本官方仓库 `zeyofu/BLINK_Benchmark@529b0ba0` 中，`eval/saved_outputs` 逐格复现了论文 Table 4 全部 **285 / 285 个单元格**（19 个模型 × 14 任务 + 验证集宏平均，零偏差）。核查该存档与官方抽取函数 `analyze_answer`（`eval/test_benchmark.py#L25-L41`）发现：

1. **核心机制**：`analyze_answer` 在回退 GPT-3.5 之前，先直接对未去标点、未去 Markdown 格式的空白分词集合求交（`set(all_choices).intersection(set(gpt_answer.split()))`），且未对 GPT-3.5 回退输出做选项前缀归一化或合法选项范围校验。在三图二选一任务 **Jigsaw** 与 **Visual Similarity** 中（第 1 张为参考图，两个选项分别为 `(A) the second image` 与 `(B) the third image`），GPT-4o 常在推理正文中按图像顺序把三张图顺记为 `(A)/(B)/(C)`（即把第 2 张图称作 `the second image (B)`、第 3 张图称作 `the third image (C)`）。
2. **第一层（无歧义 Markdown 粗体覆写显式终答）**：在 **Jigsaw** 上，GPT-4o 有 **19 / 150 道验证题**与 **21 / 150 道测试题**在文末显式写明最终选项 `**(A) the second image**`（同时给出选项字母 `(A)` 与选项原文 `the second image`）。由于 `split()` 保留粗体星号，`"**(A)"` 无法匹配 `"(A)"`，导致 `intersect_last` 为空，而正文中带空格的 `"(B)"`（来自 `the second image (B)`）使 `intersect == ['(B)']`，规则分支直接跳过 GPT-3.5 并返回 **`(B)`**，将模型显式选出的 `(A)` 反判为 `(B)`。仅修正这 **19 道**无歧义验证题（其中 17 题真值为 `(A)`、2 题为 `(B)`），GPT-4o 的 Jigsaw 验证集准确率即由 **55.33%（83/150）升至 65.33%（98/150，+10.00 个百分点）**，14 任务验证集宏平均由 **60.04% 升至 60.76%（+0.71 个百分点）**。
3. **第二层（同一空白分词捕获纯散文结论中的 `second image (B)` 及未校验越界回退 `(C)`）**：
   - **Jigsaw**：另有 **10 / 150 验证题**（7 题真值 `(A)`、3 题 `(B)`）与 **12 / 150 测试题**在末段明确选定 `the second image (B)`（无单独选项行）并被 `split_last` 判为 `(B)`；另有 **2 验证题**（1 题真值 `(B)`、1 题 `(A)`）与 **2 测试题**选定 `the third image (C)` 却被 GPT-3.5 回退抽成该任务不存在的 **`(C)`**。合计 **31 / 150 验证题（20.67%）**、**35 / 150 测试题（23.33%）**被误抽；修正后 Jigsaw 验证集准确率升至 **68.67%（103/150，+13.33 个百分点）**，基本抹平论文报告的与 GPT-4V（70.00%）和 GPT-4 Turbo（69.33%）的落差。
   - **Visual Similarity**：**22 / 135 验证题（16.30%）**（17 题真值 `(A)`、5 题 `(B)`）与 **33 / 136 测试题（24.26%）**明确选定 `the second image (B)` 却被判为 `(B)`（验证集 22/22、测试集 32/33 由 `analyze_answer` 空白分词直接捕获，另 1 道测试题 `test_Visual_Similarity_93` 由 GPT-3.5 回退判为 `(B)`）；另有 **6 / 135 验证题**（1 题真值 `(B)`、5 题 `(A)`）与 **3 / 136 测试题**选定 `the third image (C)` 却被回退抽成越界选项 **`(C)`**。合计 **28 / 135 验证题（20.74%）**、**36 / 136 测试题（26.47%）**被误抽；修正后 Visual Similarity 验证集准确率由 **72.59%（98/135）升至 82.22%（111/135，+9.63 个百分点）**，反超 GPT-4V（78.52%）与 GPT-4 Turbo（80.74%）位列验证集第一；两任务合并使 GPT-4o 验证集宏平均由 **60.04% 升至 61.68%（+1.64 个百分点）**。
4. **同源函数的跨模型双向印证**：同一空白分词缺陷在 GPT-4 Turbo 的 `IQ_Test` 验证集上产生反向假阳性（`val_IQ_Test_36` 显式作答 `**(C) picture C**.`，被抽取为正文早先出现的 `(A)` 并意外命中真值 `(A)`）；同一函数未归一化 GPT-3.5 冗长返回串（如 `"(C) About the same"`、`"(C) Point C"`），导致 `evaluate.py#L51` 的严格相等在 8 个模型上拒判 **33 条验证集**与 **29 条测试集**有效前缀预测（验证集 15 条首选项与真值一致，含 Claude 3 OPUS 的 5 题）。

**可推翻条件**：如果作者提供证据证明论文 Table 1 / Table 4 所用 GPT-4o 分数并非由 `eval/saved_outputs` 中的 `prediction` 字段生成（但 `saved_outputs` 与 Table 4 全部 285 个单元格完全一致），或明确说明评测协议有意把包含 Markdown 粗体 `**(A) the second image**` 的回答判给 `(B)`、且把 `the second image (B)` 视为模型选择“第三张图”，则相应归因或第二层统计应予修正。

---

## 3. 详细观察与可复核证据

### 3.1 `analyze_answer` 缺陷代码定位与复现对照

官方 [`eval/test_benchmark.py#L25-L41`](https://github.com/zeyofu/BLINK_Benchmark/blob/529b0ba055416dea5df79d594e7f62a910d8a308/eval/test_benchmark.py#L25-L41) 如下：

```python
intersect = list(set(all_choices).intersection(set(gpt_answer.split())))
intersect_last = list(set(all_choices).intersection(set(gpt_answer.split('\n\n')[-1].split())))
if gpt_answer in ["A", "B", "C", "D", "E"]:
    prediction = "(" + gpt_answer + ")"
elif gpt_answer in ['(A)', '(B)', '(C)', '(D)', '(E)']:
    prediction = gpt_answer
elif (len(intersect) != 1 and len(intersect_last) != 1) or len(intersect) < 1:
    choices = ['(A)', '(B)', '(C)', '(D)', '(E)']
    options = '\n'.join([f'{choices[i]} {d["choices"][i]}' for i in range(len(d['choices']))])
    extracted_answer = match_multiple_choice(f"{d['question']}\nSelect from the following choices", options, gpt_answer)
    prediction = extracted_answer
else:
    if len(intersect_last) == 1:
        intersect = intersect_last
        gpt_answer = gpt_answer.split('\n\n')[-1]
    prediction = intersect[0]
```

在 `Jigsaw` 与 `Visual Similarity` 中，`all_choices = ['(A)', '(B)']`（来自 Hugging Face `BLINK-Benchmark/BLINK` 提示词：`(A) the second image` / `(B) the third image`）。上述代码存在三条相互叠加的失效路径：

1. **Markdown 粗体 / 标点导致末段终答隐身，退回全文捕获正文 `(B)`**：以 `val_Jigsaw_2` 与 `val_Jigsaw_4` 为精确对照——
   - `val_Jigsaw_2`（无粗体）：正文写 `the second image (B)`，末段写 `(A) the second image` → `intersect_last = ['(A)']` → 正确抽出 **`(A)`**。
   - `val_Jigsaw_4`（仅多出 `**...**`）：正文写 `the second image (B)`，末段写 `So, the answer is:\n**(A) the second image**` → `"**(A)"` 不在 `['(A)', '(B)']` 内，故 `intersect_last = []`，而全文 `intersect = ['(B)']` → 跳过 GPT-3.5，直接抽出 **`(B)`**（该题真值为 `(A)`）。
   - 同理，在 `Art_Style` 中（例如 `val_Art_Style_2`），GPT-4o 同样在正文写 `the second image (B)`，但末段几乎不用粗体（仅写 `(A) the second image`），因而验证集未触发反判（测试集仅 `test_Art_Style_110` 出现 1 例无终答行的散文反判）。
2. **空白分词直接捕获图像序号 `(B)`，绕过 GPT-3.5**：当模型不单独附选项行、仅写 `The second image (B) is most similar to the first image... whereas the third image (C)...` 时，`(C)` 不在 `all_choices` 中，`set(['(A)', '(B)']) & set(fp.split())` 唯一命中 `'(B)'`，直接判为 `(B)`（即“第三张图”）。
   - 这种截获是**单向不对称的**：当模型选第三张图并同时提及 `the second image (B)`（无 `(A)`）时，`split()` 抓到 `'(B)'` 会凑巧与真意一致；当模型选第二张图并写 `the second image (B)` 时，`split()` 抓到 `'(B)'` 则必然反判。
3. **GPT-3.5 回退既未校验合法选项范围，也未剥离选项文本**：
   - 当模型仅写 `the third image (C)` 时，`intersect` 为空并调用 `match_multiple_choice`，但 GPT-3.5 仍返回该二选题不存在的 **`"(C)"`**（Jigsaw 验证/测试各 2 题；Visual Similarity 验证 6 题、测试 3 题）。
   - 当 GPT-3.5 返回 `"(C) About the same"` 或 `"(C) Point C"` 时，`analyze_answer` 原样存入 `prediction`，在 `eval/evaluate.py#L51` 的 `predictions[idx] == gold_answer` 比较中一律计错。

### 3.2 全量模拟一致性与定量核查结果

运行 [`evidence/verify_blink_extraction.py`](evidence/verify_blink_extraction.py) 对 `zeyofu/BLINK_Benchmark@529b0ba0` 进行确定性复核（完整结构化输出见 [`evidence/verification_report.json`](evidence/verification_report.json)）：

- **论文 Table 4 逐格对齐**：由 `eval/saved_outputs/*/*.json` 计算的 19 模型 × 15 列共 **285 / 285 个单元格**与 `arXiv:2404.12390v4` Table 4 **完全一致（0 偏差）**。（附注：`eval/saved_val_predictions/GPT4V.json` 在 `val_Functional_Correspondence_26` 一题上与 `saved_outputs/GPT4V` 差 1 题，前者为 `(D)`、后者及真值为 `(C)`，Table 4 的 `26.15 / 51.14` 对应 `saved_outputs`。）
- **规则分支精确复现**：在 GPT-4o 全部 14 项任务（val + test）上，复现 `analyze_answer` 规则分支与存档 `prediction` 的偏差为 **0 例**，证实存档中的 `split_full` / `split_last` 预测正是该代码路径的直接产物；且在 `Jigsaw`（val 150 + test 150）与 `Visual Similarity`（val 135 + test 136）全部 571 题上未发现反向误抽（`stated=(B)` 误判为 `(A)` 为 **0 例**），未归类项为 **0 例**。

#### 表 1：GPT-4o 在 Jigsaw 与 Visual Similarity 上的逐类误抽明细与验证集得分变化

| 任务与划分 | 题数 N | 原判分布 `(A)/(B)/(C)` | 修正后分布 `(A)/(B)` | 误抽子类（触发路径与变换） | 误抽题数 | 验证集真值 `(A)/(B)` | 验证集净变化 |
| --- | ---: | --- | --- | --- | ---: | --- | ---: |
| **Jigsaw (val)** | 150 | 41 / 107 / 2 | 70 / 80 | ① 末段显式 `**(A) the second image**`（`split_full`: `(B)→(A)`） | **19** | 17 / 2 | **+15** |
| | | | | ② 末段散文 `the second image (B)`（`split_last`: `(B)→(A)`） | **10** | 7 / 3 | **+4** |
| | | | | ③ 末段散文 `the third image (C)`（`gpt35`: `(C)→(B)`） | **2** | 1 / 1 | **+1** |
| *Jigsaw (val) 小计* | *150* | *71.3% 判 (B)* | *53.3% 判 (B)* | *总误抽 31/150（20.67%）* | **31** | — | **+20（55.33% → 68.67%）** |
| **Jigsaw (test)** | 150 | 41 / 107 / 2 | 74 / 76 | ① 末段显式 `**(A) the second image**`（`split_full`: `(B)→(A)`） | **21** | *隐藏* | *不可算* |
| | | | | ② 末段散文 `the second image (B)`（`split_last`: `(B)→(A)`） | **12** | *隐藏* | *不可算* |
| | | | | ③ 末段散文 `the third image (C)`（`gpt35`: `(C)→(B)`） | **2** | *隐藏* | *不可算* |
| *Jigsaw (test) 小计* | *150* | *71.3% 判 (B)* | *50.7% 判 (B)* | *总误抽 35/150（23.33%）* | **35** | — | — |
| **Visual Similarity (val)** | 135 | 44 / 85 / 6 | 66 / 69 | ② 末段散文 `the second image (B)`（`split_last`: `(B)→(A)`） | **22** | 17 / 5 | **+12** |
| | | | | ③ 末段散文 `the third image (C)`（`gpt35`: `(C)→(B)`） | **6** | 5 / 1 | **+1** |
| *Vis. Sim. (val) 小计* | *135* | *63.0% 判 (B)* | *51.1% 判 (B)* | *总误抽 28/135（20.74%）* | **28** | — | **+13（72.59% → 82.22%）** |
| **Visual Similarity (test)** | 136 | 29 / 104 / 3 | 62 / 74 | ② 末段散文 `the second image (B)`（`split_last`: `(B)→(A)`） | **32** | *隐藏* | *不可算* |
| | | | | ②′ 末段散文 `the second image (B)`（`gpt35`: `(B)→(A)`，`test_Visual_Similarity_93`） | **1** | *隐藏* | *不可算* |
| | | | | ③ 末段散文 `the third image (C)`（`gpt35`: `(C)→(B)`） | **3** | *隐藏* | *不可算* |
| *Vis. Sim. (test) 小计* | *136* | *76.5% 判 (B)* | *54.4% 判 (B)* | *总误抽 36/136（26.47%）* | **36** | — | — |

#### 表 2：不同严格程度口径下 GPT-4o 验证集（Table 4）得分与同系列模型对照

| 口径 | Jigsaw (val, N=150) | Visual Similarity (val, N=135) | 14 任务验证集宏平均 | 相对论文原值变化 |
| --- | ---: | ---: | ---: | ---: |
| 论文 Table 4 原值（`saved_outputs` 原样） | 55.33% (83/150) | 72.59% (98/135) | **60.04%** | — |
| **仅修第一层**：19 题显式 `**(A) the second image**` 粗体反判 | **65.33%** (98/150) | 72.59% (98/135) | **60.76%** | **+0.71 pp**（Jigsaw +10.00 pp） |
| **修全部 `split()` 反判**（Jigsaw 29 题 + Vis. Sim. 22 题） | **68.00%** (102/150) | **81.48%** (110/135) | **61.58%** | **+1.54 pp** |
| **修全部误抽**（再含 2 + 6 题越界 `(C)`） | **68.67%** (103/150) | **82.22%** (111/135) | **61.68%** | **+1.64 pp** |
| *对照：Table 4 中 GPT-4V(ision)* | *70.00%* | *78.52%* | *51.14%* | — |
| *对照：Table 4 中 GPT-4 Turbo* | *69.33%* | *80.74%* | *54.61%* | — |

#### 3.3 对“模型是否本身混淆了选项字母”的独立实证检验

针对第二层纯散文回答（模型写 `the second image (B)` 而未另附 `(A)` 行），可提出合理质疑：模型究竟是在用 `(A)/(B)/(C)` 给三张输入图像编号、实指“第二张图（即选项 `(A)`）”，还是真想选选项 `(B)`？公开验证集提供了三项独立印证：

1. **原句上下文直接给出 `(A)/(B)/(C)` 三图映射**：例如 `test_Visual_Similarity_93` 原文明确写到 *"the second image (B) is most similar to the first image (A) ... whereas the third image (C) features a gazebo"*，直接证实 `(A)`=第 1 图、`(B)`=第 2 图、`(C)`=第 3 图；在 Jigsaw 第一层 19 题中，模型先在推理段写 `the second image (B)`，紧接着在终答行将其正确映射为 `**(A) the second image**`。
2. **盲于文本的验证集真值二项检验**：如果模型实指“第二张图（选项 `(A)`）”，这些样本的真值应显著偏向 `(A)`；如果实指“第三张图（选项 `(B)`）”，则应偏向 `(B)`。实测结果（相对 50% 随机基线的精确双侧二项检验）：
   - Jigsaw 第一层 19 题（显式粗体 `**(A) the second image**`）：**17 / 19（89.47%）**真值为 `(A)`（$p = 7.29 \times 10^{-4}$）；
   - Jigsaw 第二层 10 题（纯散文 `the second image (B)`）：**7 / 10（70.00%）**真值为 `(A)`（$p = 0.344$）；
   - Visual Similarity 第二层 22 题（纯散文 `the second image (B)`）：**17 / 22（77.27%）**真值为 `(A)`（$p = 0.0169$）；
   - **三组全部 51 题 `split()` 反判合并**：**41 / 51（80.39%）**真值为 `(A)`（精确双侧 $p = 1.47 \times 10^{-5}$）。
3. **预测偏斜恢复对称**：原存档中 GPT-4o 在两任务四划分上的 `(B)` 占比高达 **71.3% / 71.3% / 63.0% / 76.5%**（明显偏离验证集近半真值分布 47.3% 与 52.6%）；修正误抽后立刻回落至 **53.3% / 50.7% / 51.1% / 54.4%**。

#### 3.4 跨模型对照：反向假阳性与未归一化 GPT-3.5 冗长返回

1. **反向（假阳性）对照——GPT-4 Turbo `IQ_Test`**：在 `eval/saved_outputs/GPT4Turbo/IQ_Test.json` 验证集中，同一空白分词缺陷覆写了 2 题带粗体与句号的终答 `**(C) picture C**.`：
   - `val_IQ_Test_10`（真值 `(B)`）：模型选 `**(C) picture C**.`，被正文 `options (A) and (B).` 捕获为 `(A)`（错→错）。
   - `val_IQ_Test_36`（真值 `(A)`）：模型选 `**(C) picture C**.`，被正文早先出现的 `(A)` 捕获为 **`(A)`**，将错误答案意外计对（**假阳性**）。这说明缺陷属于解析器本身的双边格式敏感问题，而非仅朝单一方向起作用。
2. **GPT-3.5 回退冗长字符串被严格相等拒判（全 19 模型）**：`analyze_answer` 直接返回 `match_multiple_choice` 字符串而未提取首部 `(X)`，导致 `evaluate.py#L51` 的 `==` 在 **8 个模型**上将 **33 条验证集**与 **29 条测试集**带合法选项前缀的预测全部判错，其中验证集 **15 条**首部选项与真值一致：
   - `Claude 3 OPUS`：12 条验证集（**5 条命中真值**：`Functional_Correspondence` 2 条 `"(C) Point C"`、`Relative_Reflectance` 2 条 `"(C) About the same"`、`Visual_Similarity` 1 条 `"(B) the third image"`）及 10 条测试集；
   - `MiniGPT-4-v2`：5 条验证集（**3 条命中真值**）及 4 条测试集；
   - `GPT-4 Turbo`：2 条验证集（**2 条命中真值**）及 1 条测试集；
   - `LLaVA-internLM2-7B`：8 条验证集（**2 条命中真值**）及 8 条测试集；
   - `GPT-4V`（1/1）、`Qwen-VL-Max`（1/1）、`LLaVA-v1.5-13B`（1/3）、`LLaVA-v1.5-13B-xtuner`（0/1）。

---

## 4. 如何复核

只需 Python 3 标准库，无需 GPU、模型权重或 API 密钥：

1. **离线最小单元测试**（不下载外部仓库，直接验证 `analyze_answer` 规则分支与严格相等的行为）：
   ```bash
   python3 submissions/blink-analyze-answer-inversion/evidence/verify_blink_extraction.py
   ```
2. **基于官方固定提交的全量复算**：
   ```bash
   git clone https://github.com/zeyofu/BLINK_Benchmark.git /tmp/BLINK_Benchmark
   git -C /tmp/BLINK_Benchmark checkout --detach 529b0ba055416dea5df79d594e7f62a910d8a308
   python3 submissions/blink-analyze-answer-inversion/evidence/verify_blink_extraction.py \
     --blink-repo /tmp/BLINK_Benchmark \
     --output-json /tmp/reproduced_blink_report.json
   ```
   比对输出的输入文件 SHA-256、Table 4 285 格复核、逐题 ID 清单与各项统计是否与 [`evidence/verification_report.json`](evidence/verification_report.json) 一致。

---

## 5. 证据边界、替代解释与未做事项

1. **已亲自核对的公开材料**：ECCV 2024 正式会议版 PDF（`ecva.net/.../03356.pdf` p. 11–12）、`arXiv:2404.12390v4` PDF 与 LaTeX 源码（`Tables/main_results.tex`、`Tables/val_results.tex`、`sections/4-exp.tex`、`sections/7-appendix.tex`）、`zeyofu/BLINK_Benchmark@529b0ba0` 的 `eval/test_benchmark.py` / `eval/evaluate.py` / `eval/multiple_choice.py` / `eval/val_answers.json` 及全部 19 模型 `eval/saved_outputs`、Hugging Face `BLINK-Benchmark/BLINK` 的三任务提示词字段，以及仓库全部 15 条 Issues 与提交历史。
2. **未做事项与不作过度推断**：
   - **测试集真值未公开**：BLINK 测试集标准答案托管于 EvalAI 未公开，因此仅报告测试集上确定性的误抽题数（Jigsaw 35/150 = 23.33%、Visual Similarity 36/136 = 26.47%），**不推算** Table 1 中 GPT-4o 测试集准确率的精确修正值。
   - **未重跑模型推理或 GPT-3.5**：未重新调用 `gpt-4o-2024-05-13` 或 `gpt-3.5-turbo` API，所有统计均严格基于作者公开发布的固定存档。
   - **不推翻论文核心定性结论**：即便在验证集上修正全部 59 题误抽，GPT-4o 的 14 任务验证集宏平均为 **61.68%**（原 60.04%），依然远低于人类水平（95.67%），论文关于“多模态大模型在核心视觉感知任务上仍大幅落后人类”的总体结论不受影响；受影响的主要是 **GPT-4o 在 Jigsaw 与 Visual Similarity 两项分任务上的绝对成绩、与 GPT-4V / GPT-4 Turbo 的相对排序，以及官方评测脚本用于后续模型评测时的抽取可靠性**。
3. **替代解释与公平语境**：
   - 对于第二层纯散文回答（`the second image (B)`），一种更严格的格式遵循口径可能认为：模型未按提示词格式直接输出 `(A)` 或 `(B)`、且在文中混用了图像编号 `(B)` 与选项字母 `(B)`，因此该失分应归责于模型自身输出歧义而非评测器。本文严格将第一层（19 验证 / 21 测试题显式写出 `**(A) the second image**`，完全不存在歧义）与第二层分列，读者可按各自口径独立取舍；同时 41/51（80.39%，$p = 1.47 \times 10^{-5}$）的真值偏向与 `test_Visual_Similarity_93` 原句表明，第二层在语义上同样压倒性地指向第二张图（`(A)`）。
   - 对于 GPT-4o 之外的 18 个模型，未逐一人工复核每条长文本的语义抽取质量，仅系统扫描了规则分支显式粗体/标点覆写及 GPT-3.5 冗长返回两类确定性模式；其他模型可能还存在 GPT-3.5 抽取本身的非确定性误差，不在本次主张范围内。
4. **希望解决的问题**：
   - 建议在 `eval/test_benchmark.py` 的 `analyze_answer` 中，在匹配选项前清理 Markdown 符号与外围标点（或使用带边界的正则解析末段显式选项行）、避免仅因正文出现单次 `(B)` 就跳过语义匹配，并对 `match_multiple_choice` 的返回值做首部合法选项归一化与范围校验（拦截越界 `(C)` 与冗长后缀）。
   - 请作者核实并说明是否以修正后的抽取脚本重新评估 `eval/saved_outputs/GPT4o`（含 EvalAI 隐藏测试集）并更新排行榜与勘误。

---

## 6. 附件清单与许可说明

| 相对路径 | 用途 | 来源 | 可公开范围与许可 |
| --- | --- | --- | --- |
| [`evidence/verify_blink_extraction.py`](evidence/verify_blink_extraction.py) | 独立复核脚本：离线单元测试 `analyze_answer` 规则分支与严格相等；全量校验输入 SHA-256、复算 Table 4 全部 285 格、逐题统计 GPT-4o 两任务误抽及全 19 模型冗长回退拒判 | 本次原创编写（仅使用 Python 3 标准库，内联复现 `analyze_answer` 规则分支） | 完全公开，不含隐私、密钥或第三方原始数据；原创代码按仓库 [MITNC-1.0（No Claude）](../../LICENSE) 许可提供 |
| [`evidence/verification_report.json`](evidence/verification_report.json) | 上述脚本在 `zeyofu/BLINK_Benchmark@529b0ba0` 上运行生成的结构化核查报告（含输入文件 SHA-256、各项统计计数与受影响题号 ID） | 由 `verify_blink_extraction.py` 本地运行产出 | 完全公开，不含模型原文摘录、受限测试集答案或个人信息；原创汇总数据按仓库 [CC BY 4.0](../../DATA-LICENSE.md) 许可提供 |

---

## 7. AI 参与、独立性与利益关系披露

- **AI 参与**：本次选题检索、论文与固定提交源码核对、全量存档统计、复现脚本编写与投稿正文起草均由 AI 助手（Antigravity / Gemini）完成；所有拟公开正文、附件与统计结果在提交前均交由操作者亲自核对确认。
- **独立性与共同依赖**：本核查直接基于论文作者公开发布的代码、论文表格与 `eval/saved_outputs` 存档开展确定性静态分析与复算（同源材料依赖），未进行独立模型推理复现，亦尚未经过第三方独立人工科学复核。
- **利益关系**：投稿人与论文作者、所属机构（University of Pennsylvania、University of Washington、Allen Institute for AI、UC Davis、Columbia University、Cornell University）及相关模型提供方无已知利益冲突。
- **第三方材料授权**：所引用的 `zeyofu/BLINK_Benchmark` 代码与数据链接沿用其原 Apache-2.0 许可，本投稿仅作必要说明性引用与链接，未打包转载第三方数据集或原始输出文件。
