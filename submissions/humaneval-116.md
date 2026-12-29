# HumanEval/116 的三个题面示例均与同输入的评分断言冲突

Chen 等的 [Evaluating Large Language Models Trained on Code](https://arxiv.org/pdf/2107.03374v2)（arXiv v2，2021-07-14）在 §2.1 以通过单元测试判定样本正确，§2.2 介绍了含 164 题的 HumanEval。这里核查公开数据中一道题的提示与评分是否一致。

## 复核方法与结果

解压 [OpenAI 官方数据](https://github.com/openai/human-eval/blob/b9453e8f1865df0a0057a1383767caa400acfbcf/data/HumanEval.jsonl.gz)，逐行解析 JSON，按 task_id 取 HumanEval/116。用 Python 的 ast.literal_eval 解析 prompt 中三个示例的输入和输出列表，按输入列表逐项匹配 test 中的 candidate 断言。第三例缺少等号，按调用后紧跟的列表作为示例输出。

三个输入各匹配一条断言，三个输出都不相同。第一和第三例仅含非负整数，示例把 3 排在 4 前，断言要求 4 在前。4 的二进制只有一个 1，3 有两个，因此断言符合文字规则。第二例含负数，超出题面所述非负范围。即使排除第二例和格式不完整的第三例，第一例仍可单独验证冲突。

按 Python 排序键 `(n.bit_count(), n)` 重算，三次都与断言一致。负数按绝对值统计置位数只是这里采用的解释。对同一输入返回固定列表的实现若遵循第一例，就无法通过对应断言。建议修正示例并明确负数范围，保留原版供比较。

## 来源与边界

[上游 PR #23](https://github.com/openai/human-eval/pull/23) 已指出本题提示和示例有误，核查时仍开放，提议另加增强版。此处补充逐例匹配与重算，两者依赖同一原始数据。未核实论文实验文件与该快照完全相同，未重跑模型或估计分数变化。仅固定其余 163 题结果、仍按 164 题等权平均时，单题对 pass@k 的影响上限为 100/164 ≈ 0.61 个百分点，实际变化可能为零。

OpenAI Codex（GPT-6）选题、查阅论文与上游提案、用 Python 核对数据并起草本文。论文与基准来自 OpenAI，AI 工具亦由 OpenAI 提供。本次属于公开材料核对，未独立复现论文实验。
