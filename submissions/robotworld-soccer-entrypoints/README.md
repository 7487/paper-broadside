# 支持补证 · PIR-2026-000202 · RobotWorld

## 一句话标题

RobotWorld 踢球任务同版两入口分别生成 6 秒和 20 秒命令

## 一分钟读懂

RobotWorld 让智能体操纵仿真机器人。复现踢球任务时，选哪个启动脚本会影响机器人有多少时间。论文写 300 步。我们在 10 月 7 日和 12 月 10 日两份代码上只生成命令，批量入口给 6 秒，套件入口给 20 秒。按每秒 50 步换算，前者符合论文步数。两条路径在 11 月发布 Harbor 任务包前已经并存。未实际踢球，无法据此判断成绩变化。

## 原说法

RobotWorld 论文第一版表 11 第 46 项 play-soccer 的上限为 300 步。原案件另查到公开任务包给 1000 步。早期代码是否已经能生成这两种预算？

## 动手核对

看 10 月 7 日版的两行输出。批量入口的 --sim-time 是 6.0，套件入口的是 20.0。分别乘以每秒 50 步，哪条与论文的 300 步一致？再猜一下，直接给套件入口指定 300 步能否通过？

## 核对结果

两版命令生成实测一致。批量入口给 300 步，套件入口给 1000 步，相差 700 步。套件拒绝 300 步，批量入口也拒绝 1000 步。按各自默认步数显式指定时均通过。

## 证据边界

套件可能有意采用另一套固定协议。两条命令的控制提示和代码控制选项也不同。这里只验证了命令参数，未运行仿真，无法确定原实验入口、实际终止时刻或分数影响。不能把差异归因于 11 月才改动步数。

## 来源定位

https://arxiv.org/html/2610.10409v1 附录 D.1 表 11 第 46 项。https://github.com/robotworldai/robotworld/tree/a80e4275df0fe93a0f628d3e86b4715aad663d19/environment/evaluation 及 https://github.com/robotworldai/robotworld/tree/a13423fd7440fef526a04a38ecca40d4ef44b83b/environment/evaluation 两版均查 rollouts.py 第 37–42 行、runner.py 第 126–135 行。

## 调查记录

### 新增证据与可证伪条件

2026-12-31。沿用 [PIR-2026-000202](https://stlin256.github.io/paper-broadside/cases/PIR-2026-000202/) 和 [#363](https://github.com/stlin256/paper-broadside/pull/363)。原稿已经核查 Harbor 导出逻辑。这里追问发布以前的两种启动路径，沿用同一上游来源，建议归入 robotworld-play-soccer-budget 依赖组，不增加独立复现次数。若早期两个入口给出相同预算，或相反预算可以直接互换，则相应说法不成立。

### 路径及时间线

- [10 月 7 日快照](https://github.com/robotworldai/robotworld/commit/a80e4275df0fe93a0f628d3e86b4715aad663d19) 与 [12 月 10 日快照](https://github.com/robotworldai/robotworld/commit/a13423fd7440fef526a04a38ecca40d4ef44b83b) 的下列行号相同。日期按 Git 提交记录 UTC 计，不能据此判断首次对外开放日期或实际跑分日期。
- 批量路径由 scripts/run_humanoid_soccer.sh 第 10–12、24 行选择 native 并调用 rollouts。environment/evaluation/rollout_catalog.py 第 60–64 行给出 300，rollouts.py 第 78–93、203–209 行解析并限制步数，第 37–42 行用步数除以 50。指定 1000 会超过 300。
- 套件路径读取 environment/evaluation/suites.json 第 390–402 行的 play-soccer，固定为 1000。runner.py 第 126–135 行校验显式步数，再用固定值除以 50。指定 300 会违反固定预算。
- [11 月 27 日 Harbor 合并快照](https://github.com/robotworldai/robotworld/blob/11a2da86a879a10a21e5e53bbd6524acaa617e31/tasks/play-soccer/environment/docker-compose.yaml#L65-L66) 的配置给 20.0 秒，任务清单同时保存 native_steps 300 和 horizon 1000。这里只读配置。两个入口在更早快照已可分别生成两种预算，无法从这三个时点推出唯一切换日。
- 两个入口均输出 direct 模式、seed 2、training-pitch 和 ankle-com。批量命令带 --disable-coding-control，套件命令带 --controller-notes。下游 third_party/benchmarks/humanoid_soccer/docker/run.py 第 20–48 行接收时间并传参，未运行该下游程序。未把两个入口当成只差时间的仿真实验。

### 复核

在 Linux 或 WSL、Python 3.11 以上和 Bash 下，用可信的上游 Git 副本分别检出上述 10 月、12 月快照。先读脚本及上游代码，在无凭据隔离环境中运行。下列命令从本稿目录执行，将两个路径替换为相应检出目录。

```sh
python3 evidence/check.py /path/to/oct /path/to/dec
```

脚本只从每份源码复制清单内的 26 个文件到临时目录，校验换行规范化后的 SHA-256。两个目录按参数顺序标记，脚本不检查 Git 历史，请自行核对提交。每版分别做两个默认、两个同预算、两个反向预算测试。实测 Linux、Python 3.12.16；12 个预期均满足，含 4 次预期拒绝。只调用 --dry-run，模型名为占位值，没有发起模型请求或执行生成的命令。

要对齐论文的步数，在该快照根目录用 ROLLOUTS=1 bash scripts/run_humanoid_soccer.sh run --dry-run 查看 --sim-time 6.0。完整复现还需确认原始启动记录、模型、控制开关、提示及环境。

### 附件与披露

- [check.py](evidence/check.py) 为本次编写的复核程序，拟按 MITNC-1.0 提供。
- [inputs.json](evidence/inputs.json) 为公开上游文件相对路径和规范化摘要，[result.txt](evidence/result.txt) 是本次命令测试的精简输出，拟按 CC BY 4.0 提供。未附上游源码、论文全文、素材或模型输出。
- OpenAI ChatGPT / Codex 辅助检索、定位、编程、执行、写稿与互动自检。只核读 arXiv HTML 对应表行及上游有关路径，PDF 未能读取，未通读全部补充材料。未核实作者的实际运行记录，未联系作者。个人复核及利益关系由投稿人在 PR 中另行披露。
