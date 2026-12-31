# 新主张 · TIFA 过滤器条件复核

## 一句话标题

TIFA 过滤器把词级 F1 为 2/3 的不一致答案留了下来

## 一分钟读懂

TIFA 用问答检查文本到图像生成是否忠实。论文 §3.2 要求选择题答案与自由回答相同，且自由回答与金答案的词级 F1 大于 0.7。固定提交的过滤器只检查选择题答案等于金答案，把阈值写成 0.6，还跳过 yes/no 的自由回答。真实题目 coco_24832 的金答案和选择题答案都是“red blue and yellow”。把自由回答明确设为“red yellow”后，上游代码算 2/3 并保留，论文规则应剔除。这证明筛选条件不同，尚未量化基准总分。

## 原说法

论文 §3.2 规定，只有选择题答案等于金答案、且自由回答与金答案的词级 F1 大于 0.7，题目才保留。TIFA v1.0 的题目由此筛选。

## 动手核对

从固定 JSON 取 id=coco_24832 的 caption、question、choices、answer。让 mcqa 返回真实 answer，让 qa 明确返回 red yellow。运行见证脚本，再把 qa 改为完整 answer、把 mcqa 改为 choices 中的错误项。

## 核对结果

上游直接运行得到 F1=2/3。当前代码用 0.6 保留该题，论文口径因 F1 不大于 0.7 且自由回答不等于选择题答案应剔除。完整回答保留，错误 mcqa 丢弃，yes/no 错误自由回答被跳过。

## 证据边界

这只证明固定过滤函数存在可触发差异。red yellow、red、no 等自由回答是明确的桩控制值，不是 UnifiedQA 日志。尚不能估计 25,829 题中受影响数量、TIFA 分数或模型排名。需逐题重跑固定 QA 才能量化。

## 来源定位

https://arxiv.org/abs/2303.11897v3 §3.2 的 QA 过滤条件。https://github.com/Yushi-Hu/tifa/blob/8e37050f44ab4ee681e4251f3c8a9d4cc86e901e/tifascore/question_filter.py 固定提交第6、31–69行。https://github.com/Yushi-Hu/tifa/blob/8e37050f44ab4ee681e4251f3c8a9d4cc86e901e/tifa_v1.0/tifa_v1.0_question_answers.json 固定提交的真实题目。提交链接与 SHA-256 见 [evidence/sources.json](evidence/sources.json)。

## 调查记录

### 目标与固定材料

本稿核查 TIFA 的文本到图像忠实度评测题目过滤器。论文 arXiv:2303.11897 v3 的 §3.2 写明保留条件是 `A_i = A_i^mc`，并且自由回答 `A_i^f` 与金答案 `A_i` 的 word-level F1 大于 0.7。固定上游提交为 `8e37050f44ab4ee681e4251f3c8a9d4cc86e901e`。

上游 `tifascore/question_filter.py` 第 6 行将 `FREE_FORM_THRESHOLD` 设为 0.6。第 49–51 行只判断 `mcqa` 是否等于金答案。第 54–55 行在金答案为 yes 或 no 时直接跳过自由回答。第 57–65 行才计算非二元题的词级 F1，并按 0.6 过滤。见证脚本只在运行时读取固定文件，不随稿复制第三方源码。

### 真实输入与实跑对照

`evidence/verify_tifa_filter.py` 只用 Python 标准库。它校验 `question_filter.py` 与 `tifa_v1.0/tifa_v1.0_question_answers.json` 的 SHA-256，使用 `runpy` 载入固定提交中的真实 `compute_prf` 和 `filter_question_and_answers`。`tqdm` 与 `word2number` 只由最小桩提供，判定函数仍是上游原函数。

每个过滤对照都从固定 JSON 读取完整字段。阈值主例是 `coco_24832` 的真实题目，问题为 `what color is the train?`，金答案和选择题答案为 `red blue and yellow`，选择项来自同一条记录。`qa` 的 `red yellow` 是明确指定的控制输出，词级 F1 为 2/3。正常对照把 `qa` 设为真实金答案。低分对照把 `qa` 设为 `red`。这两个值都不会隐式回退到正常句，也不冒充模型日志。

脚本还实跑了真实 `coco_301091` 的 yes/no 题并把 `qa` 明确设为 `no`，确认上游保留且不调用 `qa`。用同一真实记录的错误选择项测试 MC 不一致分支。把同一真实记录显式放入两次测试重复题跳过。真实 `coco_414886` 数数题用于 `word2number` 的 `two` 转换和转换失败分支。`compute_prf` 的空金答案分支单独标为函数边界测试。

运行目录可以是任意固定提交的本地检出。新建输出目录后执行 `python3 evidence/verify_tifa_filter.py --upstream <固定仓库路径> --readme README.md --json-out evidence/results.json`。本稿的实跑输出在 [evidence/upstream-run.log](evidence/upstream-run.log)，结构化结果在 [evidence/results.json](evidence/results.json)。

### 结论边界与未做项

实测只说明一个真实题目字段组合在固定过滤器中可被保留，而按论文文字应被剔除。它没有运行 UnifiedQA，没有估计其实际输出分布，也没有重算 TIFA v1.0 的总分、相关性或模型排序。可能的替代解释是发布代码有意把 0.6 作为经验阈值，或把 yes/no 视作可信的特殊类。要区分这些解释，需要作者配置、逐题 QA 输出和按论文口径的全量重算。

### 查重、许可与 AI 参与

四重查重记录在 [evidence/dedup-proof.txt](evidence/dedup-proof.txt)。已排除 LIBERO-Plus、ACT、DP3、Octo、RLBench、RoboCasa、VLABench、ForesightSafety、RDT-1B 以及 PhysioWave、MMTEB/WebLINX、MultiMedEval、PolyMath 等已有条目。本稿未写入参考仓库，不提交、不推送、不发送邮件。

原创代码与文档按仓库 LICENSE 的 MITNC-1.0（No Claude）提供。原创数据与结构化 JSON/元数据按 DATA-LICENSE.md 的 CC BY 4.0 提供。第三方论文与代码只保留固定 HTTPS 链接及 SHA-256，不重新授权。三处声明见 [evidence/LICENSE.txt](evidence/LICENSE.txt) 与 [evidence/sources.json](evidence/sources.json)。本调查由当前 Codex（GPT-6.3 Astra）完成，未调用 Claude，也没有与论文作者或上游维护者的利益关系。

### 互动卡与分享文案

分享卡在 [evidence/share-card.txt](evidence/share-card.txt)。本轮未使用外部浏览器或外部页面，由父代理通过本地 Astro `/contribute/` 预览完成表单解析、三步切换和复制文本核对，记录在 [evidence/interactive-card-record.md](evidence/interactive-card-record.md)。遮蔽论文名和方法名后，读者仍能复述“代码把 F1 为 2/3 的不一致自由回答留住，而论文阈值要求剔除”，并知道这不能推出总分或排名变化。
