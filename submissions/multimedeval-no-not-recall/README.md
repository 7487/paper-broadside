# MultiMedEval VQA 闭合题评分复核

## 一句话标题

医学 VLM 评测器把单独“not”当成“no”通过

## 一分钟读懂

这篇医学视觉问答评测把答案拆成词，再用召回率判断回答是否正确。论文写明，闭合题的召回率至少要到 0.5。固定版本的公开实现却把金标准“no”扩成“no”和“not”，再用 0.4 作门槛。因此只回答“not”时，代码把它算作通过，按论文规则则应失败。这个最小反例只说明评分路径不一致，不能单独推出论文表格或模型排名改变。

## 原说法

论文第 4 页规定，VQA 闭合题的正确答案与预测答案按词集合计算召回率，召回率至少 0.5 才计对；开放题门槛为 0.75。

## 动手核对

设金标准是“no”，模型只输出“not”。按论文规则，交集为空，召回率是 0/1。再看固定提交中的 `VQA.evaluate`，它先把金标准扩成 `{no, not}`，再计算 1/2，并用 0.4 比较。两种规则各自判一次。

## 核对结果

标准库见证脚本直接执行固定上游函数。`no` 对 `not` 时，上游 `closedQuestionsAccuracy=1.0`，论文规则为 0。`no` 对 `no`、`yes` 对 `yes`、错误的 `yes`、空输出，以及开放题 0.75 边界和低于边界的对照均与预期一致。

## 证据边界

这证明一个可触发的代码路径差异，不证明真实存档中出现了“not”单词，也不估计总分或排名变化。作者可能是想容纳“not present”一类回答。要判断发布结果受影响多少，还需取得逐题输出并按论文规则重算。

## 来源定位

https://raw.githubusercontent.com/mlresearch/v250/main/assets/royer24a/royer24a.pdf MIDL 2024 论文第 4 页（PDF 页 4，印刷页 1313），VQA 召回率门槛与表 3
https://github.com/corentin-ryr/MultiMedEval/blob/d9ac283f5ad989d4f78b709f7076f432de4aa69e/multimedeval/task_families.py 固定提交 d9ac283f5ad989d4f78b709f7076f432de4aa69e，`VQA.evaluate` 第 184–194 行

## 调查记录

目标是 MultiMedEval 医学多模态 VLM 评测工具，论文最终版对应 arXiv:2402.09262。四重查重见 [evidence/dedup-proof.txt](evidence/dedup-proof.txt)，对本地 cases、submissions、在线 registry 和全部 GitHub PR 均为零命中。

固定上游文件的 SHA-256 是 `730d31bf36e592cee7783804491f081df3718eacc357b890a8c3402e92575ab5`。见证脚本 [evidence/verify_multimedeval.py](evidence/verify_multimedeval.py) 只用 Python 标准库，运行时解析并执行上游 `VQA.evaluate`，不复制第三方源码。它覆盖最小反例、正常 yes/no、错误答案、空输出、开放题 0.75 边界、低于边界和开放题跳过闭合指标。实跑日志和结构化结果分别在 [evidence/upstream-run.log](evidence/upstream-run.log) 与 [evidence/results.json](evidence/results.json)。

正文、见证脚本、日志、文本附件按仓库 `LICENSE` 的 MITNC-1.0（No Claude）提供。`results.json`、`sources.json` 和其他原创结构化元数据按 `DATA-LICENSE.md` 的 CC BY 4.0 提供。第三方论文与代码只保留固定 HTTPS 链接和哈希，不重新授权。完整声明见 [evidence/LICENSE.txt](evidence/LICENSE.txt) 与 [evidence/sources.json](evidence/sources.json)。

分享卡在 [evidence/share-card.txt](evidence/share-card.txt)。已在本地 Astro `/contribute/` 页面完成“原说法 → 动手核对 → 揭晓结果”三步切换、复制证据卡（975 字）及遮蔽论文名后的可读性复核，详见 [evidence/interactive-card-record.md](evidence/interactive-card-record.md)。AI 仅用于整理公开材料、编写标准库见证脚本和复算，未使用 Claude，也未重跑模型或访问受限数据。
