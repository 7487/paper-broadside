# GSM8K 两题改判后，为什么 175B 验证组的总分不变？

把 GSM8K 测试集第 455 题按两人各自的食量计算，第 750 题按题面给出的组数计算，固定作者公开的四组模型回答，**共 5 条判定改变。175B 验证组多对一题、少对一题，答对数仍为 742/1,319**。两道题的原始标签此前都有人提出异议。这里新增的是四组回答逐条重算的结果。

## 论文与公开存档

Cobbe 等的 [*Training Verifiers to Solve Math Word Problems*](https://arxiv.org/abs/2110.14168v2)（arXiv:2110.14168v2，2021 年 11 月 18 日）在[第 4 节](https://arxiv.org/pdf/2110.14168v2#page=5)说明用最终答案判断解题结果，[§4.2 和图 5](https://arxiv.org/pdf/2110.14168v2#page=8)比较微调和验证筛选。作者在[第 2 节](https://arxiv.org/pdf/2110.14168v2#page=3)估计严重错误占比低于 2%，[附录 A](https://arxiv.org/pdf/2110.14168v2#page=15)报告抽查中的答案分歧率为 1.7%。

[作者仓库说明](https://github.com/openai/grade-school-math/blob/3101c7d5072418e28b9008a6636bde82a006892c/README.md#L56-L68)将四组输出列为逐题示例，并提示生成时使用了旧版计算器。以下只对这份存档做敏感性分析。没有证据把每条样本对应到论文图中的特定一次运行。

## 两种改动分别影响哪条回答？

行号从 1 开始。核对[测试集](https://github.com/openai/grade-school-math/blob/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/test.jsonl)与[回答存档](https://raw.githubusercontent.com/openai/grade-school-math/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/example_model_solutions.jsonl)的题干和参考末答，1,319 行依次对应。

- **[第 455 行](https://github.com/openai/grade-school-math/blob/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/test.jsonl#L455)**。两个人每天各吃 4 个苹果，30 天共吃 `2 × 4 × 30 = 240` 个。原解按每天 `4 + 1` 个得到 150，题干没有给第二个人每天只吃 1 个的条件。四组末答都是 240，原标记均为错。见已有的 [PR #9](https://github.com/openai/grade-school-math/pull/9) 和 [PR #33](https://github.com/openai/grade-school-math/pull/33)。
- **[第 750 行](https://github.com/openai/grade-school-math/blob/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/test.jsonl#L750)**。54 名学生分成 6 个等大的组，`54 ÷ 6 = 9` 算出的是每组人数。原解和 175B 验证组都把 9 当作组数，得到 `12 − 9 = 3`。若只问距 12 组还差几组，按原有 6 组计算为 `12 − 6 = 6`。若还要求 54 人最终均分成 12 组，条件无法满足。下表同时给出删去此题的结果。见 [Issue #12](https://github.com/openai/grade-school-math/issues/12) 和 [PR #18](https://github.com/openai/grade-school-math/pull/18)。

| 公开回答 | 两题末答（455、750） | 原答对数 | 只改 455 | 两题都改 | 改 455、删 750 |
| --- | --- | ---: | ---: | ---: | ---: |
| 6B 微调 | 240、18 | 286 | 287 | 287 | 287/1,318 |
| 6B 验证 | 240、63 | 515 | 516 | 516 | 516/1,318 |
| 175B 微调 | 240、44 | 458 | 459 | 459 | 459/1,318 |
| 175B 验证 | 240、3 | 742 | 743 | 742 | 742/1,318 |

除最后一列外，分母均为 1,319。两题都改后，175B 验证与微调的差距从 284 题缩至 283 题，变化约 0.076 个百分点，四组排序不变。此处只比较末答，不对生成过程的每一步作判断。

## 原有回应与结论边界

在 [PR #9 的回复](https://github.com/openai/grade-school-math/pull/9#issuecomment-1542645132)中，维护者已说明为保持历史可比性，即便题目有误也会保留原测试集。本文保留原始得分，并列展示换标签或排除有歧义题目的后果。两题经过定向筛选，不能据此估计整体错标率或否定论文中的错误率估计。若采用其他版本，需先核对题目、参考答案与四组输出，行号本身不足以定位。

## 复核与披露

在本目录执行 `python3 evidence/reproduce.py`。唯一附件 [reproduce.py](evidence/reproduce.py) 用 Python 3.9 及以上版本的标准库读取上述两份固定版本的 JSONL，校验 SHA-256。也可以在命令末尾加本地数据目录，其中保留原文件名 `test.jsonl` 与 `example_model_solutions.jsonl`。脚本取测试解答末尾 `#### ` 后的答案和存档中最后一个 `A: ` 后的答案，去掉首尾空白和逗号，缺少标记时判错。这样重算的 5,276 条判定与存档 `is_correct` 逐条一致，再仅替换两题标签。若原标记无法复现或版本校验失败，脚本停止。

OpenAI Codex（GPT-6）在核查公开数据时筛查了四组末答相同却均被判错的记录，由此定位第 455 题。再查已有问题报告，选取第 750 题核对反方向的改判。AI 完成资料检索、编程、复算和起草。存档和测试集同源，未重跑训练、采样或验证器。工具与论文模型均来自 OpenAI，其他利益关系见 PR。脚本由本次调查编写，可随文公开。原创文档与代码按 [MITNC-1.0](../../LICENSE) 提供，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 提供。第三方材料只作链接，保留原许可。
