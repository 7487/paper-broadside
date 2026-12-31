# 新主张 · RDT-1B ManiSkill 评测回合终止

## 一句话标题

RDT 的公开 ManiSkill 评测脚本在失败终止后仍会再次调用 `step`

## 一分钟读懂

仓库 README 将 ManiSkill 模拟结果汇报为 250 次试验成功率，与论文的 ALOHA 真机表分属不同评测。固定脚本在 `terminated` 或 `truncated` 后仅于 `info["success"]` 为真时置 `done`。用标准库 AST 提取原循环直跑，失败终止会触发同回合二次 `step`；成功立即退出；步数上限仅在终止同时对齐动作批末时遮住该行为。此为控制流差异，不推算分数变化。

## 原说法

论文 §5.1 第 9 页 Metric and Hardware 与第 10 页表 3 给出的是 ALOHA 真机成功率定义与结果；仓库 README 第 279–287 行给出 ManiSkill 模拟表，写明每法跑 250 次（10 种子×25 次）。遇环境终止即结束当前回合是本次核查的对照规则。

## 动手核对

打开固定提交 `eval_rdt_maniskill.py` 第 109–136 行，先用单步批次测失败终止、成功终止与失败截断是否离开回合。再设合成边界测试：取样后每批 2 个动作、步数上限 1，对比首步失败终止与首步成功终止的 `step` 次数；运行 `verify_rdt_maniskill.py` 复核 9 组对照。

## 核对结果

原逻辑在成功回合调用 1 次 `step` 即结束；失败终止与失败截断均继续循环并触发第 2 次 `step`。因上限只在外层 `while` 检查，终止恰在步数上限时须同时位于动作批末才不再调用：合成测试每批 2 步、上限 1 时首步失败仍调用第 2 次，首步成功仅 1 次；每批 16 步、上限 400 时第 400 步恰与批末对齐。

## 证据边界

这只证明“终止但失败且批内仍有剩余动作或未达上限”时原循环未显式跳出。真实 ManiSkill 封装可能抛错、自动重置或另设保护，合成边界测试也不能直接推算 README 模拟表或论文真机表的成功率与排名变化，仍需在固定依赖下跑完整 250 次并核对日志。

## 来源定位

https://arxiv.org/pdf/2410.07864v2#page=9 （ALOHA 真机指标 p.9、表 3 p.10、App. H p.24）；https://github.com/thu-ml/RoboticsDiffusionTransformer/blob/cd79363a1387e8f81c7724d070ef7e45fd23150f/eval_sim/eval_rdt_maniskill.py#L109-L136 ；https://github.com/thu-ml/RoboticsDiffusionTransformer/blob/cd79363a1387e8f81c7724d070ef7e45fd23150f/README.md#L279-L287 （ManiSkill 250 次）。哈希见 sources.json。

## 调查记录

### 论文真机表与 README 模拟表区分

论文 [v2 第 9 页 Metric and Hardware](https://arxiv.org/pdf/2410.07864v2#page=9) 给出的成功率定义明确对应 ALOHA 双臂真机实验，其定量结果位于第 10 页 Table 3（实验细节见第 24 页 App. H）。本稿核查的 ManiSkill 250 次试验（10 随机种子×25 次）来自仓库 [README 第 279–287 行](https://github.com/thu-ml/RoboticsDiffusionTransformer/blob/cd79363a1387e8f81c7724d070ef7e45fd23150f/README.md#L279-L287) 的模拟基准表；“遇终止或截断即结束当前回合”是本次核查采用的对照规则。

### 代码路径与适用条件

固定文件 `eval_sim/eval_rdt_maniskill.py` 第 87、109–136 行的外层循环条件为 `while global_steps < MAX_EPISODE_STEPS and not done`，内层按取样后的动作批次执行 `for idx in range(actions.shape[0]):`（上游对 64 步预测块执行 `actions[::4, :]`，默认每批 16 步，`MAX_EPISODE_STEPS = 400`）。终止分支先断言存在 `info["success"]`，但仅在 `info["success"]` 为真时才累加 `success_count`、设置 `done = True` 并 `break`。

因此问题触发条件是：`terminated or truncated` 为真、`info["success"]` 为假，且**满足以下任一情形**：（a）当前动作批次内仍有剩余动作未执行（此时即使 `global_steps` 已达 `MAX_EPISODE_STEPS`，内层 `for` 仍会继续调用 `step`，因为步数上限只在外层 `while` 检查）；或（b）批次结束时 `global_steps < MAX_EPISODE_STEPS`。

相应地，“终止恰在步数上限发生时不再多跑”须**同时恰逢动作批次末尾**。上游默认每批 16 步、上限 400（`400 % 16 == 0`），第 400 步确实与批末对齐；但在合成边界测试中，把取样后每批设为 2 个动作、上限设为 1，首步失败终止仍会在同批内触发第 2 次 `step`，而首步成功终止因执行 `break` 只调用 1 次。

### 实跑方法与结果

`evidence/verify_rdt_maniskill.py` 仅使用 Python 标准库。它先校验固定上游文件的 SHA-256，再用 AST 提取并直接执行固定提交中的真实 `while` 循环，不复制上游源码。脚本覆盖 7 组单步批次（`batch_size=1`）对照，以及 2 组合成批内步数上限边界对照（`batch_size=2, max_steps=1`）。

复核命令：`python3 evidence/verify_rdt_maniskill.py --upstream <path-to-fixed-eval_rdt_maniskill.py> --readme README.md --json-out evidence/results.json`。

| 对照 | 批长 / 上限 | 上游原逻辑 | 独立终止参考 |
| --- | --- | --- | --- |
| 立即成功 | 1 / 4 | 1 次调用，成功结束 | 1 次调用，成功结束 |
| 普通步后成功 | 1 / 4 | 2 次调用，成功结束 | 2 次调用，成功结束 |
| 失败终止 | 1 / 4 | 第 2 次调用时报已终止错误 | 1 次调用，失败结束 |
| 失败截断 | 1 / 4 | 第 2 次调用时报已终止错误 | 1 次调用，失败结束 |
| 失败恰在上限且对齐批末 | 1 / 4 | 4 次调用后离开循环 | 4 次调用后离开循环 |
| 预算耗尽但未终止 | 1 / 1 | 1 次调用后离开循环 | 1 次调用后离开循环 |
| 成功恰在上限且对齐批末 | 1 / 4 | 4 次调用，成功结束 | 4 次调用，成功结束 |
| 合成边界：批中首步失败恰达上限 | 2 / 1 | 第 2 次调用时报已终止错误 | 1 次调用，失败结束 |
| 合成边界：批中首步成功恰达上限 | 2 / 1 | 1 次调用，成功结束 | 1 次调用，成功结束 |

完整结构化输出在 [`evidence/results.json`](evidence/results.json)，原始运行输出在 [`evidence/upstream-run.log`](evidence/upstream-run.log)。

### 反例、替代解释与未做项

最小反例只改变终止状态的 `success` 位；合成边界测试只改变取样后批长（`2`）与上限（`1`），用以核实外层 `while` 检查上限的机制。最强替代解释是 ManiSkill 外层包装在越界 `step` 时自动 reset，这需要固定依赖的实际运行日志才能分辨。本稿未安装 ManiSkill、未下载模型权重、未运行 GPU、未重算 README 模拟表或论文真机表，也未用合成边界测试推算榜单影响。

### 查重、许可证与 AI 参与

四重查重记录见 [`evidence/dedup-proof.txt`](evidence/dedup-proof.txt)。原创脚本、文档和日志按 MITNC-1.0（No Claude）提供，原创 JSON 元数据按 CC BY 4.0 提供，第三方论文、README 和代码只保留固定 HTTPS 链接与哈希，三处声明见 [`evidence/LICENSE.txt`](evidence/LICENSE.txt) 与 [`evidence/sources.json`](evidence/sources.json)。本调查由当前 Codex（GPT-6.3 Astra）完成，未调用 Claude；没有与论文作者或上游维护者的利益关系。

### 附件清单

- [`evidence/verify_rdt_maniskill.py`](evidence/verify_rdt_maniskill.py)　原创标准库见证脚本，支持 `--upstream <path>`，覆盖 9 组对照。
- [`evidence/results.json`](evidence/results.json)　正常、反例、对齐批末与合成批中边界的结构化结果。
- [`evidence/upstream-run.log`](evidence/upstream-run.log)　本次上游直跑输出。
- [`evidence/dedup-proof.txt`](evidence/dedup-proof.txt)　四重查重零命中记录。
- [`evidence/sources.json`](evidence/sources.json)　固定来源 URL、PDF 页码、SHA-256 哈希与双许可拆分。
- [`evidence/LICENSE.txt`](evidence/LICENSE.txt)　MITNC-1.0（No Claude）与 CC BY 4.0 双许可声明。
- [`evidence/share-card.txt`](evidence/share-card.txt)　本地 Astro 互动页实测复制出的独立分享卡文本。
- [`evidence/interactive-card-record.md`](evidence/interactive-card-record.md)　本地 GenUI 三步互动实测与遮蔽可读性复核记录。
