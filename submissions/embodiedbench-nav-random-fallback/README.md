# 新主张 · EmbodiedBench (ICML 2025, arXiv:2502.09560v3)

## 一句话标题

EmbodiedBench 导航：空计划为何变成随机动作却不计错误？

## 一分钟读懂

EmbodiedBench 用四个仿真环境考会看图说话的大模型做任务。以导航为例，模型若只回复空计划（没有给出任何动作），本应停下或记为无效；公开代码却随机挑一个动作继续走，错误计数仍是 0。随机一步很难走到 1 米内的目标，所以成功率变化很小；但模型有没有给出可用指令会被正常结果掩盖，重跑轨迹也可能不同。

## 原说法

论文 §4.3 说，计划失败或触发无效动作后，智能体从最新状态重新规划；附录 C 更明确：除任务完成或超过步数上限外，模型生成空计划，或单条轨迹的无效动作超过 10 次，就停止评测。

## 动手核对

打开固定提交 9be4e98 的 nav_planner.py 第235–255行。设一条20步的导航任务：前19步正常，最后一步模型只回复 {"executable_plan": []}。按这个函数，最后一步执行什么？planner_output_error 会增加吗？先记下答案再揭晓。

## 核对结果

按固定提交9be4e98，最后一步会执行随机动作：空列表分支返回随机数，valid仍为True，output_json_error不增加，也不停止。独立调用原方法显示，仅非JSON分支让该计数加1；缺字段、类型错误、空列表都加0。EBNavEnv还会把字符串等action_id再随机替换且不计数。

## 证据边界

随机动作很难命中目标：300个任务初始距目标2.515–3.000米；本稿模拟的自由空间随机游走上界仅0.1178%，不能据此说论文排名被改变。未重跑AI2-THOR或模型，也不知道已发表分数触发了几次替换。停止条件是否仅针对高层套件，原文未说明。

## 来源定位

https://github.com/EmbodiedBench/EmbodiedBench/blob/9be4e980e9cd6bcb38373cd4aab7c32724bdd401/embodiedbench/planner/nav_planner.py#L235-L255 固定提交9be4e98的EBNavigationPlanner.json_to_action第235–255行；同一提交EBNavEnv.py第252–264行、eb_navigation_evaluator.py第130–132行。论文arXiv:2502.09560v3（ICML 2025，PMLR 267:70576–70631）§4.3与附录C。

## 调查记录

### 固定版本与公开讨论

- **论文**：Rui Yang et al., *EmbodiedBench: Comprehensive Benchmarking Multi-modal Large Language Models for Vision-Driven Embodied Agents*，ICML 2025，PMLR 267:70576–70631（[PMLR 页面](https://proceedings.mlr.press/v267/yang25f.html)）。核查版本为 [arXiv:2502.09560v3](https://arxiv.org/abs/2502.09560v3)（2025-06-05）。
- **代码**：[EmbodiedBench/EmbodiedBench](https://github.com/EmbodiedBench/EmbodiedBench) 固定提交 [`9be4e980e9cd6bcb38373cd4aab7c32724bdd401`](https://github.com/EmbodiedBench/EmbodiedBench/tree/9be4e980e9cd6bcb38373cd4aab7c32724bdd401)（2026-05-30）。
- **公开讨论**：代码库已有 [Issue #49](https://github.com/EmbodiedBench/EmbodiedBench/issues/49)（2026-11-12）。维护者 [2026-11-20 的回复](https://github.com/EmbodiedBench/EmbodiedBench/issues/49#issuecomment-7032390831) 在 `9be4e98` 上确认代码行为，并说明为保持既有结果可比暂不改 `main`，欢迎在独立分支实现严格计数。**本投稿是对该公开问题的独立复核、补证与登记，不是首次发现。** 截至 2026-12-30，在 `stlin256/paper-broadside` 的 `data/cases`、PR 与 issue 中未检到 EmbodiedBench 或 arXiv:2502.09560。

### 代码路径与独立调用

- [`embodiedbench/planner/nav_planner.py#L235-L255`](https://github.com/EmbodiedBench/EmbodiedBench/blob/9be4e980e9cd6bcb38373cd4aab7c32724bdd401/embodiedbench/planner/nav_planner.py#L235-L255)：`EBNavigationPlanner.json_to_action` 对四类不可用回复都回退到 `np.random.randint(8)`，只有 `json.JSONDecodeError` 分支递增 `self.output_json_error`；空列表分支还保持 `valid=True`。
- [`embodiedbench/envs/eb_navigation/EBNavEnv.py#L238-L304`](https://github.com/EmbodiedBench/EmbodiedBench/blob/9be4e980e9cd6bcb38373cd4aab7c32724bdd401/embodiedbench/envs/eb_navigation/EBNavEnv.py#L238-L304)：`EBNavigationEnv.step` 对“不是 Python `int` 或不在 0..7”的动作再次调用 `np.random.randint(8)`，不递增任何计数器；执行后把替换后的动作写入 `info['action_id']`，该动作会作为模型自己的历史动作进入下一轮提示。维护者还指出，名称含 `qwen` 的模型在 `model.respond` 异常时 `act()` 返回的 `-2` 也会进入这条 env 回退（[`nav_planner.py#L304-L310`](https://github.com/EmbodiedBench/EmbodiedBench/blob/9be4e980e9cd6bcb38373cd4aab7c32724bdd401/embodiedbench/planner/nav_planner.py#L304-L310)）。
- [`embodiedbench/evaluator/eb_navigation_evaluator.py#L122-L134`](https://github.com/EmbodiedBench/EmbodiedBench/blob/9be4e980e9cd6bcb38373cd4aab7c32724bdd401/embodiedbench/evaluator/eb_navigation_evaluator.py#L122-L134)：外层只把 `self.planner.output_json_error` 写入 `planner_output_error`；`num_invalid_actions` 与 `num_invalid_action_ratio` 两行被注释掉。
- 对照：[`embodiedbench/planner/vlm_planner.py#L153-L179`](https://github.com/EmbodiedBench/EmbodiedBench/blob/9be4e980e9cd6bcb38373cd4aab7c32724bdd401/embodiedbench/planner/vlm_planner.py#L153-L179)：EB-ALFRED / EB-Habitat 使用的 `VLMPlanner` 对空计划返回 `-2`（空计划终止），对解析/结构错误返回 `-1` 且两个 `except` 分支都递增 `output_json_error`。同一模型输出在不同套件中的处理协议不一致。

[`evidence/verify_nav_fallback.py`](evidence/verify_nav_fallback.py) 从固定提交源码中用 AST 取出上述两个原方法，仅用桩对象替换模型、AI2-THOR 和终止相关协作方法，在固定随机返回值 `7` 作为“随机回退”哨兵后直接调用。完整输出见 [`evidence/verify_output.txt`](evidence/verify_output.txt)：

| `json_to_action` 的回复类型 | 返回动作 | `valid` | `output_json_error` 增量 |
| --- | ---: | --- | ---: |
| 非 JSON | 7（随机） | `False` | **1** |
| 缺少 `executable_plan` | 7（随机） | `False` | **0** |
| `executable_plan` 类型错误（整数） | 7（随机） | `False` | **0** |
| `executable_plan: []` | 7（随机） | **`True`** | **0** |
| 结构正确但 `action_id` 为字符串 `"3"` | `["3"]` | `True` | 0 |

最后一行进入 `EBNavigationEnv.step` 时也会变成随机动作；实测 `"3"`、`3.0`、`8`、`-1` 均被替换为随机动作并写入 `info['action_id']`，只有 Python `int` 的 `3` 原样执行。`np.int64(3)` 也会因 `type(action) != int` 被替换；正常 JSON 解析产生的是 Python `int`，它不是本投稿的主要问题。

### 数据集口径与成功率量级

脚本读取随仓库发布的 5 个 EB-Navigation 数据文件，共 300 个任务（每套 60 个）：

- 起点到目标初始距离范围 **2.515–3.000 m**（均值 2.738 m），**没有任何任务初始即在 1.0 m 成功半径内**；
- 最大 episode 步数为 20（`EBNavEnv.py:78`），成功半径为 1 m（`EBNavEnv.py:15,233`）。

为核对公开 issue 中“对成功率影响很小”的说法，脚本另做了**完全忽略墙壁和家具**的二维自由空间均匀 8 动作随机游走（20 步、每步 0.25 m、每 90° 转向、命中 1 m 即结束），300 任务 × 2000 次重复共 600,000 episodes：成功 **707 次，0.1178%**。这是乐观上界，真实 AI2-THOR 场景中有墙体阻挡，成功率应不高于此；该数字不是对任何已发表模型的重跑结果。它支持 issue 中约 0.1% 量级的判断：**随机回退对成功率的抬升很小，本问题的主体是无效输出被静默混入正常结果、错误计数系统性偏低，以及可复现性。**

若模型只输出 `{"executable_plan": []}`，全部移动都会被替换为随机动作，而 `planner_output_error` 可以保持 0，episode 文件仍会像正常评测一样记录随机动作后的有效步骤和一个正常的成功/失败结果。

### 论文描述与代码路径的差异

论文 §4.3 说计划失败或无效动作后从最新状态重新规划；附录 C 将“invalid action 超过 10 次”和“生成空计划”列为额外的停止条件。但在 EB-Navigation 中，空计划不会停止，而是随机走一步并继续；导航评测器没有累计无效动作数的字段（`num_invalid_actions` 被注释），也不会因 planner 输出不可用而终止。本记录只主张“公开评测路径与附录 C 的统一表述不一致，且无效输出被随机动作掩盖”，不推断作者主观意图。若作者说明这两条停止条件本来仅适用于高层套件，则这一子项的表述可收窄为“代码与统一描述不一致”。

### 影响范围、替代解释与修正条件

- **已确认的事实**：固定提交上的代码路径、三类未计数分支与 env 二次回退、300 个任务的起止距离、自由空间随机游走的上界均可由上述脚本复现；维护者已在 issue 中确认同一代码行为。
- **未做的实验与未知量**：未重新运行 AI2-THOR 或任何 MLLM；未获得论文各位模型评测时的原始 rollout 日志，因此**无法判断已发表的哪些模型分数实际触发了多少次回退**，也不能给出对某模型报道成功率的修正值。随机回退只应在模型输出不可用时触发；正常 JSON 输出不受影响。
- **影响范围**：对全部 EB-Navigation 任务和任何产生上述不可用回复的模型都可能发生；不能外推到 EB-ALFRED、EB-Habitat 或 EB-Manipulation，它们的 planner 处理方式不同。对总体排名的改变没有证据支持；本记录不主张论文核心结论被推翻。
- **修正判断的条件**：若作者公开带替换步数计数的原始评测日志和随机种子，或修改评测器让所有不可用输出都进入显式错误/终止路径并重新发布结果，可据此更新本记录的影响评估。

### 复核方式

```bash
git clone https://github.com/EmbodiedBench/EmbodiedBench.git
git -C EmbodiedBench checkout 9be4e980e9cd6bcb38373cd4aab7c32724bdd401
python evidence/verify_nav_fallback.py --repo ../EmbodiedBench
```

依赖 Python 3 与 `numpy`；无需 GPU、AI2-THOR 或模型权重。脚本不下载或转载 EmbodiedBench 源码，只要求本地检出固定提交后读取。重复运行自由空间模拟默认固定种子 `20261230`，可用 `--repeats` 调整重复次数。本次核查在 Windows / Python 3.11.9 / numpy 2.4.2 上执行。

### 附件清单

| 文件 | 用途 | 来源与许可 | 可公开范围 |
| --- | --- | --- | --- |
| [evidence/verify_nav_fallback.py](evidence/verify_nav_fallback.py) | 从固定提交提取原方法并复核五类 planner 回复、六类 env 动作、300 个任务距离与随机游走上界 | 本次独立编写的原创脚本（Python 标准库 + numpy），按仓库规则以 MITNC-1.0 提供；不内嵌或再分发 EmbodiedBench 源码 | 完全公开，不含隐私、密钥或受限题目 |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 在 commit `9be4e98` 上运行脚本的完整输出 | 本次运行生成；按 CC BY 4.0 提供 | 完全公开，仅含公开数据集统计与代码路径 |

### AI 参与与利益关系

本调查的选题、源码阅读、脚本编写、复算与草稿撰写由 AI 助手（DeepSeek）完成；与论文作者、EmbodiedBench 维护者无利益关系。公开 PR 前已由操作者核对正文、数据与附件并确认公开；尚未经过独立第三方人工科学复核。未验证 EmbodiedBench 仓库的再分发许可（仓库根目录未附 LICENSE，Issue #47 仍在询问许可），因此本投稿仅链接/动态读取公开源码，不再分发其源码副本。
