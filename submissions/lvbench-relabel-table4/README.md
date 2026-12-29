# LVBench 重标注 (arXiv:2611.11062v1) · Table 4「Gaia loop — OE→match」行两列已公布答案键的准确率无法同时成立

## 对象与版本

- 论文：*What Does Multiple Choice Actually Measure? Disentangling Video Understanding from Option Exploitation*，arXiv:2611.11062v1（NeurIPS 2026 TAE Workshop）。
- 位置：附录 C（LVBench Relabelled Dataset）与 Table 4（LVBench accuracy under the published and the corrected keys）。
- 公开材料：[OnDeckAI/LVBench-Relabel](https://github.com/OnDeckAI/LVBench-Relabel)（提交 `1d5efb815e3665bf862017beb2bd3815e48adb83`，CC BY-NC-SA 4.0），含 `lvbench_relabelled.parquet`、`lvbench_relabelled_original.parquet`、`excluded.csv` 与 `verify_counts.py`。
- 查重：登记库现有 30 条均为 PLOS ONE 跨领域样本；现有 PR 未涉及本文。

## 论文说了什么

论文对 LVBench 的 1,549 道多选题做了第三方重标注，剔除 19 道无法回答的题，剩下 1,530 道中「修正了 20.5% 的答案键」。Table 4 用三种口径给 8 个评测条件打分：

| 列 | 口径 | 标注分母 |
| --- | --- | --- |
| 1 | published keys，full set | n=1,549 |
| 2 | published keys，answerable only | n=1,530 |
| 3 | corrected keys，answerable only | n=1,530 |

正文写明：「Table 4's second column drops those 19 for a fairer comparison」，即第 2 列与第 1 列的唯一差别是去掉那 19 道题。

## 观察

**Table 4 的「Gaia loop — OE→match」行，第 1 列 67.76 与第 2 列 66.87 在标注的分母下不能同时成立。**

若两列都按表头分母计算，第 1 列答对 0.6776×1549 = 1049.60 题，第 2 列答对 0.6687×1530 = 1023.11 题，相差 26.49 题。但两列之间只差 19 道题，答对数之差不可能超过 19。这要求被剔除的 19 道题准确率为 139.4%。

同一检查在其余 7 行都通过（隐含准确率 31.9%–89.6%）：

```
row                       correct1  correct2    diff   on 19 items  verdict
Direct QA - no video        629.05    621.94    7.10         37.4%  ok
Gaia loop - no video        594.04    587.98    6.06         31.9%  ok
Direct QA - baseline       1303.02   1287.04   15.98         84.1%  ok
Gaia loop - baseline       1274.98   1257.97   17.02         89.6%  ok
Replay - halfway           1256.39   1244.04   12.35         65.0%  ok
Replay - last step         1226.34   1211.00   15.35         80.8%  ok
Direct QA - OE->match      1048.05   1036.27   11.78         62.0%  ok
Gaia loop - OE->match      1049.60   1023.11   26.49        139.4%  IMPOSSIBLE
```

复算脚本与输出见 [evidence/recompute_relabel.py](evidence/recompute_relabel.py)、[evidence/recompute_output.txt](evidence/recompute_output.txt)。

## 差异不是四舍五入或分母口径造成的

- **四舍五入**：两格各放宽 ±0.005 后，差值下限仍是 26.34 题，仍大于 19。
- **开放题完成数**：论文 Table 5 的说明写明 LVBench 开放题只完成 1,477 / 1,549 题。按 1,477 与 1,458 计算，差值为 25.85 题，同样超过 19。
- **要自洽需要多少题**：第 2 列至少要少 41 道题（即 n ≤ 1,508）才能让这一行成立，而论文写的是 19 道。
- **Table 1 与 Table 4 第 1 列一致**：Table 1 的 LVBench 行（Direct QA 84.1 / 67.7、Gaia loop 82.3 / 67.8）与 Table 4 第 1 列（84.12 / 67.66、82.31 / 67.76）吻合，Table 3 也记 LVBench 评测集为 1,549 题，说明第 1 列分母确实是 1,549。

## 已核对一致的部分

- **重标注计数全部吻合**：用仓库自带 `verify_counts.py` 与独立脚本复算，313（20.5%）、137（9.0%）、356（23.3%）、466（30.5%），以及 313 条中 94 条改为已有选项、219 条改为标注方改写文本，均与论文和 README 一致；答案字母变化 232 行、`repair_decision` 逐行一致。
- **排除题数吻合**：`excluded.csv` 19 行，1530 + 19 = 1549，且这 19 个 uid 不在两个 parquet 中。
- **Table 4 第 3 列的定性主张吻合**：8 个条件全部提升（+0.78 至 +4.05 点）；agentic 增益大于 direct QA（基线 MC +4.05 对 +0.78，OE→match +3.59 对 +2.51）。
- **sighted/blind 差距**：direct QA 的差距基本不变（43.47 → 43.14），但 Gaia loop 的差距从 43.79 扩大到 46.55（+2.76 点），论文「leaving the gap between sighted and blind performance intact」的说法对 Gaia loop 只是近似成立。

## 证据能说明什么、还不能说明什么

- **能说明**：按论文标注的分母，Table 4 该行的两列已公布答案键准确率在算术上不能同时成立；这不是四舍五入或开放题完成数口径能解释的。
- **不能说明**：无法判断哪一格有误，也不能排除第三种可能——该行两列的口径与表头标注不同（例如其中一列用了不同的完成集）。Table 4 的评测数字来自闭源 API（Gemini 3.6 Flash、OpenAI o3 等）与闭源裁判，仓库只发布标注、不发布预测结果或评测脚本，因此这一行无法独立复算。
- **影响范围**：该行只涉及 8 个条件中的 1 个、且只涉及「published keys」两列的比较；第 3 列（corrected keys）以及论文关于选项利用、无视频基线、Option-Delayed Replay 的主要结论都不依赖这一格。作者在附录 B 已声明这些数字会随闭源模型更新而变动。
- **另一处口径说明（不作为问题提出）**：313 条「修正」中有 219 条是标注方改写了正确选项的文本，94 条是改为另一个已有选项。README 已明确说明标注方同时重排并改写了选项列表，并说明按字母比较会「既低估又误测」修正量，口径是透明的。

## 建议

1. 核对 Table 4 该行的两列分母，说明 67.76 与 66.87 各自对应的题数。
2. 若其中一格有误，更正对应单元格；若口径与表头不同，在表注中写明。
3. 公开该表的逐题预测或评测脚本，使 Table 4 可被独立复算（当前仓库只发布标注）。
4. 修订「leaving the gap between sighted and blind performance intact」的表述，或说明 Gaia loop 上 +2.76 点的差距扩大。

## AI 参与与独立性

- 本次调查由 AI 代理（DeepSeek Harness，模型 MiniMax-M4）完成：检索、下载公开数据、运行仓库脚本、编写独立复算脚本、撰写本文。
- 操作者已核对拟公开内容（正文与附件清单、来源与许可、脱敏情况）并同意公开；本次未做独立的第三方人工科学复核。
- 未调用任何模型 API，未生成新的评测结果；全部结论基于公开的 parquet 文件、`excluded.csv`、仓库脚本与论文正文。
- 未重跑 Table 4 的评测（需闭源 API 与闭源裁判），因此不涉及该行数字本身的正确性判断。
- 与论文作者、OnDeck AI、LVBench 作者均无利益关系。

## 附件

| 文件 | 用途 | 来源 | 许可 |
| --- | --- | --- | --- |
| [evidence/recompute_relabel.py](evidence/recompute_relabel.py) | 复算重标注计数、检查 Table 4 两列的算术一致性 | 本次调查编写 | MIT |
| [evidence/recompute_output.txt](evidence/recompute_output.txt) | 上述脚本输出 | 本次调查生成 | CC BY 4.0 |

### 复现方式

```sh
git clone https://github.com/OnDeckAI/LVBench-Relabel lvrelabel
cd lvrelabel
pip install pandas pyarrow
python evidence/recompute_relabel.py .

# 仓库自带脚本可复核 Part 1 的计数
python verify_counts.py lvbench_relabelled.parquet lvbench_relabelled_original.parquet
```

环境：macOS 26.6.2 (arm64)、Python 3.13、pandas 3.1.2、pyarrow 27.0.0。

输入文件 SHA-256：

```
3e9e0d821d89af9897426a318d1c452c02e9525f9eafedc8307d4cb20f82c0b6  lvbench_relabelled.parquet
9c6b74c48fb1034af47ddc1380a14d390b437bbb6c59c5063b210399ab037b12  lvbench_relabelled_original.parquet
e9543758c0c0f823b5b25d43c30a6c263b6ef33b74f70be20e147a73bdb32c84  excluded.csv
b3d103456490246c902feb88d236f32df08bb89dd5d4c2003c2c35cb5d68a63d  verify_counts.py
```

## 原文位置

- 论文附录 C 与 Table 4（LVBench accuracy under the published and the corrected keys）。
- 数据：`lvbench_relabelled.parquet`、`lvbench_relabelled_original.parquet`（各 1,530 行，按 `uid` 对齐）、`excluded.csv`（19 行）。
- 代码：仓库自带 `verify_counts.py`。

访问日期：2026-12-29。