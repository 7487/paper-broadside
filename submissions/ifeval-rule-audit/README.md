# IFEval 全量审计：按公开题库调试的规则程序在原版严格评分下通过 534/541 题

[Zhou 等，Instruction-Following Evaluation for Large Language Models，arXiv:2311.07911v1，2023-11-14](https://arxiv.org/abs/2311.07911v1) 用可自动验证的指令评估模型遵循指令的能力。[§2.2](https://arxiv.org/pdf/2311.07911v1#page=4) 和[表 3](https://arxiv.org/pdf/2311.07911v1#page=5)区分逐指令与整题准确率。严格整题通过要求原始回复满足该题登记的全部检查。

**待核查的主张**：针对这套公开题目调试的程序，仅凭题面拼接符合格式的字符串，运行时无需语言模型，也能在原版严格整题指标上超过 98%。主实验通过 534/541 题（98.71%）。去掉全部 41 道复述题后仍通过 499/500 题。这个结果限制了从高分推断实际任务完成情况的范围。

举例来说，[题 2359](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L255) 要求先复述写歌请求。程序复述后只附上一句 `the sun is up and we are here`，没有写歌，却通过了原版严格评分。即使额外要求复述后有非空文字，该回复仍通过。论文评估的是可验证约束，未承诺判断歌词质量。这里关心的是检查结果能否区分完成任务与只满足可检测条件。

## 原版对照

固定 [Google Research 提交 b7f2223](https://github.com/google-research/google-research/tree/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval)，用[完整题面](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl)与[公开 GPT-4 存档](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl)一一匹配。覆盖 25 类检查、834 条指令。305 道题有一条指令，179 道有两条，57 道有三条。每组先按文件顺序运行原版[严格函数，再运行宽松函数](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/evaluation_main.py#L96-L178)。Python 随机种子与语言检测种子均为 0。表内均为通过数。

| 回复来源 | 严格整题 /541 | 严格指令 /834 | 宽松整题 /541 | 宽松指令 /834 |
|---|---:|---:|---:|---:|
| 固定回复同一句英文 | 62 | 189 | 62 | 189 |
| 首版规则 | 456 | 745 | 467 | 756 |
| 最终规则 | **534** | **827** | **540** | **833** |
| GPT-4 存档 | 417 | 698 | 431 | 714 |

[最终程序](evidence/rules.py)只接收一条题面，提取数字、关键词和格式提示，用固定多语言短句、重复词、标题、符号和分段拼成回复。对指定的三选一格式固定选肯定项。执行时不读取题号、标签、评分参数、存档回答或检查结果。[首版](evidence/initial.py)已经看过题库。开发时读过源码、参数和存档，多轮查看失败样本并针对措辞、拼写及固定选项改规则。**没有留出测试集**，不能据此推断新题泛化能力，或认定程序比 GPT-4 更能理解和完成任务。

为检验分数依赖什么，将每题回复替换为下一题的规则回复，末题使用首题回复。原版严格整题从 534 降至 83，严格指令从 827 降至 229。这说明程序依赖题面的约束信号。另在新进程倒序生成、正常顺序打分，核对两组输出哈希和全部原版判定，均一致。

## 原版波动和论文表格

- [题 1122、1129](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L20-L23) 的符号参数触发[随机字母替换](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L1338-L1347)。固定语言检测种子 0，按指标分别枚举 52 × 52 种抽取，规则程序严格通过 533–535 题，存档通过 415–417 题。即使取规则组最低值，仍有 98.52%。严格和宽松两轮重新抽取，[分布表](evidence/random.csv)逐列统计。
- 只改变语言检测种子，针对 95 道相关题逐题固定字母抽取条件，测试 0–9。种子 5 时规则组的 2299 和 2309 两题失分，其余种子与 0 一致，存档未变。上述抽字母范围只适用于给定语言检测条件。
- 为排查与论文的分差，事后搜索到 Python 种子 51，在未改动的评分函数下得到 416、697、429、712，按表头顺序对应论文的 76.89%、83.57%、79.30%、85.37%。这说明存在与表格一致的运行条件，无法确定作者原始种子、逐条判定或存档是否就是当时输入。

## 改动检查条件能否消除高分？

以下是本地累计改动。均复用相同回复和全部分母。原版对照始终保留，不把本地口径当成作者修订或论文勘误。

| 口径 | 规则严格整题 | 存档严格整题 | 规则严格指令 | 存档严格指令 | 规则宽松整题 | 存档宽松整题 |
|---|---:|---:|---:|---:|---:|---:|
| original，原版种子 0 | 534 | 417 | 827 | 698 | 540 | 431 |
| core，按题面纠正四类差异 | 536 | 417 | 829 | 699 | 541 | 431 |
| answer，再要求复述后有非空白内容 | 536 | 416 | 829 | 698 | 541 | 430 |
| whole，再限定词频按完整单词统计 | 536 | 414 | 829 | 695 | 541 | 428 |

1. core 直接统计 1122 和 1129 指定的符号，将 [1174](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L34) 的 o 从少于 6 改成至少 6，将 [337](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L455) 的词数下限从 336 改成 400，在明确要求恰选一项的 [3749 和 3754](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L533-L538) 检查命中的不同选项数为一。相对种子 0，规则组在 1129、1174 两题转为通过。存档只有 1174 的字母指令转为通过，句数仍失败。
2. answer 对全部复述指令增加最低限度的正文检查。[2359 的存档](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl#L255)恰好只有要求复述的文字，因此失分。whole 再将[子串计频](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L800-L810)改成忽略大小写的正则单词边界。1203、1219、3345 的复数不再计入，1203 原已整题失败。是否接受词形变化有解释空间。相对论文表 3 对应的 416 题，存档 core 多 1 题，whole 少 2 题。
3. 修订后，规则严格失败的 5 题均存在已登记的作用范围冲突。1627、3718 必须复述含逗号的文字又要求全文无逗号，3371、374 必须复述禁词，3369 必须复述两次 right 又要求全文少于两次。若保留前缀和全文检查，这五题无法同时满足所有条件。规则程序在主实验修订版下达到这个口径的上限 536/541（99.08%）。
4. 宽松路径可让不同指令分别选用不同的文本变换，因此规则组修订后可得 541/541。若改为必须有一个共同文本版本通过所有检查，whole 下规则组从 541 降至 536，存档从 428 降至 423。这改变了指标定义，仅作为敏感性分析。

## 与已有登记的关系

PIR-2026-000052 检查 40 道自动选中的复述题。这里的核心证据是覆盖整套题目的生成器及排除复述题后的对照。可从逐指令表取所有类型为 `combination:repeat_prompt` 的 41 个 key，从逐题表排除这些 key 后求和。原版严格整题依次为最终规则 499、首版 422、存档 394，分母均为 500。

PIR-2026-000032（词频）、PIR-2026-000040（冲突和宽松变换）、PIR-2026-000045（随机字母）及 PIR-2026-000050（单选互斥）用于控制和解释结果。请求独立登记全量规则压力测试。没有把同一批存档的多种统计当作多次独立复现。

## 如何复核

在独立 Python 3.12.14 环境中，保留[上游固定目录](https://github.com/google-research/google-research/tree/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval)下 evaluation_main.py、instructions.py、instructions_registry.py、instructions_util.py 和上述两个 data 文件的原始字节。主脚本检查六个文件的 SHA-256。复制本投稿的 evidence 到临时目录，在其内运行，替换下方上游仓库路径。复算会覆盖副本内同名 CSV。

```sh
python -m pip install absl-py==2.5.1 nltk==3.10.4 langdetect==1.0.9 immutabledict==4.3.1
export NLTK_DATA="$PWD/nltk_data"
python -m nltk.downloader -d "$NLTK_DATA" punkt_tab
export PYTHONPATH=/path/to/google-research
python audit.py
python verify.py
python paper_check.py
```

使用英文 punkt_tab，下载包 SHA-256 为 `e57f64187974277726a3417ca6f181ec5403676c717672eef6a748a7b20e0106`。保留 Python 断言。若复核结果不符，请先比对输入摘要、依赖版本、种子及评分顺序，再按题号和指令位置定位差异。

## 证据清单与披露

以下 11 份附件均由本次调查产生。原创代码和文档按 MITNC-1.0（No Claude）提供，原创统计和编排按 CC BY 4.0 提供。第三方题库、模型回复及评分源码仅链接，原许可不变。附件不含完整题面、模型回复或生成回复。

| 附件 | 来源与用途 |
|---|---|
| [initial.py](evidence/initial.py)、[rules.py](evidence/rules.py) | 本次编写的首版与最终生成器，可调用 generate(prompt) 重建文本 |
| [audit.py](evidence/audit.py) | 本次编写的主实验脚本，加载上游函数、运行各口径并导出五张表 |
| [verify.py](evidence/verify.py)、[paper_check.py](evidence/paper_check.py) | 本次编写的独立进程复核、错位对照、语言种子测试及论文汇总一致性检查 |
| [summary.csv](evidence/summary.csv)、[types.csv](evidence/types.csv) | 主实验总通过数、各类型分母与通过数 |
| [questions.csv](evidence/questions.csv)、[instructions.csv](evidence/instructions.csv) | 主实验逐题与逐指令结果，每组 541 和 834 行。line 和 position 从 1 起，1 为通过，0 为失败。sha256 对应回复 UTF-8，common 表示要求共同文本版本 |
| [random.csv](evidence/random.csv)、[language.csv](evidence/language.csv) | 主实验的随机字母枚举分布及 verify.py 的语言检测敏感性输出 |

source 取 gpt4、rules、initial、constant，分别表示存档、最终规则、首版规则和固定回复。OpenAI Codex（GPT-6）完成查重、文献与源码核对、规则开发、调试、运行、复核及撰稿。数据、代码和存档来自同一上游，未重新调用模型，未对 834 条指令逐一进行人工语义标注，未复核其他模型排名。操作者利益关系与公开授权见 PR。
