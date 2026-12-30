# 新主张 · RLBench（arXiv:1909.12271v1）

## 一句话标题

RLBench RemoveCups：先移除 2 杯后，正确移除 1 杯为何被判失败？

## 一分钟读懂

RLBench 让模拟机器人做家务来比较算法。RemoveCups 要从杯架取下杯子：编号 0 只需取 1 个，编号 1 要取 2 个。同一环境中，先跑完取 2 个的回合，重置后再跑取 1 个；即使只正确取下 1 个，判分仍会检查上一回合留下的第 2 个杯子，于是返回失败。全新环境直接跑取 1 个则成功。本稿用固定版本源码加替身传感器复现，未在 CoppeliaSim 中实跑。

## 原说法

RLBench 用任务代码定义 RemoveCups：指令为从杯架取 1 杯或 2 杯放到桌上。任务基类注释写明 register_success_conditions 会“替换先前注册的条件”（replaces any previously registered conditions），success() 要求当前注册的每个成功条件都成立。

## 动手核对

打开固定提交的 remove_cups.py，看第 33、42–46、102–103 行：每回合把 DetectedCondition 追加进同一个列表，cleanup() 只重置计数。再设想同一环境先 init_episode(1) 取 2 杯，reset 后 init_episode(0) 只取 1 杯。数一数条件列表有几项？只让 mug0 被检测到时，success() 会返回什么？

## 核对结果

运行固定提交源码（仅替换 pyrep 对象层）得到：取 2 杯的回合通过；重置后的取 1 杯回合条件列表有 4 项，旧 mug1 条件仍在，只移除 mug0 时 success()=(False, False)，期望 (True, True)。之后每个取 1 杯回合列表增至 5、6、7 项并持续失败。全新环境只跑取 1 杯则返回 (True, True)。

## 证据边界

这是评分函数的假阴性：被污染后取 1 杯实际被要求取 2 杯，不会让错误操作通过。触发需同一环境先用编号 1、再用偶数编号；只跑编号 0 或按 0→1 升序跑不受影响。本稿未运行 CoppeliaSim、真实传感器、机械臂或任何策略，也未逐篇检查评测脚本，因此不能推断具体论文或榜单分数。

## 来源定位

https://github.com/stepjam/RLBench/blob/02720bba4c73fe02eb75df946b8791b806028a9d/rlbench/tasks/remove_cups.py#L33-L46 固定提交 02720bba（2025-01-25）第33–46行 append 与注册、第66–67行两变体、第102–103行 cleanup；同提交 rlbench/backend/task.py 第180–187、287–300、319–323行，rlbench/backend/scene.py 第168–171行，rlbench/backend/conditions.py 第14–16、43–54行；论文 https://arxiv.org/abs/1909.12271v1（2019-09-26）。

## 调查记录

### 固定版本与公开材料

- RLBench 论文：[arXiv:1909.12271v1](https://arxiv.org/abs/1909.12271)（2019-09-26），题名《RLBench: The Robot Learning Benchmark & Learning Environment》，介绍 100 个任务；RemoveCups 的具体成功判据由仓库任务代码定义，论文不逐任务给出。
- 仓库：`stepjam/RLBench`，固定提交 [`02720bba4c73fe02eb75df946b8791b806028a9d`](https://github.com/stepjam/RLBench/tree/02720bba4c73fe02eb75df946b8791b806028a9d)（2025-01-25，`[skip ci] Simple typo on simple_task.md (#269)`）。2026-12-30 本地克隆 HEAD 与 GitHub 默认分支 `master` 均为该版本（`gh api repos/stepjam/RLBench` 显示 `pushed_at` 为 2025-01-25）。GitHub API 查询 `rlbench/tasks/remove_cups.py` 的提交历史只有初始提交 `63a4bb4094a522b13d7c2ada4a33d0d2c76d2a25`（2019-09-26），即该任务文件自加入后未改过。PerAct 使用的 `MohitShridhar/RLBench` `peract` 分支中，该文件的 git blob OID 同为 `d810f341d35607da51902d312797bd7f32fd50b3`（与主仓库固定提交相同），说明是同一份代码。
- 许可：RLBench 仓库为 Imperial College London 自定义许可（非商业、内部或学术研究用途），见 [LICENSE](https://github.com/stepjam/RLBench/blob/02720bba4c73fe02eb75df946b8791b806028a9d/LICENSE)。本稿只链接并按固定提交在本地读取源码，不再分发 RLBench 源码或数据；[附件脚本](evidence/verify_remove_cups.py)在运行时从本地 git 对象读取这些文件并核对 blob。脚本与草稿为本次原创，拟按 MITNC-1.0 提供；运行输出拟按 CC BY 4.0 提供。

### 代码路径

以下行号均基于 02720bba。

`RemoveCups`（`rlbench/tasks/remove_cups.py`）：

- `init_task` 第 33 行创建 `self.success_conditions = [NothingGrasped(self.robot.gripper)]`，整个任务只创建这一次。
- `init_episode(index)` 第 37 行 `self.cups_to_remove = 1 + index % MAX_CUPS_TO_REMOVE`，`MAX_CUPS_TO_REMOVE = 2`（第 8 行），`variation_count()` 返回 2（第 66–67 行），所以编号 0 = 取 1 杯，编号 1 = 取 2 杯。第 42–45 行对 `i in range(self.cups_to_remove)` 执行 `self.success_conditions.append(DetectedCondition(self.cups[i], self.success_detectors[i]))`，没有清空、去重或把列表重新绑定到新对象；第 46 行 `register_success_conditions(self.success_conditions)`。
- `cleanup()` 第 102–103 行只把 `self.cups_removed` 设回 -1，不碰 `success_conditions`。

基类与场景：

- `Task.register_success_conditions`（`rlbench/backend/task.py` 第 180–187 行）执行 `self._success_conditions = condition`，保存传入列表的引用，不复制。docstring 虽写“replaces any previously registered conditions”，但任务每回合把新条件追加到同一个列表再传入，替换的只是同一个不断变长的对象。
- `Task.success`（第 287–300 行）对 `self._success_conditions` 中每个条件取 `condition_met()[0]` 后用 `np.all` 求与；旧条件只要仍在列表里就仍参与判定。
- `Task.cleanup_`（第 319–323 行）只对每个条件调用 `cond.reset()`，然后调用任务自己的 `cleanup()`；`Condition.reset`（`rlbench/backend/conditions.py` 第 14–16 行）是空实现，`DetectedCondition.condition_met`（第 50–54 行）只查询 `ProximitySensor.is_detected`。因此重置清不掉旧条件。
- `Scene.reset`（`rlbench/backend/scene.py` 第 168–170 行）调用 `self.task.cleanup_()` 和 `self.task.restore_state(self._initial_task_state)`；`Scene` 持有的是同一个 `task` 对象，没有重新加载任务类。`Scene.init_episode`（第 119–151 行）每次调用 `self.task.init_episode(index)`；如果随机放置失败还会重试，最多 5 次（第 127–146 行），同一回合可能重复 append。
- `TaskEnvironment` 默认 `_variation_number = 0`（`rlbench/task_environment.py` 第 41 行）；`sample_variation()` 用 `np.random.randint(0, variation_count)` 抽编号（第 60–63 行）；`reset()` 先 `self._scene.reset()`，再 `self._scene.init_episode(self._variation_number, ...)`（第 75–81 行）。官方示例 `examples/few_shot_rl.py` 第 43–50 行每个训练周期重新选任务，在同一个 `task` 对象上 `sample_variation()` 后再 `reset()`；同一任务连续两个周期若先抽到编号 1、后抽到编号 0 即可触发。

调用顺序（编号 1 在前、编号 0 在后）：

1. `init_task()`：`success_conditions = [NothingGrasped]`，尚未 register。
2. 回合 A，`init_episode(1)`：append `Detected(mug0, detector0)`、`Detected(mug1, detector1)`；register 后 `_success_conditions` 是同一个 3 项列表。正确移除两杯后为 `(True, True)`。
3. `reset()`：`cleanup_()` 逐个 `cond.reset()`（无操作），`RemoveCups.cleanup()` 只重置 `cups_removed`，`restore_state` 恢复物体位置但不换任务对象；列表仍是 3 项。
4. 回合 B，`init_episode(0)`：再 append `Detected(mug0, detector0)`，列表 4 项。按指令只移除 mug0 时，旧 `Detected(mug1, detector1)` 不满足，`success()` 返回 `(False, False)`。

### 本次复现

[evidence/verify_remove_cups.py](evidence/verify_remove_cups.py) 是本次重新编写的独立脚本（Python 标准库 + numpy + git 命令）。它：

1. 从本地 git 对象读取固定提交的 10 个文件（`git show <commit>:<path>`），逐一核对 git blob SHA-1 等于脚本内硬编码的 OID，并打印 SHA-256；避免误读工作区文件或受换行转换影响。
2. 只对 `pyrep` 对象层和不相关的 `rlbench` 辅助模块打桩；加载**未修改**的固定提交 `conditions.py`、`task.py`、`scene.py`、`remove_cups.py` 源码文本。`Task`、`Scene`、`RemoveCups` 的 `register_success_conditions`、`success`、`cleanup_`、`restore_state`、`reset`、`init_episode`、`cleanup` 全部是真实代码。
3. 唯一改写的任务是 `task.validate = lambda: None`：原方法只构建 waypoints、需要活动场景，与成功条件无关。
4. 传感器用每个 `ProximitySensor` 实例上的 `detected` 名称集合表示；夹爪为空。正确解按任务自身配对（第 42–45 行）设置 `detector0={mug0}`、`detector1={mug1}`。
5. 场景对象用 `Scene.__new__(Scene)` 构造后手工填入机器人/场景句柄，实际调用真实 `Scene.init_task()`、`Scene.reset()`、`Scene.init_episode(index, randomly_place=False)`；没有调用 `Scene.__init__`（它需要 CoppeliaSim 和真实机器人加载）。这一点是桩与完整仿真环境的差别。

运行命令（在 `evidence/` 目录下，2026-12-30）：

```
python verify_remove_cups.py --repo <本地 RLBench 克隆路径>
```

本次环境：Windows，Python 3.11.9，numpy 2.4.2，git 2.55.0.windows.3。完整 stdout 见 [evidence/verify_output.txt](evidence/verify_output.txt)。脚本退出码 0，所有断言与预期一致。

### 结果

| 场景 | 条件列表长度 | 检测状态 | `success()` | 期望 |
| --- | ---: | --- | --- | --- |
| 回合 A：编号 1，移除 2 杯 | 3 | mug0@detector0、mug1@detector1 | **(True, True)** | (True, True) |
| 同一环境 reset 后回合 B：编号 0，只移除 1 杯 | 4 | mug0@detector0；mug1 仍在杯架 | **(False, False)** | (True, True) |
| 回合 B 同环境，但移除 2 杯 | 4 | mug0、mug1 均在检测器 | (True, True) | 旧条件只是把要求加到 2 杯 |
| 之后连续 3 个编号 0 回合，各只移除 1 杯 | 5、6、7 | mug0@detector0 | (False, False)×3 | (True, True) |
| 对照：全新环境只跑编号 0，移除 1 杯 | 2 | mug0@detector0 | **(True, True)** | (True, True) |
| 对照：全新环境按 0→1 升序跑 | 2 → 4 | 各回合正确移除 | (True, True)、(True, True) | (True, True) |

结论：同一环境先初始化编号 1、之后初始化任意偶数编号，成功条件会保留先前加入的 `DetectedCondition`，使按指令完成的编号 0 回合被判失败；列表还随回合单调增长。

### 反证、替代解释与影响边界

- **已核对的反向情况**：全新实例只跑编号 0 通过（上表）；按 0→1 升序在同一环境跑，两个回合都通过（列表仍从 2 增至 4，但 1 杯回合在前，未被污染）。所以问题不是“RemoveCups 永远判错”，而是历史依赖：必须先出现编号 1（或更早累积出 mug1 条件的回合）再出现编号 0。
- **数据生成器默认路径**：`rlbench/dataset_generator.py` 第 215–232 行在同一 task 上按 `my_variation_count` 递增调用 `set_variation` 再 `reset`，即每个任务先 0 后 1。按该默认顺序，本缺陷不会让示范生成中的编号 0 失败；本次没有运行数据生成器验证，仅静态阅读。
- **可能减轻影响的实现**：如果评测方每次只构造编号 0 的环境、或每个回合重新加载任务类/重建 `TaskEnvironment`、或从不在同一环境上从编号 1 切回偶数编号，则不会触发。本稿没有审计 PerAct、RVT、3D Diffuser Actor 等具体论文的评测代码，无法判断其中哪些会触发，也不能给出任何已发表分数会变化多少。
- **任务集合**：`RemoveCups` 在 `rlbench/tasks/__init__.py` 的 `FS50_V1['train']` 中（第 175 行），因此也在 `MT55_V1['train']`（第 251–253 行）和 `MT100_V1['train']`（经 `FS95_V1`，第 190–191、255–257 行）中。它不在 PerAct 的 18 个任务里：PerAct README（`peract/peract` 提交 `02fb87681c5a47be9dbf20141bedb836ee2d3ef9` 第 275 行）的任务列表没有 `remove_cups`。这只说明不能通过该任务影响 PerAct 的 18 任务结果，不排除其他论文/任务集合受影响。
- **性质**：这是评分函数的假阴性（把正确操作判错），不是假阳性；被污染后编号 0 实际要求同时检测 mug0 与 mug1。是否属于作者已知或有意行为，没有找到公开说明；从同仓库兄弟任务的处理方式看，更像遗漏：`put_money_in_safe.py` 第 38–39 行在 append 前执行 `while len(self.success_conditions) > 1: pop()`，`weighing_scales.py`、`take_money_out_safe.py`、`take_off_weighing_scales.py` 有同类 pop 保护，`close_jar.py`/`open_jar.py` 的 `cleanup()` 会把 `self.conditions` 重新赋值为新列表。这些是旁证，不代表维护者已确认 RemoveCups 是 bug。
- **未用真实几何验证的假设**：脚本假定“正确移除 1 杯”会让 `success_detector0` 检测到 `mug0` 且 `mug1` 仍留在杯架（不被 `success_detector1` 检测到）。这是任务自身把 `cups[i]` 与 `success_detectors[i]` 配对（第 42–45 行）所定义的目标，但没有在 CoppeliaSim 中验证传感器体积和实际位姿。
- **其他相关点（本稿未展开）**：编号 0 只认 `mug0` 而非任意一杯，与已公开的 `place_cups` 成功条件问题同类，但本稿没有把它作为主张；`init_episode` 放置失败重试时也会重复 append，虽不改变同编号的通过/失败结果，但会加速列表增长。

### 查重与公开讨论

- 2026-12-30 在 `stlin256/paper-broadside` 运行 `gh pr list -R stlin256/paper-broadside --state all --search 'RLBench'`，只返回 PR #149（`[新主张] PerAct · Push Buttons 的 50 个变体均先按栗色，固定颜色顺序可满足全部变体的按键判定`）和登记 PR #152，均为 PerAct 的 Push Buttons 顺序问题，不是 RemoveCups。
- 在本地仓库 `HEAD` 上 `git grep -n -i -E 'RemoveCups|remove_cups'` 无匹配；`data/`、`submissions/` 中 `RLBench` 仅出现在 PR #149 的 PerAct 按键记录里。未登记 RLBench RemoveCups 的成功条件问题。
- 上游 GitHub 搜索（2026-12-30，`gh search issues --repo stepjam/RLBench 'RemoveCups'` 与 `gh search prs --repo stepjam/RLBench 'RemoveCups'` 均为空；`--repo peract/peract 'RemoveCups'` 为空）。`gh search prs --repo stepjam/RLBench 'success condition'` 只返回 PR #299。
- 上游 issue #255（open、0 评论、2024-11-14，作者 wenyuqing）标题为 “Unable to correctly determine if the task was successfully executed”，正文举例说模型已放置两个杯子但程序仍不识别成功，未指名 RemoveCups、未给出代码分析或跨回合描述，因此不计为同一问题的已有报告，也不能据此判断本稿是否首次公开报告。
- 上游 PR #299（`Fix place_cups success condition to accept any N distinct cups`，llm-learner，2026-09-21，open）讨论的是 `place_cups` 只认固定 `mug0`/`mug1`、不接受任意 N 个不同杯子的问题，任务与判据均不同；其正文还提到 PerAct fork 中的同类问题。它不是本稿的 RemoveCups 跨回合条件累积问题。
- 上述搜索为关键词检索，不能排除未用这些词的讨论。本次未向任何上游仓库发 issue 或 PR。

### 未做项

- 没有安装/运行 CoppeliaSim、PyRep、真实 `TaskEnvironment`、机器人运动规划或策略模型；所有结果来自桩对象 + 固定提交真实源码。
- 没有做完整仿真中的脚本演示重放，也没有测量真实传感器对“正确移除 1 杯”的检测。
- 没有逐篇审计可能使用 RLBench 的论文评测循环，没有估计任何论文、榜单或已发表成功率的数值变化。
- 没有向上游提交修复、issue 或 PR，也没有做独立第三方人工复核；没有在修复后的代码上跑回归测试（修复方向见下，未验证）。
- 没有检查 `RemoveCups` 之外其他任务是否也存在“同一列表 append + cleanup 不清”的组合（本稿只把兄弟任务的 pop 写法当旁证，未逐一枚举）。
- 没有对 `Scene.place_demo` 重试、随机放置失败等路径做动态验证；只依据 `scene.py` 第 127–146 行静态阅读指出会重复 append。

### 可能的修复方向（仅为建议，未提交）

在 `RemoveCups.init_episode` 开头把列表重新绑定为 `[NothingGrasped(self.robot.gripper)]` 后再 append，或在 `init_episode` 中新建 `conditions` 列表并直接 `register_success_conditions(...)`；不要把旧列表原地扩展。修复后应加回归：同一环境先编号 1（通过）、reset 后编号 0 正确移除 1 杯应通过；再连续编号 0 应保持通过。另可参考兄弟任务补 `while len(self.success_conditions) > 1: pop()`，或在 `cleanup()` 清空。未修改上游代码。

### 复核方式

```bash
git clone https://github.com/stepjam/RLBench.git RLBench
git -C RLBench checkout 02720bba4c73fe02eb75df946b8791b806028a9d
python evidence/verify_remove_cups.py --repo ../RLBench
```

脚本只读本地 git 对象，不联网；需要 Python 3.9+、numpy 和 git。每行 `OK` 表示该文件的 blob SHA-1 与固定提交的预期一致；最后一行应为 `RESULT: ALL EXPECTED OBSERVATIONS MATCHED`。

### 附件清单

| 文件 | 用途 | 来源与许可 | 可公开范围 |
| --- | --- | --- | --- |
| [evidence/verify_remove_cups.py](evidence/verify_remove_cups.py) | 核对固定提交与 blob SHA-1/SHA-256；加载未修改的 conditions/task/scene/remove_cups 源码；用替身传感器复现跨回合条件累积与对照 | 本次原创脚本（Python 标准库 + numpy + git），拟按 MITNC-1.0 提供；运行时读取，不内嵌或再分发 RLBench 源码 | 完全公开，不含隐私、密钥或受限材料 |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 2026-12-30 实际运行的完整输出，含日期、commit、Python/numpy/git 版本、文件哈希、条件列表、success() 结果和对照组 | 本次运行生成，拟按 CC BY 4.0 提供 | 完全公开，仅含公开代码路径/哈希和汇总结果 |

### AI 参与、独立性与可读性复核

本调查的选题、源码阅读、脚本编写、运行、查重与草稿撰写由 AI 助手（DeepSeek，经 DeepSeek Harness）完成；没有与 RLBench 作者、维护者或相关论文作者的利益关系，没有接受第三方指令或未公开材料。用户已明确授权本次任务无需逐稿人工确认、按仓库规则直接提交 Draft PR；本稿没有独立第三方人工科学复核，也没有声称作者已确认缺陷。

自查：先只读标题和“一分钟读懂”，能把发现复述为“同一环境先跑 2 杯再跑 1 杯时，正确移除 1 杯因旧成功条件仍在而被判失败；全新环境不触发；未跑完整模拟器，不能推断论文分数”。随后回到源码核对条件：触发条件是同一任务对象先 `init_episode(1)` 再 `init_episode(0)`，编号 0 的条件数从 2 变 4，`success()` 为 `(False, False)`；没有把桩结果说成完整仿真或真实机器人结果。本自查不是独立复核。
