# 新主张 · PolyMath 中档题目录名不一致

## 一句话标题

PolyMath 的 medium 目录被评分器写成 middle，标准入口无法评测中档题。

## 一分钟读懂

PolyMath 用四个难度层级测试多语言数学推理，每个语言和层级应有 125 题。固定提交的说明把第二层目录写成 `medium`，批处理脚本和评分器却只遍历 `middle`。我们给 `medium` 放入 125 条全对的合成输出，再按官方入口调用 `middle`，脚本先报文件不存在，随后因空数据除零退出。把目录改名 `middle` 才得到 100.0%。这证明入口命名不一致会阻断标准中档评测，但没有证明论文已发表分数因此改变。

## 原说法

仓库说明要求每个语言的 `low`、`medium`、`high`、`top` 目录各含 125 条输出。同一提交的 `run_eval.sh` 与 `run_eval.py` 却把第二层写成 `middle`。

## 动手核对

新建空输出目录，用附件 `record(i)`（含 idx、question、thinking_pred、answer_pred、answer）写 125 条到 `output/demo/medium/en.jsonl`；在 `eval/` 跑 `run_eval.py --model demo --language en --level middle`，再改目录为 `middle` 重跑。

## 核对结果

从 `eval/` 实跑 `medium` 路径报文件不存在并因空数据除零；改为 `middle` 后，在脚本替换判等函数的合成对照下得 `accuracy 100.0`；手动传 `medium` 则在写 `score.json` 时缺键报 `KeyError`。

## 证据边界

这证明固定版本的目录和评分器不相容，足以阻断按说明生成的中档分数。未取得作者用于论文表格的原始输出，不能推断已发表榜单或排名实际受影响。应先统一 `medium` 或 `middle`，再重跑全量并核对分母。

## 来源定位

- https://arxiv.org/abs/2504.18428 v4，摘要说明 18 种语言和 4 个难度层级。
- https://github.com/QwenLM/PolyMath/tree/fbf4e41cae78687d6be7447dbea897357c06aaa7 固定提交。`README.md` 第 40、71、103、128、174 行写 `medium` 与每层 125 条；`eval/run_eval.py` 第 11–12、60–75、124–145 行和 `eval/run_eval.sh` 第 1–11 行写 `middle`。

## 调查记录

### 固定材料与四重查重

调查对象是 *PolyMath: Evaluating Mathematical Reasoning in Multilingual Contexts*，论文版本为 arXiv `2504.18428v4`。代码固定在 `QwenLM/PolyMath` 提交 `fbf4e41cae78687d6be7447dbea897357c06aaa7`。四重查重在 2026-12-31 完成，论文名关键词 `PolyMath`、arXiv ID `2504.18428`、上游仓库名 `QwenLM/PolyMath`、核心主张 `incomplete denominator` 在本地 cases、submissions、线上 registry 和全部 PR 标题均为零命中，原始查询与计数见 [`evidence/dedup-proof.txt`](evidence/dedup-proof.txt)。

### 代码路径与最小对照

`README.md` 要求输出目录使用 `medium`。同一版本的 `run_eval.sh` 传入 `middle`，`run_eval.py` 的 `level_list` 也只含 `middle`。评分函数先按 `../output/{model}/{level}/{language}.jsonl` 读文件。文件不存在时只打印警告，随后仍以 `len(data)` 为分母。它还用只含 `middle` 的 `score.json` 结构写回结果。

原创见证脚本 [`evidence/verify_polymath_denominator.py`](evidence/verify_polymath_denominator.py) 只使用 Python 标准库。`--upstream` 会先校验固定提交和三个上游文件的 SHA-256，再直接运行上游 `run_eval.py`。为避免安装第三方包，子进程只替换 `numpy`、`tqdm`、`langdetect` 和 `scripts.math_equal` 这四个依赖接口，未改写目标代码。它覆盖以下边界与对照。

- `medium` 文件配 `middle` 参数，125 条记录，得到文件不存在和 `ZeroDivisionError`。
- `middle` 文件配 `middle` 参数，125 条全对记录，正常得到 `100.0`。
- `medium` 文件配 `medium` 参数，读取成功但写分数时触发 `KeyError`。
- `low` 文件配 `low` 参数，125 条全对记录，作为正常入口对照得到 `100.0`。
- 空的 `middle` 文件触发 `ZeroDivisionError`。
- 只有 1 条的 `middle` 文件虽打印 incomplete 警告，仍按 1 条计算为 `100.0`，说明警告没有阻止不完整分数写入。

复跑命令是 `python3 evidence/verify_polymath_denominator.py --upstream <PolyMath-checkout> --results evidence/results.json`。完整标准输出见 [`evidence/upstream-run.log`](evidence/upstream-run.log)，机器可读结果见 [`evidence/results.json`](evidence/results.json)。上游目标文件只保留固定 HTTPS 链接和 SHA-256，没有复制进投稿目录。

### 证据边界与可能解释

实跑证明的是固定提交的入口和目录名不一致，以及缺文件和空数据的实际控制流。它没有读取作者的私有推理输出，也没有重算论文表格、模型排名或语言一致性统计。作者可能在生成输出时手动使用 `middle`，或在论文实验环境中使用过未公开的修正版。要区分这些解释，需要作者实际输出目录、运行日志和修正版提交。

### 互动与分享卡

已在本地 Astro `/contribute/` 页面完成“原说法 → 动手核对 → 揭晓结果”三步切换、复制证据卡（1130 字）及遮蔽论文名后的独立可读性复核，详见 [`evidence/interactive-card-record.md`](evidence/interactive-card-record.md) 与 [`evidence/share-card.txt`](evidence/share-card.txt)。

### 许可与 AI 参与

原创代码与文档（`README.md`、`*.py`、`*.txt`、`*.md`）按仓库 `LICENSE` 的 MITNC-1.0（No Claude）提供。原创数据与结构化 JSON 元数据（`results.json`、`sources.json`）按仓库 `DATA-LICENSE.md` 的 CC BY 4.0 提供。第三方论文与代码仅保留固定 HTTPS 链接和哈希，不重新授权，详见 [`evidence/LICENSE.txt`](evidence/LICENSE.txt)。本稿由当前 Codex（GPT-6.3 Astra）辅助检索、编写和复跑，未调用 Claude。没有发送邮件、提交 PR 或改动上游仓库。
