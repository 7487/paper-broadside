# 新主张 · Video-Bench 评分异常会漏掉平均分母

## 一句话标题
Video-Bench 一次无数字回复会漏掉平均分母

## 一分钟读懂
Video-Bench 用多模态模型给视频打分，再汇总成模型平均分。固定代码要求从回复中抓取冒号后的数字。回复没有数字时，代码先写入 Error，随后把字符串加到总分而触发异常；外层只把该视频记为 Error，却没有增加分母。见证脚本用一个正常 5 分和一个异常回复复现，报告均分 5.0，而把异常按零计入应为 2.5。论文没有给出异常回复的重试或纳入规则，因此这里只证明评分器的稳定分母缺陷，不改写历史榜单。

## 原说法
论文 v1 的第 5 节把每个生成视频按统一量表评价，并在表 1 报告模型的各维度成绩。代码的静态质量入口应为每个视频保留结果并汇总平均分。

## 动手核对
把固定提交文件保存为 `fixed_staticquality.py`，运行 `PYTHONDONTWRITEBYTECODE=1 python3 evidence/witness.py --upstream fixed_staticquality.py`。先看正常 5 分，再看无数字回复。

## 核对结果
标准库 AST 见证实跑出正常样本计数为 1。无数字分支把分数设为 Error，在累加总分处触发 TypeError，外层结果虽记为 Error，计数仍为 1。两个样本的报告均分是 5.0，按失败计零则是 2.5。

## 证据边界
这证明固定评分器会静默排除异常样本，可能抬高均分。若原实验在进入该入口前强制重试并保证每条回复都有数字，历史表格未必受影响。当前材料没有逐视频原始回复、重试日志或异常数量，不能估计榜单改变量。

## 来源定位
https://arxiv.org/abs/2504.04907v1 论文 v1，第 5 页 §4.3 与 §5.2，第 6 页表 1。https://github.com/Video-Bench/Video-Bench/blob/d40b917c4238011aea27d24f85b1e3bf996715bd/videobench/staticquality.py#L85-L101 固定代码的解析、异常和均分路径。PDF 与源码哈希、逐页核对写在 `evidence/source-check.txt`。

## 调查记录

### 固定版本与主张

调查对象是 *Video-Bench: Human-Aligned Video Generation Benchmark*，采用 arXiv `2504.04907v1`，提交日期为 2025-04-07。论文第 5 页 §4.3 说明 few-shot 评分把同一批视频作为上下文，并为视频产生最终分数。第 5 页 §5.2 说明每个生成视频收集四个评分，模型评分和人工评分使用同一量表。第 6 页表 1 是各模型各维度的汇总成绩。论文没有公开静态质量入口对异常回复的重试、弃权或补零策略。

官方仓库固定提交为 `d40b917c4238011aea27d24f85b1e3bf996715bd`。`videobench/staticquality.py` 的第 85–89 行先用正则寻找冒号后的数字，找不到时把 `video_score` 设为字符串 `Error`。第 90 行先写入逐视频结果。第 93 行把该值加到 `total_score`，因此异常分支抛出 `TypeError`。第 96–98 行的外层处理把逐视频结果改写为 `Error`，但没有回滚或补写 `count`。第 100–101 行只对 `count > 0` 的模型计算总分除以计数。

### 标准库 AST 复现

`evidence/witness.py` 先读取 `--upstream` 指定的外部固定文件并核对 SHA-256，再用 `ast` 找到并执行上游 `eval` 函数中的正则赋值、`if match` 两个分支、总分累加和计数累加表达式。它不导入 OpenAI、NumPy 或 Video-Bench，也不复制上游源代码到投稿包。运行时设置 `PYTHONDONTWRITEBYTECODE=1`。

`evidence/witness-results.json` 的四个边界样本覆盖 1 分、5 分、无数字回复和空回复。两个样本的对照先运行 `- video: 5 ,because good`，再运行 `- video: x ,because malformed`。前者把总分和计数变成 5 与 1，后者触发 `TypeError`，总分和计数保持 5 与 1。固定代码随后给出 5.0。若将异常样本作为零分保留在分母，均值应为 5/2，即 2.5。

### 反向核查与未做项

正常的数字回复分支会把整数加入总分并增加计数，因此本稿没有把所有评分都判为错误。没有数字时，异常处理确实写入 Error，但它没有把失败当作零分，也没有单独记录失败计数。没有取得作者实验时的 API 原始回复，未重跑 GPT-4o，未推算表 1 的历史数值或排名变化。若另有上游调用方在调用前重试到有数字，影响范围会缩小到未重试的路径。

### 附件清单与许可

- [`evidence/dedup-proof.txt`](evidence/dedup-proof.txt) 保存本地案件与投稿、线上 registry、全部上游 PR 标题的三路候选名查重结果，三路均零命中。
- [`evidence/source-check.txt`](evidence/source-check.txt) 保存论文 v1 页码、PDF SHA-256、官方提交、源码行号和源码 SHA-256。第三方论文 PDF 与上游源码只保留固定 HTTPS 链接，没有随包再分发。
- [`evidence/witness.py`](evidence/witness.py) 是原创标准库 AST 见证脚本，按 MITNC-1.0（No Claude）提供。
- [`evidence/witness-results.json`](evidence/witness-results.json) 是本次实跑输出，按 CC BY 4.0 提供原创结构化结果。
- [`evidence/metadata.json`](evidence/metadata.json) 与 [`evidence/word-counts.json`](evidence/word-counts.json) 是原创结构化元数据与字数校验，按 CC BY 4.0 提供。
- [`evidence/LICENSE.txt`](evidence/LICENSE.txt) 是分层许可声明，按 MITNC-1.0（No Claude）提供。
- [`evidence/share-card.txt`](evidence/share-card.txt) 与 [`evidence/interactive-card-record.md`](evidence/interactive-card-record.md) 记录本地 Astro `/contribute/` 三步互动切换与复制证据卡实测，按 MITNC-1.0（No Claude）提供。

调查与整理使用 Codex GPT-6.3 Astra，未使用 Claude。与论文作者、Video-Bench 项目及表中模型没有利益关系。
