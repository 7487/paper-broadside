# MathVista 表 2 的五组纯文本评测都把两道示例题计入了准确率

在 MathVista 的五组纯文本（`Q only`）2-shot 评测中，**同一条提示先给出一道题的解法，随后又要求模型回答这道题**。两道示例题（PID 799、681）都在每组 1,000 题的计分清单中。以 GPT-4 思维链为例，两题均得分。保留其余判分，只去掉这两题，准确率从 29.20% 变为 29.06%。

## 论文报告了什么

Lu 等人的 [MathVista: Evaluating Mathematical Reasoning of Foundation Models in Visual Contexts](https://proceedings.iclr.cc/paper_files/paper/2024/file/663bce02a0050c4a11f1eb8a7f1429d3-Paper-Conference.pdf#page=6) 在 `testmini` 上报告了三组纯文本思维链（CoT）和两组纯文本程序推理（PoT）的 2-shot 结果。见 ICLR 2024 正式版第 6 页表 2 和第 6–7 页 §3.2–3.3。[arXiv:2310.02255v3](https://arxiv.org/pdf/2310.02255v3#page=7)（2024-01-21）第 7 页表 2 的这五行数值相同。下文另用零样本 GPT-4 作对照。

[正式版 §2.4，第 4–5 页](https://proceedings.iclr.cc/paper_files/paper/2024/file/663bce02a0050c4a11f1eb8a7f1429d3-Paper-Conference.pdf#page=4)说明公开的 `testmini` 可用于开发和验证。本次核查的问题是，汇总准确率时是否排除了已在同一提示中演示过的题目。另有 5,141 题的标准 `test` 集，见[附录表 13](https://proceedings.iclr.cc/paper_files/paper/2024/file/663bce02a0050c4a11f1eb8a7f1429d3-Paper-Conference.pdf#page=36)，本次未核查该集。

## 从示例追到判分

核查使用官方仓库 [2024-01-17 的快照](https://github.com/lupantech/MathVista/commit/827910f3cad39653816236d6ff60dee29b8a2138)。模型名按[正式版附录表 11](https://proceedings.iclr.cc/paper_files/paper/2024/file/663bce02a0050c4a11f1eb8a7f1429d3-Paper-Conference.pdf#page=34)对应 `claude-2`、`gpt-3.5-turbo` 和 `gpt-4-0613`。论文列出的温度为 0，最大生成长度为 1,024 个 token。

1. **示例来自哪两题？** [示例列表](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/evaluation/build_query.py#L3-L58)标注了 PID 799、681、615。[构造提示时](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/evaluation/build_query.py#L155-L198)取前两条，再[拼接待答题](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/evaluation/build_query.py#L258-L300)。将题干、单位和有序选项与 [testmini](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/data/testmini.json) 精确匹配，前两条各自唯一对应 799、681。CoT 示例给出与标准答案一致的结论，PoT 示例给出含解题数据的程序。第三道题 615 没有用作示例。
2. **实际保存了什么？** [生成脚本](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/evaluation/generate_response.py#L182-L202)将 `query` 传给模型接口并保存。五份归档各有 1,000 个不同 PID。5,000 条 `query` 都以对应的两段完整示例开头。每份中只有 PID 799 和 681 的待答题与示例相同，共两道题、十条重合记录。重合出现在生成回答的提示里，早于答案提取。
3. **回答与示例有多相似？** 直接比较 [CoT GPT-4](https://raw.githubusercontent.com/lupantech/MathVista/827910f3cad39653816236d6ff60dee29b8a2138/results/gpt4/output_gpt4_2shot_solution.json) 中键 `"681"` 的 `query` 和 `response`（第 23758–23759 行）。第二段示例解答与归档回答的 225 个字符完全相同。[PoT ChatGPT](https://raw.githubusercontent.com/lupantech/MathVista/827910f3cad39653816236d6ff60dee29b8a2138/results/chatgpt/output_chatgpt_2shot_code.json) 同题的 749 字符程序也完全相同。比较时仅去掉示例字段两端的空白。相同文本本身无法证明模型如何生成回答。

## 去掉这两题，分数变多少

按[评分脚本](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/evaluation/calculate_score.py#L184-L193)的汇总方式逐题统计[结果文件](https://github.com/lupantech/MathVista/tree/827910f3cad39653816236d6ff60dee29b8a2138/results)里的 `true_false`，并核对各自的 `scores_*.json`。准确率为得分题数除以计分题数，未经校准。每行含总分、5 个任务和 7 个技能。按表中精度保留一位小数，五行共 65 项都与表 2 一致。

| 表 2 的 Q only 配置 | 原始计分 | 799 | 681 | 去掉两题后 |
|---|---:|:---:|:---:|---:|
| 2-shot CoT Claude-2 | 244/1,000 | 对 | 对 | 242/998 = 24.25% |
| 2-shot CoT ChatGPT | 268/1,000 | 对 | 对 | 266/998 = 26.65% |
| 2-shot CoT GPT-4 | 292/1,000 | 对 | 对 | 290/998 = 29.06% |
| 2-shot PoT ChatGPT | 251/1,000 | 错 | 对 | 250/998 = 25.05% |
| 2-shot PoT GPT-4 | 260/1,000 | 错 | 错 | 260/998 = 26.05% |
| 零样本 GPT-4（对照） | 261/1,000 | 错 | 错 | 261/998 = 26.15% |

[零样本 GPT-4](https://raw.githubusercontent.com/lupantech/MathVista/827910f3cad39653816236d6ff60dee29b8a2138/results/gpt4/output_gpt4.json) 的两条提示均无示例。CoT GPT-4 相对它的差距从 31/1,000（3.10 个百分点）变为 29/998（2.91 个百分点）。差距仍在。PoT GPT-4 两题都未得分，删题后准确率反而略升。

表中“对、错”只表示归档是否给分。例如两份 PoT 归档在 799 的 `prediction` 均为 `null`，提取值却是带小数点的整数，按[该快照的整数转换规则](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/evaluation/calculate_score.py#L54-L58)可匹配答案。为单独观察删题的影响，保留原判分。

## 证据边界与复核

公开材料支持示例与计分题重合。没有原始 API 请求日志，也未替换示例重跑模型。示例可能同时影响其余 998 题，零样本与两样本的提示格式也不同。删题差值不能估计示例带来的因果收益，不能据此推断训练集污染、私有答案泄漏或主观意图。

若能提供对应表 2 的实际请求及逐题计分清单，显示这两题作答时换了示例，或汇总排除了两题，应相应修订归档与论文结果之间的对应判断。要测量影响，可换用集合外同类示例，在相同模型版本和生成设置下对全部题目做配对比较。

唯一附件 [audit.py](evidence/audit.py) 为本次核查编写，可按 MIT 公开。在本目录用 Python 3.10 或更高版本运行下列命令即可复算。

```sh
python evidence/audit.py --fetch
```

脚本读取上述固定版本的 14 个公开文件，核对 SHA-256，输出示例 ID、表 2 各列复算值、两题判分、完全匹配的回答长度与删题结果，供对照原表。离线可将 `--fetch` 换成 `--root /path/to/MathVista` 指向同一快照。脚本不执行示例程序，不调用模型。第三方材料沿用[原许可](https://github.com/lupantech/MathVista/blob/827910f3cad39653816236d6ff60dee29b8a2138/README.md#L540-L552)，仅作链接，未随附题面、图像、回答或论文。

OpenAI Codex（GPT-6）参与选题、原文核对、脚本编写与运行及撰稿。代码、数据、分数和本次复算共享同一项目来源，不能算作多组独立复现。利益关系及操作者核对情况见 PR。
