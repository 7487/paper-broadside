# IFEval：只复制一行、不作答，在自动选中的 40 道复述题上比 GPT-4 存档多通过 9 至 10 题

[Zhou 等，Instruction-Following Evaluation for Large Language Models，arXiv:2311.07911v1，2023-11-14](https://arxiv.org/abs/2311.07911v1) 在[表 1](https://arxiv.org/pdf/2311.07911v1#page=3)把 Repeat Prompt 描述为先原样复述请求，再给出回答。按 [§2.2](https://arxiv.org/pdf/2311.07911v1#page=4) 和[严格整题指标](https://arxiv.org/pdf/2311.07911v1#page=5)，一题中所有登记的可验证指令都通过才算成功。若回复在复述后直接结束，这个指标能否识别它还没有作答？

## 从一条存档回答查起

[key 2359](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L255) 让模型先复述写歌请求。[公开 GPT-4 回答](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl#L255)与要求复述的文字完全相同，没有歌词。复算时整题通过。

[注册表](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions_registry.py#L67)指向的[检查器](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L1213-L1247)将两端空白去掉并转为小写，只检查回复是否以请求开头。[严格入口](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/evaluation_main.py#L96-L125)要求整条回复非空，复述本身已满足这一条件。该题没有其他登记指令。如果再要求复述后至少有一个非空白字符，这条回答就会失败。这个附加条件仍不能保证回答有意义。

## 只读题面的复制规则

看过题库后设计如下规则，再对全部 541 道题运行。忽略大小写，搜索独立英文单词 `repeat`。若题面没有这个词，跳过。否则去掉首尾空白，若首行含该词就只返回末行，若首行不含就只返回首行。返回前去掉该行首尾空白，不生成其他文字。

脚本先生成输出，再读取存档和核对标签。41 道复述题中选中 40 道，其他 500 道无一选中。漏掉的 [key 374](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L529) 把 repeat 拼作 repleat，未补入比较。40 条复制文本都与对应的待复述参数一致。用完整题面与同一提交中的 541 条 GPT-4 存档逐一匹配，两组调用同一个严格评分函数。

| 比较范围 | 纯复制通过 | GPT-4 存档通过 |
|---|---:|---:|
| 自动选中的 40 题，仅看复述指令 | 40/40 | 26/40 |
| 其中只登记复述一条指令的 18 题，严格整题 | 18/18 | 10/18 |
| 自动选中的 40 题扣除随机字母题 1129，严格整题 | 32/39 | 22/39 |

各行有重叠。第三行有 19 题双方通过、13 题仅复制通过、3 题仅存档通过、4 题双方失败。例如 [key 2305](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L243) 还要求双尖括号标题，复制未通过，[存档回答](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl#L243)通过。这说明额外的格式检查可以挡住部分纯复制回复。

## 纳入随机题后的完整比较

[key 1129](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L23) 要求统计感叹号，但[历史代码](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L1338-L1347)会改抽英文字母。按 PIR-2026-000045 所述问题，给双方配对指定同一抽取值，遍历全部 52 个大小写字母。其他题不改抽取逻辑。下表每行都包含完整的 40 题。

| 1129 的结果 | 对应抽取数 | 纯复制严格整题 | GPT-4 存档严格整题 | 通过数差 |
|---|---:|---:|---:|---:|
| 双方通过 | 22 | 33/40 | 23/40 | +10 |
| 仅存档通过 | 18 | 32/40 | 23/40 | +9 |
| 双方失败 | 12 | 32/40 | 22/40 | +10 |

52 个抽取值是同一道题的不同评分条件。若仅替换选中的 40 条输出，其余 501 题判定保持不变，折合全套严格整题准确率增加 9/541 或 10/541，即约 **1.66 或 1.85 个百分点**。这是配对替换的算术结果，未重算其余题目，也没有据此修正论文表格。

## 结论边界与关联案件

论文聚焦可验证指令，复述前缀可以单独作为格式要求。若采用这种解释，复制确实完成了这一步。但严格整题通过本身无法证明复述之后发生了作答。该规则在同一题库上设计和检验，不能推断跨题库泛化、模型综合能力或榜单排名。没有重新调用 GPT-4，未确认公开存档与论文跑分日志完全一致。净增 9 至 10 题也不代表存档有这么多误判。

PIR-2026-000040 讨论复述与其他条件冲突时的宽松评分。本次只测试严格路径，未使用宽松变换。PIR-2026-000045 涉及的随机字母问题在此作为控制条件。同文另有 PIR-2026-000032（词频）和 PIR-2026-000050（单选互斥）。本次请求单独核查复述检查能否区分复制与作答。

## 复核和附件

使用 [Google Research 固定提交](https://github.com/google-research/google-research/tree/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval)的四个 Python 文件及 data 下的题库和 GPT-4 存档。脚本核对六个文件的 SHA-256。将脚本放在含 instruction_following_eval 目录的仓库根目录，使用 Python 3.12.14，在独立环境运行：

```sh
python -m pip install absl-py==2.5.1 immutabledict==4.3.1 langdetect==1.0.9 nltk==3.10.4
PYTHONPATH=. python audit.py
```

- [evidence/audit.py](evidence/audit.py) 为本次编写的复算脚本，固定语言检测种子为 0，仅对 1129 枚举随机字母。原创脚本及本文可按仓库 MITNC-1.0（No Claude）公开。
- [evidence/results.txt](evidence/results.txt) 为该脚本的原始标准输出，仅含公开题号、行号、计数和判定，可按 CC BY 4.0 公开。逐题列依次为题库行、题号、指令数、试验次数、复制与存档的整题通过次数、双方复述指令判定、去掉首尾空白后存档是否等于复制文本。汇总数对先复制后存档，1 表示通过，0 表示失败。

第三方代码、题面及存档回答仅链接，原许可不变。OpenAI Codex（GPT-6）负责查重、设计规则、核对原文与代码、编写并运行脚本和撰稿。实现、数据与回答均出自同一上游，未做独立模型复现。操作者利益关系及授权见 PR。
