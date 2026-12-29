# LEO (ICML 2024) · `ScanQAEvaluator.answer_match` 早退缺陷遮蔽 19.72% ScanQA 验证集严匹配答案（见 Table A.16 第 1、5 行）及 `refined_em` 去空格字符子串误判

## 1. 核查对象与范围

- **论文**：Jiangyong Huang, Silong Yong, Xiaojian Ma, Xiongkun Linghu, Puhao Li, Yan Wang, Qing Li, Song-Chun Zhu, Baoxiong Jia, Siyuan Huang. *An Embodied Generalist Agent in 3D World*（ICML 2024，[PMLR 235:20413–20451](https://proceedings.mlr.press/v235/huang24ae.html)，[PMLR PDF](https://raw.githubusercontent.com/mlresearch/v235/main/assets/huang24ae/huang24ae.pdf)；对应预印本 [arXiv:2311.12871v3](https://arxiv.org/abs/2311.12871v3)，2024-05-09）。
- **原文位置**：
  - 正文 **Sec. 4.1 & Table 4**（PMLR p. 6）：报告 LEO 在 ScanQA (val) 上 `EM@1 = 24.5 (47.6)`、在 SQA3D (test) 上 `EM@1 = 50.0 (52.4)`（括号内灰色数值为 refined exact-match；同口径亦见 Table 7 p. 7、Tables A.14–A.15 p. 29、Tables A.17–A.18 p. 31、Table A.20 p. 32）。
  - **Appendix H.1**（*3D Question Answering*，PMLR pp. 29–30）：给出两个独立函数 `strict_em(pred, gts)` 与 `refined_em(pred, gts)` 的 Python 定义（p. 30, L7–L25），并在 **Table A.16**（p. 30；arXiv v3 中为附录 Table 12）列出 13 条 ScanQA 验证集样例以论证 refined exact-match 协议的合理性。
- **官方代码（固定提交 `567f2d80`）**：[`embodied-generalist/embodied-generalist`](https://github.com/embodied-generalist/embodied-generalist/tree/567f2d809cf8b21289d7fb9d3b616ae9c405cba3)
  - [`evaluator/scanqa_eval.py#L41-L71`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/evaluator/scanqa_eval.py#L41-L71)（`ScanQAEvaluator.answer_match` 与 `batch_metrics`）
  - [`evaluator/sqa3d_eval.py#L36-L61`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/evaluator/sqa3d_eval.py#L36-L61)（`SQA3DEvaluator` 继承 `ScanQAEvaluator.answer_match`）
  - [`data/data_utils.py#L319-L376`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/data/data_utils.py#L319-L376)（`clean_answer`）
  - [`data/datasets.py#L733-L751`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/data/datasets.py#L733-L751)、[`#L825`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/data/datasets.py#L825)、[`#L855-L883`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/data/datasets.py#L855-L883)、[`#L1019-L1039`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/data/datasets.py#L1019-L1039)
  - [`trainer/leo_trainer.py#L220-L238`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/trainer/leo_trainer.py#L220-L238)（以 `target_metric = em_refined` 参与 `is_best` 检查点选择）
- **官方标注数据包**：[`huangjy-pku/LEO_data/annotations.zip`](https://huggingface.co/datasets/huangjy-pku/LEO_data/blob/main/annotations.zip) 中的：
  - `annotations/instruction/scanqa/ScanQA_v1.0_val.json`（N = 4,675，SHA-256 `6bc2788694e80b2ad24caeb699dfd624836c2d5ce83f7536780df7dc31e56ed8`）
  - `annotations/instruction/sqa3d/v1_balanced_sqa_annotations_test_scannetv2.json`（N = 3,519，SHA-256 `3688605d401be1236aa6f837ac519862a0712ff775f40fac8541922f01b1a101`）
  - `annotations/instruction/3rscanqa/3rscan_qa_val.json`（N = 5,835，SHA-256 `f4400f322201d11271359f75ad05c3289a7bf75bdd9d1685d4f4f8be795f7611`）
- **明确排除范围**：本核查**仅涉及 3D QA 评测逻辑（`ScanQAEvaluator.answer_match`、`em` 与 `em_refined`）**，不涉及 Scan2Cap 字幕评测、CIDEr/BLEU/METEOR/ROUGE 指标、CLIPort 操作或 Habitat ObjNav 导航实验，亦未重跑 LEO 模型推理。

---

## 2. 核心主张（可检验、可推翻）

在 LEO（ICML 2024，PMLR 235:20413–20451 / `arXiv:2311.12871v3`）及其公开评测代码（`embodied-generalist/embodied-generalist@567f2d80`）中，3D 问答精确匹配（`EM@1`）与改进精确匹配（`refined EM@1`）存在两项可直接复现的评测实现问题：

1. **论文定义与代码实现不一致（早退遮蔽缺陷）**：Appendix H.1（p. 30）将 `strict_em` 与 `refined_em` 定义为两个独立循环，但官方 [`evaluator/scanqa_eval.py#L41-L50`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/evaluator/scanqa_eval.py#L41-L50) 将二者合并为单个 `for gt in gts:` 循环，在命中去空格子串分支时立即 `return 0, 1`，不再检查后续参考答案是否精确相等。在官方 `ScanQA_v1.0_val.json`（N = 4,675）上，该缺陷导致 **922 / 4,675 道题（19.72%）** 至少存在一个精确参考答案被靠前参考答案遮蔽（即使模型逐字输出该参考答案也会被判 `em = 0`），且**论文自身 Table A.16（p. 30）第 1 行和第 5 行直接留下了该早退缺陷的痕迹**。此外，至少 7 个下游 3D-LLM 公开仓库原样复用了该缺陷函数。
2. **`refined_em` 去空格字符级子串匹配的严重假阳性与零信息高分**：`''.join(pred.split()) in ''.join(gt.split())` 与反向判断未做非空校验与词边界约束，且 `em_refined` 被设为验证期 `target_metric` 参与最优检查点挑选（`scanqa_eval.py#L70`、`sqa3d_eval.py#L60`、`leo_trainer.py#L224-L234`）。在三个官方验证/测试集上，空字符串 `""` 均获得 **100.00%** `em_refined`，不看场景和问题的单字母常量 `"e"` 在 ScanQA (val) / SQA3D (test) / 3RScanQA (val) 上分别达到 **83.53% / 54.48% / 63.53%**（均高于论文 Table 4 与 Table 7 报告的 LEO 成绩 `47.6% / 52.4% / 57.4%`）；同时对正常英文词也会产生跨词与词内误判（例如 `"red"` 命中 `"grey colored"` 等 40 题，`"no"` 借去空格跨词命中 `"four brown office chairs"` 等 142 题，数字转词后 `"7"` 命中 `"17"`、`"6"` 命中 `"16"`，以及 `"not " + gt[0]` 100.00% 命中）。

**可推翻条件**：如果作者提供 Table 4 及 Table A.16 生成时所用原始预测日志与评测脚本，证实 Table 4 的 ScanQA 严匹配分值并非由 `ScanQAEvaluator.answer_match` 计算（而是先独立检查 `pred in gts`），则第 1 项关于论文已报告数值的推断应予修正（但公开仓库 `567f2d80` 及下游仓库代码中的早退缺陷仍客观存在）。

---

## 3. 详细观察与可复核证据

### 3.1 发现一：`answer_match` 早退缺陷导致多参考答案严匹配（Strict EM）被遮蔽

#### (a) 论文 Appendix H.1 代码与官方仓库代码逐行对比

在论文 Appendix H.1（PMLR p. 30, L7–L25）中，`strict_em` 与 `refined_em` 为两个独立函数——只要 `gts` 中**任意**一条与 `pred` 相等，`strict_em` 即返回 `True`（与 ScanQA 官方 [`ATR-DBI/ScanQA@0a9f162/scripts/score.py#L67-L70`](https://github.com/ATR-DBI/ScanQA/blob/0a9f162112c80b439903062a4097d63015a70cad/scripts/score.py#L67-L70) 的 `if answer in ref_answers:` 一致）：

```python
# 论文 Appendix H.1 (PMLR p. 30, L7-L11)
def strict_em(pred, gts):
    for gt in gts:
        if pred == gt:
            # case 1
            return True
```

然而，官方仓库 [`evaluator/scanqa_eval.py#L41-L50`](https://github.com/embodied-generalist/embodied-generalist/blob/567f2d809cf8b21289d7fb9d3b616ae9c405cba3/evaluator/scanqa_eval.py#L41-L50) 将二者合并到同一个循环中：

```python
# embodied-generalist/embodied-generalist@567f2d80, evaluator/scanqa_eval.py L41-L50
def answer_match(self, pred, gts):
    # return EM and refined EM
    for gt in gts:
        if pred == gt:
            return 1, 1
        elif ''.join(pred.split()) in ''.join(gt.split()):
            return 0, 1
        elif ''.join(gt.split()) in ''.join(pred.split()):
            return 0, 1
    return 0, 0
```

当 `gts` 中存在多条参考答案，且某条精确匹配的参考答案 `gts[j]`（`pred == gts[j]`）排在另一条与之构成去空格子串/超串关系的参考答案 `gts[i]`（`i < j`）之后时，循环在处理 `gts[i]` 时就会命中 `elif` 并立即 `return 0, 1`，**永远不会遍历到 `gts[j]`**，导致严匹配 `em` 被错误记为 `0`。

#### (b) 论文自身 Table A.16（p. 30）中的直接印证

论文 Table A.16 列出了 13 条 ScanQA 验证集样例，用于展示“在 Strict EM 下被判错（✗），仅在 Refined EM 下判对（✓）”的案例。用官方 `annotations.zip` 中的 `ScanQA_v1.0_val.json` 逐条核对全部 13 行（见 [`evidence/verification_report.json`](evidence/verification_report.json) `table_a16_audit`），发现：

| Table A.16 行号 | `ScanQA_v1.0_val.json` 题目 ID | 官方完整 `answers`（原序） | 论文表格所示 GT / Pred | 论文标注 Strict EM / Refined EM | 按 Appendix H.1 `strict_em` | 按官方 `answer_match` |
| --- | --- | --- | --- | --- | --- | --- |
| **第 1 行** | `val-scene0011-0` | `['dark brown', 'brown']` | `dark brown` / `brown` | ✗ / ✓ (case 2) | **1（精确命中 `answers[1]`）** | **`(0, 1)`（在 `answers[0]` 早退）** |
| **第 5 行** | `val-scene0025-30` | `['it looks black', 'black']` | `it looks black` / `black` | ✗ / ✓ (case 2) | **1（精确命中 `answers[1]`）** | **`(0, 1)`（在 `answers[0]` 早退）** |
| 第 2 行（附注） | `val-scene0011-13` | `['brown rectangular kitchen cabinets', 'brown kitchen cabinets']` | `kitchen cabinets` / `brown rectangular kitchen cabinets` | ✗ / ✓ (case 2) | `answers` 中不含 `'kitchen cabinets'`，而论文 Pred 恰好是 `answers[0]` | 表格中 GT 与 Pred 列疑似对调（对调后方符合 case 2） |

其中第 1 行（`val-scene0011-0`，同时是 `ScanQA_v1.0_val.json` 的第 1 条样本）与第 5 行（`val-scene0025-30`）的预测词 `'brown'` 和 `'black'` **本身就是该题标注列表的精确参考答案 `answers[1]`**。按论文自己印出的 `strict_em` 与 ScanQA 官方定义，这两条本应记为 `Strict EM = ✓`；只有在运行 `ScanQAEvaluator.answer_match`（或仅与首条答案 `answers[0]` 比较）时，才会出现 `Strict EM = ✗` 且 `Refined EM = ✓ (case 2)` 的结果。

#### (c) 官方数据集上的全量定量统计（区分受影响与不受影响的基准）

运行 [`evidence/verify_leo_answer_match.py`](evidence/verify_leo_answer_match.py) 对官方 `annotations.zip` 全部三个 QA 验证/测试集进行全量核查（结果存盘于 [`evidence/verification_report.json`](evidence/verification_report.json)）：

| 数据集（官方 `annotations.zip`） | 题目总数 N | 含 ≥2 条不同答案的题目数 | 存在被遮蔽精确 GT 的题目数 | 占多答案题比例 | 遮蔽路径（case 2 / case 3） | Oracle（最短 GT）Strict EM 跌幅 | Oracle（末条 GT）Strict EM 跌幅 | Oracle（均匀选唯一 GT）Strict EM 跌幅 |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| **ScanQA (val)**（经 `clean_answer`） | 4,675 | 3,936 (84.19%) | **922 (19.72%)** | **23.42%** | 494 / 428（共 922 / 8,621 条唯一 GT，10.69%） | 100.00% → 89.56% (**−10.44 pp**) | 100.00% → 80.36% (**−19.64 pp**) | 100.00% → 90.15% (**−9.85 pp**) |
| **ScanQA (val)**（未经 `clean_answer` 原串） | 4,675 | 3,936 (84.19%) | **922 (19.72%)** | **23.42%** | 494 / 428（与清洗后一致） | 100.00% → 89.56% (**−10.44 pp**) | 100.00% → 80.36% (**−19.64 pp**) | 100.00% → 90.15% (**−9.85 pp**) |
| **3RScanQA (val)**（经 `clean_answer`） | 5,835 | 133 (2.28%) | **0 (0.00%)** | 0.00% | 0 / 0 | 0.00 pp | 0.00 pp | 0.00 pp |
| **SQA3D (test)**（经 `clean_answer`） | 3,519 | 0 (0.00%，每题仅 1 条 GT) | **0 (0.00%)** | — | 0 / 0 | 0.00 pp | 0.00 pp | 0.00 pp |

**影响边界**：早退遮蔽缺陷**只影响多参考答案的 ScanQA (val)**（19.72% 题目受影响），**不影响** SQA3D (test)（每题仅 1 个参考答案）和 3RScanQA (val)（133 条多答案题中无子串前后包含关系）。

#### (d) 下游 3D-LLM 仓库的复用与独立修复对照

经 GitHub 公开代码检索与固定提交核对，至少 **7 个后续 3D-LLM / 具身问答公开代码库**原样继承了 `ScanQAEvaluator.answer_match` 的同一早退逻辑：
- [`SceneCOT/scenecot@1e7f24a/evaluator/scanqa_eval.py#L41-L50`](https://github.com/SceneCOT/scenecot/blob/1e7f24a32d7d3ecfe4dec8adc0ddb85bc6ad5b43/evaluator/scanqa_eval.py#L41-L50)
- [`insait-institute/GaussianVLM@052848f/evaluator/scanqa_eval.py#L41-L50`](https://github.com/insait-institute/GaussianVLM/blob/052848fb17e3aec2129accd035be912f44053a10/evaluator/scanqa_eval.py#L41-L50)
- [`3D-RFT/3D-RFT-Reasoning@800c283/evaluator/scanqa_eval.py#L32-L41`](https://github.com/3D-RFT/3D-RFT-Reasoning/blob/800c283515d2f0b9ec7c1941ef50e0bc69b97dbe/evaluator/scanqa_eval.py#L32-L41)
- [`zhangyuejoslin/Spartun3D@7a0058d/evaluator/scanqa_eval.py#L41-L50`](https://github.com/zhangyuejoslin/Spartun3D/blob/7a0058d008dca8162bc875cc5bed8fd09459122d/evaluator/scanqa_eval.py#L41-L50)
- [`RuipingL/Situat3DChange@54c18d2/SCReasoner/evaluator/scanqa_eval.py#L41-L50`](https://github.com/RuipingL/Situat3DChange/blob/54c18d21a903c017eacfe784774e675ced318357/SCReasoner/evaluator/scanqa_eval.py#L41-L50)
- [`xiaoqian-UQ/CARE-3D@1243c4e/evaluator/scanqa_eval.py#L41-L50`](https://github.com/xiaoqian-UQ/CARE-3D/blob/1243c4e133e46b4c0a1981d92cc534d28eb64ab2/evaluator/scanqa_eval.py#L41-L50)
- [`rbler1234/MMScan@feea2f8/models/LEO/evaluator/scanqa_eval.py#L40-L49`](https://github.com/rbler1234/MMScan/blob/feea2f8cad4f59c5d10308a7d31d7c9cbb967865/models/LEO/evaluator/scanqa_eval.py#L40-L49)

作为对比，同一研究团队后续工作 [`MSR3D/MSR3D@c602400/evaluator/utils.py#L81-L95`](https://github.com/MSR3D/MSR3D/blob/c602400561c19ff59f09948d921d0c5b4a1cac54/evaluator/utils.py#L81-L95) 将 `answer_match` 与 `answer_match_strict` 拆回独立函数，[`VITA-Group/VLM-3R@206afd0/llava/eval/scanqa_evaluator.py#L114-L121`](https://github.com/VITA-Group/VLM-3R/blob/206afd0ece4369457fb3c5c7781a6735fd2bbe8c/llava/eval/scanqa_evaluator.py#L114-L121) 则在子串循环前加上 `if pred in gts: return 1, 1`。这些下游修复印证了 LEO 原始 `answer_match` 中的早退行为属于实现缺陷而非有意设计。

---

### 3.2 发现二：`refined_em` 去空格字符级子串匹配的假阳性与退化基线

`ScanQAEvaluator`（`scanqa_eval.py#L70`）与 `SQA3DEvaluator`（`sqa3d_eval.py#L60`）均将 `em_refined` 设为 `target_metric`，在 `trainer/leo_trainer.py#L224-L234` 中参与 `overall_avg_metrics` 计算以决定最优验证检查点（`is_best`）。由于 `refined_em` 执行 `''.join(pred.split()) in ''.join(gt.split())`（及反向）时**不检查空串、不检查词边界、且拼接相邻单词消除了空格分隔**，在三个官方数据集上存在以下可复现的失效模式：

1. **空串与单字母盲答基线即可超过论文报告的 LEO 指标**：

| 场景与问题无关的常量预测 `pred` | ScanQA (val) `em_refined` (N=4,675) | SQA3D (test) `em_refined` (N=3,519) | 3RScanQA (val) `em_refined` (N=5,835) |
| --- | ---: | ---: | ---: |
| `""`（空字符串） | **100.00%** (4,675/4,675) | **100.00%** (3,519/3,519) | **100.00%** (5,835/5,835) |
| `"e"`（单字母） | **83.53%** (3,905/4,675) | **54.48%** (1,917/3,519) | **63.53%** (3,707/5,835) |
| `"r"` / `"t"` / `"a"` / `"o"` | 78.61% / 75.98% / 75.40% / 74.72% | 32.79% / 38.19% / 23.98% / 43.00% | 38.78% / 37.40% / 38.30% / 42.11% |
| `"not " + gt[0]`（显式否定原答案） | **100.00%** | **100.00%** | **100.00%** |
| *对照：论文 Table 4 / Table 7 报告的 LEO `refined EM@1`* | *47.6%* | *52.4%* | *57.4%（w/o Act）* |

2. **正常英文短词的词内与跨词子串误判（非对抗性输入）**：
   - **颜色词误判**：在 ScanQA (val) 上，预测 `"red"` 在 **40 题**不包含独立词 `"red"` 的样本上获得 `em_refined = 1`，包括真值为 `['grey colored', 'white']`、`['dark blue', 'black colored couch']`、`['white rectangle', 'white colored trash can']` 的颜色题（因 `"colored"` 包含子串 `"red"`）；在 SQA3D (test) 上命中 `['cluttered']`、`['checkered']`（2 题）。
   - **去空格引发跨词拼接误判**：在 ScanQA (val) 上，预测 `"no"` 在 **142 题**不包含独立词 `"no"` 的样本上获得 `em_refined = 1`，原因包括 `''.join("four brown office chairs".split())` 拼接出 `"fourbrow[no]fficechairs"`；同理 `"ten"` 跨词命中 `"at end of table"`（`"a[ten]doftable"`，23 题），`"art"` 跨词命中 `"rectangular table"`（`"rectangul[art]able"`，96 题）。
   - **数字与介词互撞**：`clean_answer` 将 `1` 转为 `"one"`（`data_utils.py#L345`），导致预测 `"1"` 在 SQA3D (test) 上命中 `['on']`（`case 3`：`"on" in "one"`）与 `['telephone']`（共 17 题非独立词误判），在 ScanQA (val) 上误判 40 题；同时 `"in"`、`"on"` 在 ScanQA (val) 上的非独立词误判分别达 951 题（20.34%）与 425 题（9.09%），在 SQA3D (test) 上分别达 213 题（6.05%）与 212 题（6.02%）。
   - **数字转英文词后的计数错配**：因 `clean_answer`（`data_utils.py#L343-L365`）将 `0–20` 转为英文单词，计数错答 `"7"`（`seven`）与真值 `"17"`（`seventeen`）构成子串匹配（ScanQA val `val-scene0030-32`：*"How many shelfs are on the book shelf?"*，清洗后 GT `['three', 'seventeen']`）；同理在 3RScanQA (val) 中，错答 `"6"`（`six`）命中真值 `"16"`（`sixteen`，2 题，场景 `bf9a3da4-45a5-2e80-8082-be634b241693`）。

---

## 4. 如何复核

只需 Python 3 标准库（无第三方依赖）：

1. **离线单元测试复现**（无需下载数据集，验证早退遮蔽逻辑与典型假阳性）：
   ```bash
   python3 submissions/leo-scanqa-answer-match/evidence/verify_leo_answer_match.py
   ```
2. **完整官方数据集复现**：从 Hugging Face 下载作者公开的 [`huangjy-pku/LEO_data/annotations.zip`](https://huggingface.co/datasets/huangjy-pku/LEO_data/blob/main/annotations.zip) 后运行：
   ```bash
   python3 submissions/leo-scanqa-answer-match/evidence/verify_leo_answer_match.py \
     --annotations-zip /path/to/annotations.zip \
     --output-json /tmp/reproduced_report.json
   ```
   比对脚本输出的 SHA-256 校验值与全部统计数据是否与 [`evidence/verification_report.json`](evidence/verification_report.json) 一致。

---

## 5. 证据边界、替代解释与未做实验

1. **已核对材料**：ICML 2024 PMLR 正式版 PDF（pp. 1–35，重点核对 Table 4、Table 7、Appendix H.1 及 Table A.16）、arXiv:2311.12871v3 LaTeX 源码、`embodied-generalist/embodied-generalist@567f2d80` 全部评测与数据加载代码、官方 `annotations.zip` 中的 ScanQA val / SQA3D test / 3RScanQA val 标注文件，以及 9 个下游 3D-LLM 仓库的固定提交代码；同时核查了 `embodied-generalist/embodied-generalist` 全部 Issues（无 PR）及 `paper-broadside` 登记库与全部已有 PR（#1–#17），未发现重复记录。
2. **未做实验与不作过度推断**：
   - 本次**未下载 LEO 权重并重跑 Vicuna-7B 推理**，因此无法直接给出 LEO 在 ScanQA (val) 上修复早退缺陷后的精确 Strict `EM@1` 数值，也无法定量测算 LEO 实际生成文本触发 `refined_em` 非词边界假阳性的真实比例。
   - 方向性上需客观区分：发现一（早退缺陷）只可能**低估**（不会高估）LEO 自身在 ScanQA (val) 上的 Strict `EM@1`（使 Table 4 中的 `24.5` 偏低，并人为拉大 `24.5` 与 `47.6` 之间的差距，使其看上去比实际更需要 `refined_em`）；发现二（`refined_em` 假阳性）则可能**高估**所有使用该协议的模型（包括 LEO 及下游复用仓库）的 `refined EM@1`，并在验证选模阶段产生不理想信号。
   - **不能据此断言** Table 4 中 LEO 相对各基线（ScanQA、3D-VisTA、3D-LLM）的胜负排名发生翻转，亦不涉及 CIDEr / BLEU-4 / METEOR / ROUGE 或具身操作/导航指标。
3. **替代解释与公平语境**：
   - 对于 Table A.16 第 1、5 行：除运行了带早退缺陷的 `answer_match` 外，另一种可能是作者制作 Table A.16 示意表时仅展示了每题的首条参考答案 `answers[0]` 并按单条参考答案手工勾选 `Strict EM`。但官方仓库 `evaluator/scanqa_eval.py#L41-L50` 的早退代码会**自动且精确地**在全量 `answers` 列表上产出完全相同的 `(0, 1)` 与 `case 2` 结果，因此需要作者说明 Table 4 报告的 `24.5` 是否由该代码产出。
   - 对于 `refined_em` 的局限性：作者本人在论文 Appendix H.1（PMLR p. 30）已坦承 *"Despite the improvements, we speculate such a simple refinement is still insufficient for a sound evaluation metric considering the flexibility of human language."*，且在推理配置中设置了 `min_new_tokens = 1`（Table A.11，p. 28），因此真实模型正常解码不会输出空字符串 `""`（但仍可能输出极短词、单字符或经 `clean_answer` 去除标点后变空的文本，以及遭遇 `"red"`/`"no"`/`"in"`/`"on"`/数字词/否定词假阳性）。
4. **希望解决的问题**：
   - 确认论文 Table 4（及 Tables 7、A.14、A.15、A.17、A.18、A.20）中的 ScanQA Strict `EM@1` 是否由带早退缺陷的 `ScanQAEvaluator.answer_match` 计算；若是，建议修复 `evaluator/scanqa_eval.py#L41-L50`（先判定 `if pred in gts: return 1, 1`）并补充修正后的 ScanQA Strict `EM@1` 及 Table A.16 勘误。
   - 提醒下游复用 `ScanQAEvaluator.answer_match` 的 3D-LLM 评测仓库修复早退缺陷，并在使用 `refined_em` 时至少增加非空与词边界约束。

---

## 6. 附件清单与许可说明

| 相对路径 | 用途 | 来源 | 许可与可公开范围 |
| --- | --- | --- | --- |
| [`evidence/verify_leo_answer_match.py`](evidence/verify_leo_answer_match.py) | 独立复现脚本：验证 `answer_match` 与 Appendix H.1 `strict_em` 的差异、核查 Table A.16 全 13 行、统计三个官方数据集上的遮蔽率与 `refined_em` 假阳性 | 本次原创编写（仅内联摘录被核查的 `clean_answer` 与 `answer_match` 必要函数逻辑供复核） | MIT；不含第三方完整数据集、个人信息或密钥 |
| [`evidence/verification_report.json`](evidence/verification_report.json) | 上述脚本在官方 `huangjy-pku/LEO_data/annotations.zip` 上运行生成的完整结构化核查报告（含输入文件 SHA-256 与各项统计/代表样本 ID） | 由 `verify_leo_answer_match.py` 运行产出 | CC BY 4.0；仅含统计汇总与少量用于核查的公开样例摘录，未打包原始数据集 |

---

## 7. AI 参与、独立性与利益关系披露

- **AI 参与**：本次论文与代码检索、PMLR/arXiv/GitHub 源码比对、复现脚本编写、官方标注集统计与正文起草由 AI 助手（Antigravity / Gemini）辅助完成，最终公开内容、附件清单与提交动作均经操作者人工核对确认。
- **独立性与共同依赖**：本核查直接基于论文作者公开发布的代码与数据集（同源材料静态分析与确定性脚本复现），未进行独立模型训练或推理复现；7 个下游仓库的问题与 LEO 共享同一上游代码依赖（`ScanQAEvaluator.answer_match`）。
- **利益关系**：投稿人与论文作者、所属机构（BIGAI、北京大学、清华大学）及相关后续工作无任何利益冲突。
