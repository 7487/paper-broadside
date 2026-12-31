# 新主张 · [LoCoMo（ACL 2024）](https://aclanthology.org/2024.acl-long.747/)

## 一句话标题

LoCoMo 表 3 的无检索总分 22.4 与按题数加权的结果不符

## 一分钟读懂

聊天助手回答关于往事的问题时，先从对话中检索相关记录有帮助吗？LoCoMo 用回答和参考答案的吻合程度打分，越高越好。检索 10 份摘要时，ACL 正式版和作者项目版都报 32.0 分。可不做检索时，前者报 22.4 分，后者报 35.9 分。同一种方法在一版领先，另一版却落后。按公开题数复算，只有 22.4 与本行的五项分数不符。还得查原始记录才能知道每一行实际用了哪些题。

## 原说法

两版表 3 都比较 GPT-3.5 Turbo 用不同材料查找答案的表现。左半表给出五类题的回答得分（F1）和总分。None 表示不检索，Summary 表示检索对话摘要。正式版表 5 共列出 1,986 道题。

## 动手核对

先用 32.0 分别减去 22.4 和 35.9，看差值的正负。再看 None 行，正式版五项是 29.9、23.3、17.5、29.5、12.8，项目版是 52.6、36.7、24.3、24.0、14.8。各按顺序乘以题数 841、282、321、96、446，求和除以 1,986。哪一版与总分的差距超过四舍五入最多能解释的 0.10 分？

## 核对结果

按表复算，检索 10 份摘要在正式版高 9.6 分，在项目版低 3.9 分。正式版五项加权得 23.10，距 22.4 约 0.70 分。项目版按该版五项加权得 35.90，与 35.9 相容。两版最高的检索得分都是 43.3，仍高于各自的无检索分数。

## 证据边界

复算假设同一行覆盖全部题目，每题权重相同。若只用部分题或先按对话平均，须另算。两行实际用的题目和输入长度尚无法核实，无法断定沿用了旧实验。23.10 只是从表格算出的数，不能当成新测出的成绩。

## 来源定位

https://aclanthology.org/2024.acl-long.747.pdf#page=7 ACL 2024 第 7 页表 2、3 左侧回答得分及第 15 页表 5 题数
https://raw.githubusercontent.com/snap-research/locomo/28ecf816220ce352a02259b85f37421fa2c27b0f/static/paper/locomo.pdf#page=7 作者仓库版第 7 页表 3 的 None、Summary 和第一行 Observation

## 调查记录

### 两个数字分别和哪一行相同

Maharana 等，*Evaluating Very Long-Term Conversational Memory of LLM Agents*。2026-12-31（UTC）核对 [ACL 正式版](https://aclanthology.org/2024.acl-long.747.pdf#page=7)、[作者项目版](https://raw.githubusercontent.com/snap-research/locomo/28ecf816220ce352a02259b85f37421fa2c27b0f/static/paper/locomo.pdf#page=7) 和 [arXiv v1](https://arxiv.org/pdf/2402.17753v1#page=7) 的 PDF 第 7 页。只比表 2、3 的回答 F1，跳过右侧检索召回率。ACL 与项目版共 23 行 × 6 格，其中 132 格相同，6 处差异全部集中在表 3 的 None 行。

| 原表位置 | 单跳 | 多跳 | 时间 | 开放域 | 对抗 | 总分 |
|---|---:|---:|---:|---:|---:|---:|
| ACL 表 3 None ＝ v1 表 3 None ＝ v1 表 2 基础型号 4,096 | 29.9 | 23.3 | 17.5 | 29.5 | 12.8 | 22.4 |
| ACL 表 2 GPT-3.5 Turbo 4K | 23.8 | 18.0 | 15.6 | 20.4 | 34.8 | 23.9 |
| 项目版表 3 None ＝ 两版表 2 GPT-3.5 Turbo 16K | 52.6 | 36.7 | 24.3 | 24.0 | 14.8 | 35.9 |

等号只表示六格显示值相同。v1 表 2 另列长上下文型号截到 4K，得 24.1。ACL 表 2 从 4K 到 16K 相差 12.0 分，两个 None 相差 13.5 分，直接把 22.4 当作 ACL 的 4K 结果不符合表 2。

[会议报告 08:35](https://aclanthology.org/2024.acl-long.747.mp4#t=515) 将 35.9 列在 16K，[09:10](https://aclanthology.org/2024.acl-long.747.mp4#t=550) 将其列在 None 并框出 43.3，页下的 4K 说明针对检索输入。[会议海报](https://assets.underline.io/lecture/103199/poster_document/9420f81a8652edc098fff96fba1b8b61.pdf) 的问答下表仍印 22.4。上述材料同源，不能据此确定更正顺序或实际运行配置。

### 可检验的条件

按 [ACL 表 5](https://aclanthology.org/2024.acl-long.747.pdf#page=15) 和 [公开题库](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/data/locomo10.json) 的五类题数计算。静态检查 [汇总函数](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/task_eval/evaluation_stats.py#L42-L108)，程序按输出文件里的题逐项累加，类别顺序为 4、1、2、3、5。若输出覆盖全部题，则总分等于各类均分按题数加权的均值。分项和总分各保留一位小数，分项加权后最多偏 0.05，总分另有 0.05，合计至多 0.10 分。

- ACL None 加权为 23.09909，与 22.4 不相容。ACL 表 2 的 4K 和 16K 加权为 23.95700 和 35.89683，均在容差内。排除人类和 None，两表其余 21 行模型结果全部在容差内。
- 换成 [v1 表 5](https://arxiv.org/pdf/2402.17753v1#page=16) 的 2,705、1,104、1,547、285、1,871 题，同一行得到 22.10217，仍与 22.4 不相容。六格重合不能证明这行来自全部 7,512 题。
- 即使放宽为各行共用任意一套非负、和为 1 的题型权重，仍有矛盾。取 Dialog 5、Dialog 25、Observation 10、Summary 10 四行，每行五项各减去本行总分，依次记作 A、B、C、D。若这四行相容，每个向量的加权均值绝对值至多 0.10。令 N 为 ACL None 的原五项，逐列算 `N − 0.4A − 0.8B + C + 0.6D`，得到 23.18、23.32、22.90、23.54、23.18。其均值至少 22.90，故 N 的均值至少为 `22.90 − 2.8 × 0.10 = 22.62`。而要与 22.4 相容，至多只能是 22.50。组合系数仅用于验证不等式。

### 影响和反例

表 3 有 11 行检索配置。高于本版 None 的，ACL 有 11 行，项目版有 8 行。改变方向的恰是摘要检索的三行，取 2、5、10 份时分别为 29.0、30.9、32.0。检索行之间的排序没变。第一条 Observation 5 仍最高，相对各版 None 的差值分别为 +20.9 和 +7.4 个 F1 分。这是读表相减，不能解释为只改变检索带来的净收益。

第 6.1 节另把提取的事实与对话原文作比较。表 3 有两行 Observation 的取数标成 5，此处只取第一行。若比较同为取 5 条的 Observation 和 Dialog，差为 `43.3 − 38.8 = 4.5`，不涉及 None。本核对不据此否定正文所述的约 5% 改善，也不检验统计显著性。

[非检索脚本](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/scripts/evaluate_gpts.sh#L9-L14) 和 [检索脚本](https://github.com/snap-research/locomo/blob/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/scripts/evaluate_rag_gpts.sh#L6-L28) 不能唯一指定 None 的那次运行。查阅 ACL 条目、作者仓库的公开议题及回应，未找到解释这两行差异的勘误。若能提供对应题号、各类分母、未舍入分数及聚合方法，可检验分行换样本或先按对话平均等解释。若另有模型快照、实际输入和逐题输出，才能追溯两组数字的实验来源。未获得这套记录，未重跑模型。

### 复核方法与披露

[唯一附件 check.py](evidence/check.py) 为本次编写的 Python 标准库脚本，内置上述表格的少量数值。拟按 MITNC-1.0 提供原创文档和代码，原创数据按 CC BY 4.0，第三方材料保留原许可，不附论文、视频、题库或模型输出。

在本目录执行 `python3 -I -B evidence/check.py` 可离线检查计算。要同时核验 138 个单元格、21 行对照、三份表 5 和题库计数，请自行按上方链接保存 ACL、项目版、v1 三份 PDF 及题库，再运行下列命令。PDF 抽取使用 Poppler 25.12.0 的版面模式。若工具版本导致换行不同，请对照第 7 页原表及各版表 5。

```sh
pdftotext -layout acl.pdf acl.txt
pdftotext -layout project.pdf project.txt
pdftotext -layout v1.pdf v1.txt
python3 -I -B evidence/check.py acl.txt project.txt v1.txt locomo10.json
```

OpenAI Codex（GPT-6）辅助检索、读表、编写和运行脚本、反向核查及起草。两种模式均已运行。此为同源材料的自动化自查，未作独立人工复现。与 [PIR-2026-000145 对应投稿](https://github.com/stlin256/paper-broadside/pull/228) 共享论文和题库，该案研究固定拒答得分，本稿只核对无检索基线。
