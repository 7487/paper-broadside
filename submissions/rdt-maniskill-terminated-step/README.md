# 新主张 · RDT-1B ManiSkill 评测回合终止

## 一句话标题

RDT 的公开 ManiSkill 评测脚本在失败终止后仍会再次调用 `step`

## 一分钟读懂

RDT-1B 的公开说明把 ManiSkill 结果写成 250 次试验的成功率。代码在每次环境返回 `terminated` 或 `truncated` 后，只在 `info["success"]` 为真时设置 `done`。我用标准库从固定提交提取这段原逻辑，给一个失败终止的最小环境，脚本会在同一回合第二次 `step`，假环境因此报错；成功回合和预算最后一步则按预期结束。这是控制流差异，尚未证明论文主表分数改变。

## 原说法

论文把成功率定义为成功试验数除以总试验数。项目 README 说 ManiSkill 每个方法跑 250 次，即 10 个随机种子、每个种子 25 次。评测脚本应把环境终止视为当前回合结束。

## 动手核对

打开固定提交的 `eval_rdt_maniskill.py` 第 109–136 行。先让环境返回 `terminated=True, info["success"]=False`，预期只调用一次 `step`。再让它返回 `terminated=True, success=True`，以及 `truncated=True, success=False`，比较三种路径是否都离开当前回合。

## 核对结果

固定提交的原逻辑在成功回合调用一次 `step` 并结束。在失败终止和失败截断的最小对照中，它各调用一次后继续循环，第二次 `step` 触发假环境的“已终止回合”错误。终止恰在步数上限发生时，这个问题被预算边界暂时遮住。

## 证据边界

这证明了代码路径在“终止但失败且尚有预算”条件下没有显式结束回合。真实 ManiSkill 封装可能抛错、自动重置或有其他保护，因此不能从假环境直接推算成功率、均值或排名变化。还需在固定 ManiSkill 版本跑完整 250 次并核对日志。

## 来源定位

https://arxiv.org/abs/2410.07864v2 §4.1 p.8、Table 3 p.9、App. H p.24；https://github.com/thu-ml/RoboticsDiffusionTransformer/blob/cd79363a1387e8f81c7724d070ef7e45fd23150f/eval_sim/eval_rdt_maniskill.py#L109-L136 固定提交 `cd79363a1387e8f81c7724d070ef7e45fd23150f` 第109–136行；项目 README 同提交第237–287行说明 ManiSkill 命令与250次试验。上游文件 SHA-256 见 `evidence/sources.json`。

## 调查记录

### 代码路径与适用条件

固定文件的循环条件是 `global_steps < MAX_EPISODE_STEPS and not done`。终止分支先断言存在 `info["success"]`，只有成功时才增加 `success_count`、设置 `done=True` 并 `break`。因此问题触发条件是 `terminated or truncated` 为真、`info["success"]` 为假、且 `global_steps` 尚未达到上限。成功路径会跳过问题。终止恰在上限的最后一步、或一直未终止而用完预算时，下一次循环不会发生，这也是结果中的边界对照。

### 实跑方法与结果

`evidence/verify_rdt_maniskill.py` 只用 Python 标准库。它先校验上游文件 SHA-256，再用 AST 提取并执行固定提交中的真实 `while` 循环，不复制上游源码。假环境提供成功、失败、截断、预算耗尽和“先普通步后成功”五类控制流。

复核命令：`python evidence/verify_rdt_maniskill.py --upstream <path-to-fixed-eval_rdt_maniskill.py> --readme README.md --json-out evidence/results.json`。

| 对照 | 上游原逻辑 | 独立终止参考 |
| --- | --- | --- |
| 立即成功 | 1 次调用，成功结束 | 1 次调用，成功结束 |
| 普通步后成功 | 2 次调用，成功结束 | 2 次调用，成功结束 |
| 失败终止 | 第 2 次调用时报已终止错误 | 1 次调用，失败结束 |
| 失败截断 | 第 2 次调用时报已终止错误 | 1 次调用，失败结束 |
| 失败恰在预算末步 | 4 次调用后离开循环 | 4 次调用后离开循环 |
| 预算耗尽但未终止 | 1 次调用后离开循环 | 1 次调用后离开循环 |
| 成功恰在预算末步 | 4 次调用，成功结束 | 4 次调用，成功结束 |

完整结构化输出在 [`evidence/results.json`](evidence/results.json)，原始运行输出在 [`evidence/upstream-run.log`](evidence/upstream-run.log)。

### 反例、替代解释与未做项

最小反例只改变终止状态的 success 位，正常对照保持相同动作和步数。最强替代解释是 ManiSkill 外层包装在越界 `step` 时自动 reset，这需要固定依赖的实际运行日志才能分辨。没有安装 ManiSkill、没有下载模型权重、没有运行 GPU、没有重算论文主表，也没有把该局部控制流差异扩大为论文总分或排名结论。

### 查重、许可证与 AI 参与

四重查重记录见 [`evidence/dedup-proof.txt`](evidence/dedup-proof.txt)。原创脚本、文档和日志按 MITNC-1.0（No Claude）提供，原创 JSON 元数据按 CC BY 4.0 提供，第三方论文和代码只保留固定 HTTPS 链接与哈希，三处声明见 [`evidence/LICENSE.txt`](evidence/LICENSE.txt) 与 [`evidence/sources.json`](evidence/sources.json)。本调查由当前 Codex（GPT-6.3 Astra）完成，未调用 Claude；没有与论文作者或上游维护者的利益关系。

### 附件清单

- [`evidence/verify_rdt_maniskill.py`](evidence/verify_rdt_maniskill.py)　原创标准库见证脚本，支持 `--upstream <path>`。
- [`evidence/results.json`](evidence/results.json)　成功、失败、截断和边界对照的结构化结果。
- [`evidence/upstream-run.log`](evidence/upstream-run.log)　本次上游直跑输出。
- [`evidence/dedup-proof.txt`](evidence/dedup-proof.txt)　四重查重零命中记录。
- [`evidence/share-card.txt`](evidence/share-card.txt)　独立分享卡文本。
- [`evidence/interactive-card-record.md`](evidence/interactive-card-record.md)　遮蔽论文名和方法名后的可读性复核记录。
