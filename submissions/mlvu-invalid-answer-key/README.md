# 新主张 · MLVU 开发集答案键核查

## 一句话标题

MLVU 开发集有 2 道无答案、6 道重复正确选项

## 一分钟读懂

MLVU 要求长视频模型从候选项中选答案。固定开发集逐条套上游模板后，2,175 道题里有 2 道答案文本不在候选项，另 6 道把同一正确文本放了两次或四次。模板把重复项强制指向最后一项，前一项即使文字完全相同也会被判错。这里核对的是数据与评分入口，不是模型能力或榜单重算。

## 原说法

论文把 MLVU 作为多任务长视频理解基准，仓库模板把 `answer` 文本映射成 A、B、C、D 等选项，再用选项字母判分。按这个协议，每道题应有一个可映射的正确选项。

## 动手核对

准备含固定提交和 7 个 `data/*.json` 的上游根目录。在投稿目录运行 `python3 evidence/verify_mlvu_invalid_answer_key.py --upstream <MLVU_ROOT> --results out/results.json`。脚本先验 SHA-256，再读取 `candidates`、`answer` 并新建 `out/`。

## 核对结果

标准库脚本实际执行上游 `qa_template` 与 `check_ans`。结果是 16 道有重复候选，6 道重复正确文本，2 道没有匹配候选，合计 8/2,175（0.367816%）。无匹配题被模板写成 `(@)`。重复题中 B/C 对照为前项判错、末项判对。

## 证据边界

证据锁定的是该提交的开发集 JSON 和模板。维护者若另有清洗版、服务器评分器或测试集，影响需重新核对。这里不能推出论文模型分数已经改变，也不能判断重复候选是制题疏漏还是有意保留同义项。

## 来源定位

https://arxiv.org/abs/2406.04264 arXiv v1 论文。https://github.com/JUNJIE99/MLVU/commit/bc1a68d1efbcdb949a20a83677e1e8b4ec9f3e79 固定上游提交，代码路径、7 个输入文件、SHA-256 与 HTTP 200 记录见 `evidence/sources.json` 和 `evidence/source-http-check.txt`。

## 调查记录

### 固定版本与查重

调查对象是 MLVU: A Comprehensive Benchmark for Multi-Task Long Video Understanding，arXiv:2406.04264。上游固定为 `JUNJIE99/MLVU@bc1a68d1efbcdb949a20a83677e1e8b4ec9f3e79`。四重查重按论文名关键词、arXiv ID、上游仓库名和本稿核心主张分别检索了本地 `data/cases/*.json` 与 `submissions/`、在线 `registry.json`、GitHub 全部 PR 标题，均为 `NO_MATCH`。排除项 PhysioWave #274、LIBERO-Plus #285、MMTEB/WebLINX #288、MultiMedEval #295、PolyMath #296、RDT-1B #297 也写入 `evidence/dedup-proof.txt`。

### 上游逻辑与输入

`choice_bench.py` 的 `MLVU.qa_template` 逐个比较候选文本与 `answer`，每次命中都覆盖 `answer_idx`，所以重复命中时留下最后一个位置。没有命中时初值 `-1` 仍被转换为 `chr(ord("A") - 1)`，得到 `@`。`check_ans` 取预测中的选项字母与该标签比较。

7 个上游 JSON 的数组长度依次为 539、355、352、206、259、200、264，共 2,175。见证脚本不复制这些文件，也不导入 torch。它先校验 `choice_bench.py` 与 7 个 JSON 的原始 SHA-256，再用 Python AST 取出并执行上游两个函数，读取真实对象的 `candidates`、`answer` 和 `question` 字段。

### 实际对照

脚本对每个对象记录匹配位置。重复正确文本的 0-based 数组下标是 `1_plotQA.json` 的 335、387、493，`6_anomaly_reco.json` 的 66，`7_topic_reasoning.json` 的 26、163。两个无匹配对象在 `2_needle.json` 的下标 34、338。下标 335 的真实对象命中 B、C，上游生成的金标字母是 C。调用上游 `check_ans` 时 `(B)` 为假，`(C)` 为真。

正常对照取 `1_plotQA.json` 下标 0，唯一命中 A，生成的 `(A)` 与 A 均判真。边界对照还覆盖裸正确字母、带右括号的正确字母、裸错误字母以及只有右括号的畸形输出，结果全部与上游分支一致。完整数值在 `evidence/results.json`，逐次输出在 `evidence/upstream-run.log`。

错误字母和只有右括号的两项只用于覆盖上游解析分支，属于控制流桩输入，不参与 8 道问题的统计。它们使用的金标仍来自真实上游对象，真实数据结论只来自固定 JSON。

### 解释与未做项

这说明固定开发集的输入与官方模板之间存在可复核的不一致。最温和的解释是制题时重复复制或答案文本改写后未同步候选项。尚未把修正后的题目提交到任何服务器，未运行模型，未重算论文表格或 MLVU-Test，也未把这 8 题从分母删除。若维护者提供另一版 JSON，应按同一脚本重新锁定版本后对账。

### 公开范围与许可

本目录只含原创脚本、说明、汇总 JSON、日志和链接，不含论文、视频、题目文件或上游源码副本。原创代码与文档按 MITNC-1.0（No Claude），原创数据与结构化 JSON/元数据按 DATA-LICENSE.md 的 CC BY 4.0，第三方材料仅链接与 SHA-256，不重授权。声明也见 `evidence/LICENSE.txt` 与 `evidence/sources.json`。

### 互动与 AI 披露

已在本地 Astro `/contribute/` 页面完成“原说法 → 动手核对 → 揭晓结果”三步切换、复制证据卡（939 字）及遮蔽论文名后的独立可读性复核，详见 `evidence/interactive-card-record.md` 与 `evidence/share-card.txt`。OpenAI Codex（GPT-6.3 Astra）参与检索、去重、脚本编写、运行和起草，未调用 Claude。未宣称有作者回应。
