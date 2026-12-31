# 新主张 · RobotWorld（arXiv:2610.10409v1）

## 一句话标题

RobotWorld 的 play-soccer：论文按 300 步评测，现行任务包给 1000 步

## 一分钟读懂

RobotWorld 让通用智能体通过工具控制仿真机器人，比较不同模型完成多少任务。论文附录把“踢足球”任务 `play-soccer` 的步数上限写为 300，网站的五次保留记录也都在第 300 步停表。现行公开任务包却告诉智能体可用 1000 步，README、测试配置和仿真命令都按 1000。用当前包重跑会多给 700 步，与论文条件不一致；这影响复现与横向比较，但不证明已发表结果算错。

## 原说法

论文 arXiv:2610.10409v1 附录 D.1 表 11 给编号 46 的 `play-soccer` 标 Limit 300；表注称每个模型—任务对只有一次评估。项目网站的 2026-10-06 结果快照里，五个模型各一条，均为 limit=300、steps=300、stop=“reached step budget”。

## 动手核对

翻到论文附录 D.1 表 11，找到编号 46 的 `play-soccer`，记下 Limit。再看固定提交 `a13423fd` 的 `tasks/play-soccer/robotworld-task.json` 和 `tests/task.json` 里的 `horizon`，以及 `instruction.md` 告诉智能体的预算。三处与论文数字相差多少？

## 核对结果

论文和五条保留记录都是 300；现行任务清单、测试配置、README、指令与 `--sim-time 20.0` 都对应 1000 步。84 个任务逐个比对，只有这一项不同。把导出逻辑里的 `fixed_protocol` 仅在内存中改成假，真实 `inventory()` 回到 300；两项正常任务 1000、500 在各来源一致。

## 证据边界

这更像发布后的协议变更，不是论文算错。作者可能有意把“World 固定协议”从 300 上调到 1000，却没有同步论文或仓库评分表。本稿未启动容器、GPU 或模型，也未重跑任务，所以不知道多给 700 步会不会改变成功，更不能把当前包的分数直接与论文表比较。

## 来源定位

https://arxiv.org/abs/2610.10409v1 论文 v1 附录 D.1 表 11 第 46 行（play-soccer，Limit 300）；仓库 https://github.com/robotworldai/robotworld/tree/a13423fd7440fef526a04a38ecca40d4ef44b83b 的 `tasks/play-soccer/robotworld-task.json`、`tests/task.json`、`instruction.md`、`environment/docker-compose.yaml`；`environment/harbor_tasks/export.py:56-58`；同提交 `docs/scoring/task-scoring.json` 仍写 `step_limit=300`。

## 调查记录

### 固定版本与来源

- 论文：arXiv:2610.10409v1（2026-10-07，v1 是本次核对版本）。使用 arXiv HTML 附录 D.1 表 11；表格由脚本重新解析，84 行任务，分页/排版转换只用于提取 `id/task/limit/profile`。
- 代码：`robotworldai/robotworld`，固定提交 `a13423fd7440fef526a04a38ecca40d4ef44b83b`（main 最新，本地克隆工作树干净），对应 2026-11-27 的 Harbor 任务包发布。
- 结果快照：[project site 数据](https://robotworldai.github.io/) 的 `data.json`（`generated=2026-10-06T02:51:43Z`，420 runs=5 模型×84 任务），保存在附件提取中。它不是论文 PDF 内的表格，但与论文表 3 的总数、表 11 的任务限制一致。
- 论文表 11 与快照的 84 个 limit 完全一致；`play-soccer` 5 条记录均 `limit=steps=300`、`score=0`、`stop='reached step budget'`。

### 当前包的实际值

固定提交中，`tasks/play-soccer/robotworld-task.json` 为：

```json
{
  "native_steps": 300,
  "horizon": 1000,
  "budget_override_reason": "Selected World fixed protocol: 20 seconds at 50 Hz; upstream CLI default is 6 seconds.",
  "validation_evidence": "soccer-probe01: 1000/1000 steps; 1001 frames; verifier reward 0"
}
```

同目录 `tests/task.json` 的 `horizon` 也是 1000，`instruction.md` 写“configured native budget is 1000 native control steps”，`README.md` 写“Evaluation horizon: 1000 control steps”，`environment/docker-compose.yaml` 的 `--sim-time` 为 `20.0`（20 s×50 Hz=1000 步）。`docs/scoring/task-scoring.json` 却仍写 `step_limit=300`，并注 `budget_source: ...sim_time=6s`，与 `native_steps=300` 一致，和 Harbor 包的 `horizon=1000` 冲突。

原因可追到两条代码：

- `environment/evaluation/rollout_catalog.py:60-64` 在 humanoid_soccer 分支把 horizon 设为 300，理由是恢复上游 6 秒／50 Hz。
- `environment/harbor_tasks/export.py:56-58` 在 suite 行标 `fixed_protocol` 时用 `suite_row['steps']` 覆盖 evaluation_steps；同文件第 132、161、203、207 行把该值写入任务/测试/启动配置。`suites.json` 中 `play-soccer` 的 `fixed_protocol` 为真、`steps` 为 1000，于是导出成 1000。

### 独立核对与正常对照

[evidence/verify.py](evidence/verify.py) 读取随附的 [paper_table11_limits.json](evidence/paper_table11_limits.json)（84 行论文表 11 提取）、[package_horizons_84.json](evidence/package_horizons_84.json)（固定提交 84 个任务包的 `horizon` 提取）、[site_play_soccer_runs.json](evidence/site_play_soccer_runs.json)（5 条项目站点记录）和 [current_package.json](evidence/current_package.json)（固定提交包字段的提取）。运行：

```text
python evidence/verify.py
```

实际输出见 [evidence/verify_output.txt](evidence/verify_output.txt)，断言：84 行、编号 46、论文 300；84 个任务逐行比较只发现一个不一致（本稿另在调查时调用了真实 `catalog()` 和 `inventory()`：前者 `native_steps=300`、`suite_row.steps=1000`，后者 `horizon=1000`；2026-12-31 输出留存在作者工作目录，未复制进附件）。5 条记录均 300/300；当前包 horizon=1000、tests horizon=1000、instruction 1000、sim-time 20 s=1000、scoring doc 300；两者不相等。两个正常对照 `tray_balancing_walk`（1000）和 `a1_front_leg_handstand`（500）在论文表、包、README、指令、catalog、inventory 全部一致。

### 反证、影响与未做项

- **最强反例：**“这是作者后来有意采用的 World 固定协议，不是错。”`budget_override_reason` 正说明如此；若是这样，问题变成“当前论文/评分文档与当前包版本不一致”，而不是论文内部算术错误。反证若能找到论文或站点把 play-soccer 记为 1000，或任务包另带 300 步硬上限，即可推翻本稿；目前两者都没找到，且 5 条公开记录全部停在 300。
- **影响范围：**只有 1/84 任务、最多 5/420 条论文记录；论文表 3 的总成功数（16/13/2/1/1）不因此改变，故不能声称论文主结论被推翻。若用当前包补跑同一任务，智能体会多 700 步；但多步数是否改变成功未知，且这会造成与论文/站点评分的不可比。
- **旁支（不主张）：**`docs/scoring/task-scoring.json` 另有 17 个任务的 `step_limit` 与论文 limit 不同（Behavior 1K 的上限、World-state 包装、CountertopCleanup 的旧 600 步）。本稿未逐项验证这些是否是合理的包装/预算语义，只把它们作为“当前仓库预算元数据并非单一来源”的背景，不将其算作本稿发现。
- **未做：**没有 Docker、GPU、模型接口或资产拉取，未运行 `play-soccer` 或其他任务，未测量 300 与 1000 步的成功率差；没有审阅作者未发布的评测配置，也没有联系作者确认版本意图。

### 查重、许可与 AI 参与

2026-12-31 在 paper-broadside 搜索 `RobotWorld`、`2610.10409`、`play-soccer` 均无 PR；登记库无 RobotWorld 案件。上游 `robotworldai/robotworld` 在固定提交没有相关 issue/PR（`gh issue/pr list` 为空；搜索关键词无匹配）。本项目包含多源 robot 资产，仓库主许可与第三方资产分离；本稿只引用公开论文表和任务配置的少量数字，不上传资产。附件脚本、提取 JSON 为本次原创，拟按 MITNC-1.0 提供；原始数字按 CC BY 4.0 的公开论文/站点来源引用。调查、脚本、运行与文字由 AI 研究代理（DeepSeek Harness）完成，未有独立人工复核或上游联系。
