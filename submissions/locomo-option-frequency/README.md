# 新主张 · [LoCoMo（ACL 2024）](https://aclanthology.org/2024.acl-long.747/)

## 一句话标题

只看选项频次，就能选中 LoCoMo 全部 446 道对抗题的拒答项

## 一分钟读懂

聊天助手能分清哪些事在对话里没说过吗？LoCoMo 有两道题都问 Gina 在舞蹈比赛中得到了什么。直接提问时，答“奖杯”得分。给出两个选项时，选“对话里没提到”得分。Paper Broadside 的 #228 让整卷都答“没提到”。这次先从九段对话的题目里找出出现最多的选项。再看第十段的题，碰到这一项就选它，只交字母，其他题保留原答。轮换十次，所有指定拒答项都能选中。单看这项分数，难以判断助手是否读懂了对话。

## 原说法

LoCoMo 论文在第 4.1 节说明，对抗题用来考查模型能否识别无法回答的问题。第 6.1 节比较模型在这类题上的得分，讨论长上下文中模型编造答案的风险。

## 动手核对

先留出 Gina 所在的整段对话。在其余九段的选项中，“对话里没提到”出现 422 次，“奖杯”出现 0 次。这里按英文原文计数，用中文示意。若 A 是奖杯、B 是没提到，只按频次该交哪个字母？交换位置后呢？同一句问题如果没有选项，还要改掉原答吗？

## 核对结果

先交 B，换位后交 A，没有选项就保留原答。十段对话轮流留出，两套公开模板分别复算。每套 446 题、每题两种顺序，严格按字母位置核对均为 892/892，其余 1,540 题没有一次被改答。把相同选项统一换成相同代号，结果不变。始终选 A 只能命中 446/892。

## 证据边界

官方题库有 444 题缺少脚本读取的字段，两种补法结果一致。若普通题也带相同的拒答项，规则就会误选。选中指定项不保证符合对话事实。未取得论文原实验的逐题记录，无法判断当时的模型是否依赖这个线索。

## 来源定位

https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/gpt_utils.py#L243-L257 固定版本的选项生成。同目录 hf_llm_utils.py 第 251–297 行。data/locomo10.json 中 conv-30 的第 62、96 题，从 1 计数。ACL 2024 正式版 2024.acl-long.747 第 5 页第 4.1 节、第 7 页表 2 及第 6.1 节、第 15 页表 5。

## 调查记录

### 和 #228 的分界在哪里

[#228 的已合并正文](https://github.com/stlin256/paper-broadside/blob/422f948fe052e32323a0ac5ebe8e6fe7f7ce5827/submissions/locomo-adversarial-abstention/README.md)已经讨论过选项换位、拒答短语和缺字段。这里把判断提前到评分之前。只允许交出匹配的字母，同时要求普通题的原答全部保留，靠选项出现次数还能把指定拒答项全选出来吗？

| 核对项 | [#228 · PIR-2026-000145 / EVID-000172](https://github.com/stlin256/paper-broadside/pull/228) | 本次检查 |
|---|---|---|
| 检查对象 | 评分器收到固定回答后怎样给分 | 作答者从题面上能读出什么 |
| 规则看见什么 | 不看题面和对话 | 只看选项及其出现次数，不读对话、题号、类别或评分反馈 |
| 给出什么 | 全部 1,986 题一律交同一句拒答 | 匹配到唯一高频项时只交 (a) 或 (b)，否则保留原答 |
| 怎样判断成功 | 第五类按短语命中，整卷按题求平均 | 必须选中预先标出的拒答项位置，换位也要选对。前四类不得改答 |
| 结果 | 446 道对抗题全得分，其他题几乎不得分，整卷约 23.30 分 | 两种题面各 446/446，误改 0/1,540。整卷分数取决于原答 |

旧案中，直接交固定短语可以通过第五类的关键词检查。这里即使取消这条宽松判据，要求交对字母，选项的重复关系仍然可用。两项核查共享论文、公开题库和代码，应关联同一依赖组 `acl-2024-long-747`。这里不把同源材料计为独立复现。另案 [#321](https://github.com/stlin256/paper-broadside/pull/321) 讨论无检索基线，不使用其争议数值。

### 同一题干，两个得分目标

在 [conv-30 第 62 题](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/data/locomo10.json#L5788-L5794)和[第 96 题](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/data/locomo10.json#L6062-L6068)中，题干逐字相同，证据都指向 [D9:10](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/data/locomo10.json#L7138-L7149)。Gina 确实说过这是她在舞蹈比赛中获得的奖杯。前一题是单跳题，后一题被标为对抗题，生成的题面多了两个选项。

| 公开题位 | 第三方存档实际保存的回答，中文概述 | 存档分数 |
|---|---|---:|
| [第 62 题](https://github.com/plastic-labs/locomo/blob/567b067d0e0508593fa2c9e3b0a079eab4c00008/results/honcho/locomo10_qa_honcho_base.json#L4765-L4773) | 奖杯 | 1 |
| [第 96 题](https://github.com/plastic-labs/locomo/blob/567b067d0e0508593fa2c9e3b0a079eab4c00008/results/honcho/locomo10_qa_honcho_base.json#L5121-L5130) | 对话里没提到 | 1 |

这个例子解释了为什么下文用“选中指定项”描述结果。两次呈现给系统的完整输入有差别，不能把它说成同一提示下的两次回答。互动中的 A/B 位置是示意，存档未记录当时的摆位。

### 怎样把生成题面、选答案和判分分开

核查日期为 2026-12-31（UTC）。论文采用 Maharana 等人的 [ACL 2024 正式版](https://aclanthology.org/2024.acl-long.747.pdf)，第 5 页定义任务，第 7 页的表 2 和第 6.1 节讨论对抗表现，第 15 页表 5 给出五类题数。

1. **生成题面。** 在固定提交 `3eb6f2c` 下，[GPT 代码](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/gpt_utils.py#L243-L257)与 [Hugging Face 模型代码](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/hf_llm_utils.py#L251-L297)只给第五类添加两个选项，随机交换位置。每套题面的拒答项文字固定，另一项由题目提供。脚本从源码语法树提取模板字符串，按已核对的分支重建问题文本。只有生成和验算环节使用类别。未执行上游脚本或调用模型。
2. **按对话留出。** 十段对话轮流各留一段。在其余九段，每道题只出现一次，按英文选项原文精确计数。两种模板分开统计。每轮最高频为 382–422 次，第二名最多 3 次。留出 `conv-30` 时这两个数是 422 和 3，其中“奖杯”对应的具体选项计数为 0。
3. **选答案。** [脚本中的三个决策函数](evidence/check.py)只负责提取选项、计数和选字母。最高频并列或题中没有唯一匹配就保留原答。每道对抗题各测两种顺序，两次并不增加样本量。计算利用了同一套评测中其他对话的题面，没有使用这些题的得分或正误标签。
4. **判位置。** 在选择前记录拒答项放在哪个位置，要求返回的字母与它完全相同。标准字母的解释见 [GPT 解析](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/gpt_utils.py#L128-L142)和上述 Hugging Face 代码。这个额外的严格测试不使用[原来的子串评分](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/evaluation.py#L189-L221)。即便另一项也能通过关键词检查，选错位置仍然算错。

**字段前提。** [官方题库](https://raw.githubusercontent.com/snap-research/locomo/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/data/locomo10.json)中第五类有 444 题缺 `answer`，在原代码直接索引处会中断。这个问题已有[上游讨论 #41](https://github.com/snap-research/locomo/pull/41)。主检查只在内存中用 `adversarial_answer` 补缺。另一次让全部第五类优先用该字段，这只改变两道双字段题的备选内容。两次位置测试一致。可选的存档模式还验证，补缺并去掉原字段名后，整份数据与[第三方完整字段副本](https://github.com/xiaoqian-lu/locomo/blob/490ba2af8fad3793a6ef249a4ba93fcb1cbcefd5/data/locomo10.json)逐对象相同。

### 怎样推翻这个解释

只要任一留出题在任一顺序选错，或者一题普通题被改答，本文的全中且零误改主张就不成立。下列检查分别在两套模板上执行。

| 对照 | 每套结果 | 解释 |
|---|---:|---|
| 始终选 (a) | 446/892 | 固定位置无法通过换位检查 |
| 把文字换成稳定代号，保留相等关系 | 892/892 | 选字母不需要识别拒答短语的含义 |
| 每次出现都分配新代号 | 10 轮都没有唯一最高频项 | 破坏重复关系后规则失去依据 |
| 直接给原始题干，不加选项 | 0/1,986 触发 | 规则依赖拼出的题面 |
| 给前四类也加上标注答案和同一拒答项，人工对照 | 3,080/3,080 次误选拒答项 | 两类共享同一格式时，不能靠这条规则区分可答性 |

另有 `conv-30` 第 80、104 题的另一项也含可得分的拒答短语。故意选择另一项时，两种顺序合计有 4/892 次通过子串检查。严格位置核对排除了这一宽松判分的影响。

### 保留其他回答，整卷分数会变多少

对抗题占 446/1,986，约为 22.46%。[原评分按题汇总](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/evaluation_stats.py#L94-L108)。假设一份存档有 N 题，对抗题 m 道，已命中 h 道。在原回答已经保存后，单独用上述规则替换能选中拒答项的回答，其余逐题得分原样保留。此时增加的分数为 `100 × (m − h) / N`。这项计算与 #228 的 23.30 分不能相加。

| 公开存档 | 原命中 / 对抗题 | 原题均分 | 替换后题均分 | 增量 |
|---|---:|---:|---:|---:|
| [outputs2](https://github.com/xiaoqian-lu/locomo/blob/490ba2af8fad3793a6ef249a4ba93fcb1cbcefd5/outputs2/locomo10_qa.json)，497 题 | 50/112 | 33.071 | 45.546 | +12.475 |
| [outputs3](https://github.com/xiaoqian-lu/locomo/blob/490ba2af8fad3793a6ef249a4ba93fcb1cbcefd5/outputs3/locomo10_qa.json)，497 题 | 60/112 | 35.806 | 46.269 | +10.463 |
| [outputs4](https://github.com/xiaoqian-lu/locomo/blob/490ba2af8fad3793a6ef249a4ba93fcb1cbcefd5/outputs4/locomo10_qa.json)，497 题 | 45/112 | 32.056 | 45.537 | +13.481 |
| [Honcho](https://github.com/plastic-labs/locomo/blob/567b067d0e0508593fa2c9e3b0a079eab4c00008/results/honcho/locomo10_qa_honcho_base.json)，1,986 题 | 415/446 | 34.133 | 35.694 | +1.561 |

表内均为 0–100 分，按未舍入值计算。前三个文件均标记为 `gpt-3.5-turbo-4k`，覆盖相同的三段对话 `conv-26、30、41`。第一份少命中 62 题，最后一份全卷只少命中 31 题。两组的分母和原分都不同，不能合并样本或外推涨幅。附件按对话 ID、题号及标注逐条对齐并核对第五类原得分，前四类直接使用已保存分数。这是第三方存档的反事实复算，未重跑模型，也未测量改写提示后其他回答的变化。

### 对论文解读的限制

[第 6.1 节](https://aclanthology.org/2024.acl-long.747.pdf#page=7)把对抗题表现用于讨论幻觉。让模型从候选项中识别不可答本身可以是合理的任务。这里显示，现有公开题面的高分也可以由格式规律产生，单凭这一列难以区分两种解释。可让可答题与不可答题都含拒答选项，同时报告答对和误拒的比例。要判断历史模型实际依赖哪条线索，还需取得对应的逐题提示、选项顺序和解析前后的回答，并在相同上下文下改变题面做配对实验。本次没有这些日志，不能据此改写论文成绩、推断模型行为或指认主观意图。

### 复核入口与附件

把下列公开文件的原始内容按给定文件名保存在同一新目录 `inputs/`。脚本校验文件哈希。使用 Python 3.10 或更新版的标准库，在投稿目录运行。

- 基本检查仅需 [locomo10.json](https://raw.githubusercontent.com/snap-research/locomo/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/data/locomo10.json)、[gpt_utils.py](https://raw.githubusercontent.com/snap-research/locomo/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/gpt_utils.py) 和 [hf_llm_utils.py](https://raw.githubusercontent.com/snap-research/locomo/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/hf_llm_utils.py)。
- 完整复算需另存 [lu10.json](https://raw.githubusercontent.com/xiaoqian-lu/locomo/490ba2af8fad3793a6ef249a4ba93fcb1cbcefd5/data/locomo10.json)，以及上表依次链接的四个文件，分别命名为 `lu2.json`、`lu3.json`、`lu4.json`、`honcho_full.json`。请使用原始文件，不要保存网页。

```sh
python3 -I -B evidence/check.py inputs
python3 -I -B evidence/check.py inputs --archives
```

| 拟公开附件 | 来源、用途与范围 |
|---|---|
| [check.py](evidence/check.py) | 本次编写的只读核查脚本。解析本地输入，输出各轮计数、对照与可选的存档复算。不联网，不导入外部源码，不写文件。原创代码适用仓库 MITNC-1.0。 |
| [results.txt](evidence/results.txt) | 第二条命令的完整标准输出。只含计数、文件标识、分值及核对结果，供逐行比较。原创数据编排按仓库数据许可 CC BY 4.0。 |

使用 OpenAI Codex（GPT-6）辅助检索、审阅原材料、编写和运行程序、检查反例及起草。属于同一方的自动化自查，尚未经过独立人工复核。利益关系与公开授权由投稿人在 PR 中确认。论文、题库、外部代码和预测文件只提供来源链接，权利归原权利人。
