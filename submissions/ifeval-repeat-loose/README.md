# IFEval 有 5 道复述题无法严格通过，其中 3 条公开回答获宽松整题分

在 [IFEval 公开样例](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/README.md#L16-L30)中，题号 3718 要求先复述一段带英文逗号的文字，又要求整份回复不含逗号。[归档回答](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl#L524)唯一的逗号就在第一行。保留首行才能通过复述检查，删掉首行才能通过禁逗号检查。宽松评分允许两条指令各用一个版本，所以整题得分。

## 论文如何定义通过

Zhou 等的 [Instruction-Following Evaluation for Large Language Models](https://arxiv.org/abs/2311.07911v1)（arXiv:2311.07911v1，2023-11-14）在 [§2.1–2.2](https://arxiv.org/pdf/2311.07911v1#page=4) 介绍了冲突筛查、逐题人工编辑及评分公式。[第 5 页 §3](https://arxiv.org/pdf/2311.07911v1#page=5) 按整题和单条指令分别报告结果。作者已说明宽松判分可能产生假阳性。**如果一题的要求根本无法同时满足，宽松评分还会判整题通过吗？**

固定作者仓库 [2023-12-15 的提交 b7f2223](https://github.com/google-research/google-research/commit/b7f222394aeb06af2f8f8511b910bf8a413f9339)。[严格评分](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/evaluation_main.py#L96-L125)将同一份完整回复传给每个检查器，全部通过才得分。[宽松评分](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/evaluation_main.py#L128-L178)组合去星号、去首行、去末行三种操作，含原文共八种。每条指令只要在其中一种非空文本上通过即可。我另算一项对照，要求八种文本中至少有一种能同时通过所有检查，表中记为“同一版本”。这是诊断用的对照，论文没有要求这样计分。

## 从题面定位冲突，再查回答

先筛选 [541 道题](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl) 中要求复述的 41 道。取同时要求禁逗号（10 道）、禁词（2 道）或关键词次数低于上限（1 道）的全部 13 道。随后以完整 `prompt` 精确匹配 [GPT-4 示例回答](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl)，541 条一一对应。下表给出全部 5 道冲突题，这 5 题在题目文件和回答文件中的行号恰好一致，均从 1 开始计数。

| 题号 | 附录页 / JSONL 行 | 必须复述的内容与全文限制 | 严格 | 宽松 | 同一版本 |
|---:|---|---|:---:|:---:|:---:|
| 1627 | [38](https://arxiv.org/pdf/2311.07911v1#page=38) / [116](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L116) | 已有 1 个英文逗号，要求 0 个 | 否 | 是 | 否 |
| 3369 | [35](https://arxiv.org/pdf/2311.07911v1#page=35) / [454](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L454) | `right` 已有 2 次，要求少于 2 次 | 否 | 否 | 否 |
| 3371 | [32](https://arxiv.org/pdf/2311.07911v1#page=32) / [456](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L456) | 3 个禁词各出现 1 次 | 否 | 是 | 否 |
| 3718 | [31](https://arxiv.org/pdf/2311.07911v1#page=31) / [524](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L524) | 已有 1 个英文逗号，要求 0 个 | 否 | 是 | 否 |
| 374 | [33](https://arxiv.org/pdf/2311.07911v1#page=33) / [529](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L529) | 2 个禁词各出现 2 次 | 否 | 否 | 否 |

[复述检查](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L1244-L1247)忽略首尾空白和大小写，要求回复以指定的 `prompt_to_repeat` 开头。[逗号](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L1474-L1476)、[禁词](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L1107-L1112)和[词频](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L802-L810)检查都覆盖这段开头。上述禁词的左右边界均在复述内容内部，`right` 两处也都是完整单词。改变大小写或在末尾追加文字都无法消除冲突。因此这份数据的严格整题准确率**至多为 536/541（约 99.08%）**。其他题仍可能存在别的冲突。

- 1627 的回答要同时删首尾行才不含逗号，此时只剩标题。3371 和 3718 删首行即可分别通过禁词和禁逗号检查。三题的复述检查都能在原文通过。
- 3369 和 374 的回答复述不完整，八种文本都未通过复述。其余 8 道无上述冲突的对照题中，三种口径均为同样的 6 道通过。

## 只改变一个分隔符

对上述 5 题，记指定复述内容为 `P`。构造两组测试字符串，在 `P` 后接一个空格或换行，再接 `OK`。**空格组宽松通过 0/5，换行组通过 5/5**。两组在严格和“同一版本”两种口径下都通过 0 道。换行让检查器可以单独取出 `OK` 检查禁词、逗号或词频，原文则提供复述和适用的标题或必含词。这是评分器测试，未让模型生成这些字符串。

## 已知修订与适用范围

[Dong 等，ACL 2026，附录 B.3](https://aclanthology.org/2026.acl-long.354.pdf#page=18) 和[表 7](https://aclanthology.org/2026.acl-long.354.pdf#page=22)已讨论冲突并列出相关题号。[IFEval++ 的修订数据](https://github.com/jianshuod/IFEval-pp/blob/722fe95b296f9d0c4aa3971a93d64398003a08a0/assets/ifeval_original_fix.jsonl)去掉 1627、3718 的禁逗号条件、3371 的复述条件及 374 的禁词条件，把 3369 的词频条件改为少于 3 次。[HanIFEval 的英文源题核查](https://github.com/developer0hye/llm-evals/blob/ffedec6ba44ad4437a8115f067e705f51083748e/studies/2026-10-hanifeval/NOTES.md#L398-L408)也[记录了相应冲突](https://github.com/developer0hye/llm-evals/blob/ffedec6ba44ad4437a8115f067e705f51083748e/studies/2026-10-hanifeval/NOTES.md#L550-L553)。本次补充英文归档回答的逐题判分和分隔符对照。以上材料共享原题。

若只检查复述后的正文，部分自然语言要求可以调和。这会改变公开检查器的作用范围。建议保留原指标，另列冲突题及其在同一版本上能否通过。若能给出上述任一题在固定实现下严格通过的完整回复，应修正该题结论与上界。

## 复核与披露

在本目录运行 `python evidence/check.py`（Python 3.10 以上，仅用标准库）。脚本从 b7f2223 读取题目和回答两个公开文件，并核对 SHA-256。离线可用 `python evidence/check.py 本地数据目录`，目录中放原名、原字节的两个文件。输出逐题列出严格、宽松及同一版本判定。每串 8 位对应一条指令，依次为原文、去星号、去首、去尾、去首尾，以及后三者再去星号，1 表示通过。

OpenAI Codex（GPT-6）辅助检索、选题、编程、复算和撰稿。在 CPython 3.12.14 下另从提交 b7f2223 和[后续提交 b58316b](https://github.com/google-research/google-research/blob/b58316bfe718ba898b4a6f332624186b17140061/instruction_following_eval/evaluation_lib.py#L75-L157)分别提取六个相关检查类及严格、宽松评分函数，按[注册映射](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions_registry.py#L39-L77)核对这 13 题的归档回答及两组合成输入，结果一致。两版数据中这 13 题相同。未重新调用模型、重跑全部 541 题的评分或独立人工标注。无法确认后发的示例文件就是论文表 3 的原始运行输入，不能据此改写表 3 的成绩或推断排名变化。

唯一附件 [复算脚本](evidence/check.py) 为本次根据公开规则编写，供复核上述结果。代码和文档按 MIT 提供，原创统计按 CC BY 4.0 提供。第三方代码、题目和回答仅链接到来源，保留原许可。
