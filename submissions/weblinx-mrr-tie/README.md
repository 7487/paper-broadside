# 新主张 · MMTEB / WebLINX（arXiv:2502.13595v4）

## 一句话标题

WebLINX 评测的并列分数会把常量打分器算成 MRR@10=1

## 一分钟读懂

MMTEB 把 WebLINX 的网页候选重排加入大规模向量评测。重排器给每个候选一个分数，再看正例排在前十的位置。固定 MTEB 旧版代码只按分数排序，Python 稳定排序会保留输入顺序。最小复算让正例先出现、11 个候选全同分，旧路径得 1.0，按文档编号破同分后正例排到第 11 位，MRR@10 和 nDCG@10 都是 0。实测的是固定代码和原创见证脚本，不能据此改写 MMTEB 全部模型分数。

## 原说法

MMTEB 附录 B.3 将 WebLINX 描述为按动作相关性重排 HTML 候选的新任务；MTEB 任务定义把 `mrr_at_10` 设为主指标。这里核查的是固定版本的评分实现，不是重新运行模型。

## 动手核对

把 q1 的正例设为 d_a，再放入 d_b…d_k 共 10 个同分干扰项，全部分数 0.5，k=10，正例在字典首位。先按分数稳定排序，再按（分数、文档编号）降序排序，分别算正例倒数排名。

## 核对结果

原创脚本实测旧排序为 1.0，修复排序为 0.0，且修复排序的二元 nDCG@10 为 0.0。三候选版本旧排序 1.0、修复排序 1/3；交换输入顺序后旧排序也变为 1/3，说明结果依赖输入顺序。固定上游文件直跑复得 1.0 与 1/3。

## 证据边界

问题只在同分且正例位置受输入顺序影响时触发。分数均不相等时旧、新结果一致。MMTEB 主表是多任务汇总，未公开每个模型的逐查询候选分数，不能从这个最小反例估计历史分数或排名变化；应按修复版重跑受影响任务。

## 来源定位

https://arxiv.org/abs/2502.13595v4 MMTEB v4 附录 B.3、H.2 Table 12–13；https://arxiv.org/abs/2402.05930v2 WebLINX v2 摘要与 §5.1；https://github.com/embeddings-benchmark/mteb/blob/d23207f67b73b4d39405a980747089dafd1275ad/mteb/_evaluators/retrieval_metrics.py#L25-L50 旧版 `mrr`；https://github.com/embeddings-benchmark/mteb/pull/5136 修复说明与回归测试。

## 调查记录

### 固定材料与查重

调查对象是 MMTEB v4（arXiv:2502.13595v4）纳入的 WebLINX 候选重排任务。关联任务论文固定为 WebLINX v2（arXiv:2402.05930v2）。开工前已在最新 `origin/main` 56d0d06 上同时检索本地 `data/cases/*.json`、`submissions/`、在线 `registry.json` 和全量 GitHub PR。按论文标题关键词、两个 arXiv ID、`embeddings-benchmark/mteb` 与 `McGill-NLP/WebLINX`、`WebLINX`、`MMTEB`、`CandidatesReranking`、`mrr_at_10`、`MRR tie`、`constant scorer` 逐项检索，四处均为零命中。完整记录见 [evidence/dedup-proof.txt](evidence/dedup-proof.txt)。

### 论文与代码路径

MMTEB v4 附录 B.3 把 WebLINXReranking 定义为从 WebLINX 派生的 HTML 候选重排任务，附录 H.2 的 Table 12–13 将它列入 MTEB(Multilingual)。MTEB 固定提交 `d23207f67b73b4d39405a980747089dafd1275ad` 的任务文件第 5–27 行声明六个评测 split，并把 `main_score` 设为 `mrr_at_10`。同一提交 `mteb/_evaluators/retrieval_metrics.py` 第 25–50 行的 `mrr` 先取每个 query 的 `doc_scores`，以 `key=lambda item: item[1]`、`reverse=True` 排序，再截取前 `k_max` 个候选。Python 稳定排序在同分时沿用输入顺序。

对于每个 query，代码从 qrels 中保留 grade 大于 0 的文档，扫描前 `k` 项，遇到第一项相关文档就 `break` 并记 `1/(rank+1)`。没有静默过滤分数相同的候选，也没有跳过缺失 qrels 的 query，缺失键会直接报错。见证脚本用一个 query、k=10 和全部候选都在 qrels/results 中的输入，因而不触发任何过滤或异常分支。

### 最小反例与正常对照

`evidence/verify_weblinx_mrr.py` 是本次原创标准库脚本。它分别实现旧版的分数排序和 PR #5136 的 `(score, doc_id)` 降序排序，保留固定 qrels 和结果输入。三候选全同分、正例 `d_a` 先插入时，旧版为 1.0，固定排序为 1/3。把候选扩展为 `d_a` 加 `d_b` 到 `d_k` 共 11 项时，固定排序把正例放到第 11 位，所以 MRR@10=0 且二元 nDCG@10=0。交换三候选的插入顺序后旧版降为 1/3，固定排序保持 1/3。分数改成 1.0、0.5、0.4 的正常对照中两种实现都为 1.0。

脚本支持 `--upstream <path>`。它先核对固定文件 SHA-256，再只从文件 AST 提取 `mrr` 函数执行，不复制或导入第三方包。对旧提交文件实跑得到 1.0，对 PR #5136 合并提交文件实跑得到 1/3。结果和哈希见 [evidence/upstream-run.log](evidence/upstream-run.log)、[evidence/verification-local.json](evidence/verification-local.json) 与 [evidence/sources.json](evidence/sources.json)。本地表单的三步切换、复制回读和遮蔽论文名复核见 [evidence/interactive-card-record.md](evidence/interactive-card-record.md)。

### 反向验证、修复与适用边界

MTEB Issue #5092 公开记录了常量打分器在 WebLINXCandidatesReranking 上得到 `mrr_at_10=1.0` 的现象，维护者确认是稳定排序的并列处理问题。PR #5136 将排序键改为 `(score, doc_id)` 并加入插入顺序独立性与 pytrec_eval 对照测试。修复后的代码路径与最小反例一致。

这个证据支持一个有限的代码结论：固定旧版在同分时的 MRR 不是输入顺序不变的指标实现。它不支持估计 MMTEB 表 2 或排行榜中任何具体模型的改动幅度，也不判断模型是否真的产生了同分。若实际模型分数全都不同，或正例并不受插入顺序影响，旧版与修复版可以相同。要判断历史结果影响，需要保留原模型、数据 revision、六个 split 和推理配置，用修复版重新评测。

### 许可、调查方式与未做项

本目录的原创脚本、说明、查重记录和结构化复算结果按 [MITNC-1.0（No Claude）](../../LICENSE) 与 [DATA-LICENSE.md](../../DATA-LICENSE.md) 的二分规则提供，详见 [evidence/LICENSE.txt](evidence/LICENSE.txt)。第三方论文、数据和代码只保留固定 HTTPS、提交、位置与 SHA-256，不复制上游源码。未下载或重发布 WebLINX 数据，未重跑任何模型或完整六 split，未改变公开排行榜，也未发起外部 PR。命令验收与基线测试差异见 [evidence/validation-status.txt](evidence/validation-status.txt)。

本调查由当前 Codex（GPT-6.3 Astra）使用公开论文、公开仓库和公开 GitHub 讨论完成，没有调用 Claude，与论文作者、MTEB 维护者或模型提供方无利益关系。见证脚本、固定版本与查重结果均留在本目录，供操作者亲阅确认。
