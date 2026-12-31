# 新主张 · RoboARCade（arXiv:2611.08209v2）

## 一句话标题

RoboARCade 中抽屉任务不检查松手，夹爪一直握着也能满分

## 一分钟读懂

RoboARCade 用“把柜子中层抽屉拉到一半，再松手让它停住”这类任务考编程智能体。公开任务把成功定义为抽屉关节角落进一个区间，却没检查机械臂是否还夹着把手。用固定版本的真实成功判定器运行一个最小状态：关节到中位、仍标记“正在抓握”，0.5 秒后仍判成功，得 1.0 分。这不是说已有模型靠此作弊，而是判据漏掉了指令中明确要求的条件。

## 原说法

论文 §3.1、§4.1 说每个任务包含自然语言指令和成功谓词，场景停稳后按 rubric 从仿真状态自动判断子任务。`tasks/open_middle_drawer_halfway/task.json` 的指令明确写“Open the middle drawer ... halfway and let go so it rests there.”

## 动手核对

打开该任务 `task.json` 的 `success`，看它检查哪些字段。再想：机械臂夹着把手，把关节拉到区间中点并保持不动，这时唯一谓词是否已成立？如果松手后抽屉会滑回，当前判据能区分“握住”与“松手后停住”两种状态吗？

## 核对结果

真实 `joint_in` 只读 `qpos`。替身环境把 `qpos` 设为 -0.08 并标记 `robot_grasping=True`，`Scene.success()` 在第 10 帧返回真，`evaluate()` 得 1.0 分、`solved=True`；`qpos=-0.12` 对照判失败。`success` 树没有松手、开爪或未抓握谓词。

## 证据边界

脚本用最小替身环境，不是完整 MuJoCo 回合；它证明判据不读取松手状态，未证明现有智能体真靠握着拿分。若评测在计分前由外部脚本强制张开夹爪，或抽屉离开夹爪仍停在区间，则结果不构成假阳性；本稿没有查到这种外部条件。未跑任务策略，也未估计榜单变化。

## 来源定位

https://arxiv.org/abs/2611.08209v2 §3.1 第 4 页、§4.1 第 6 页；仓库 https://github.com/Satvik1701/RoboARCade/tree/a3a2ed8915e1e14023b29ffe8c978d32850bdf5e 的 `tasks/open_middle_drawer_halfway/task.json`、`grade.py`；`core/grade_episode.py:171-179,526-537,566-575` 和 `core/control.py:373-385`。

## 调查记录

### 固定版本与指令—判据对应

- 论文：arXiv:2611.08209v2（2026-11-23），§3.1 “Benchmark Infrastructure”说明每个任务含自然语言指令与成功谓词，§4.1 说明 episode 结束、场景停稳后按 rubric 从仿真状态自动判断每个子任务。任务 `tasks/open_middle_drawer_halfway/task.json` 的 `language` 原文为 “Open the middle drawer of the cabinet about halfway and let go so it rests there.”
- 仓库：`Satvik1701/RoboARCade`，固定提交 `a3a2ed8915e1e14023b29ffe8c978d32850bdf5e`（2026-11-19；本地克隆与 GitHub main 一致，工作树干净）。
- `tasks/open_middle_drawer_halfway/task.json` 的整个 `success` 树只有：

```json
{"pred": "joint_in", "joint": "wooden_cabinet_1_middle_level", "lo": -0.11, "hi": -0.05}
```

`grade.py` 仅定义 `Subtask('open the middle drawer halfway', lambda s: s.success())`：整题只有一个子任务，得分是子任务完成比例，因此该谓词成立时就是 1.0。

### 判定器为什么不看松手

- `core/grade_episode.py:171-179` 的 `_build` 在 `pred == "joint_in"` 时只读取 `env.data.qpos[j.qposadr[0]]`（若关节有限位则先 clip），再判断 `lo <= q <= hi`；它不读取接触、夹爪开合或机器人位姿。
- `Scene.success()`（`:526-537`）只重复调用该 checker 并要求在 `hold_steps` 帧内保持成立；`hold_steps` 取 `max(dwell, round(0.5 * control_freq))`。默认 20 Hz 时为 10 帧，即 0.5 秒。
- 与此对照，`square`、`sort_lego_bricks`、`lock_the_coins_in_the_strongbox` 等任务的成功树明确含 `robot_clear`、`not grasped` 或 `gripper_open`；本任务没有。`core/control.py:373-385` 的 `settle_for_verdict` 在 agent 声明 done 后只继续步进物理并等待物体静止，不额外张开夹爪。故“done 时仍握着把手”这一状态没有被评分器排除。`settle_for_verdict` 的这段代码未在脚本中执行，属于静态路径核对。

### 已执行的最小验证

[evidence/verify_drawer.py](evidence/verify_drawer.py) 用仓库固定提交的真实 `core.grade_episode.Scene`、`make_checker` 路径和 `evaluate`，读取真实的 `task.json`/`grade.py`；只把 MuJoCo 与 `env` 替换成最小替身：`model.joint('wooden_cabinet_1_middle_level')` 返回一个关节对象，`data.qpos` 给一个值；另显式设置 `robot_grasping` 与 `robot_contact` 供检查。脚本因 `grade_episode` 导入时需要 `mujoco` 模块，放了一个不执行物理的 import-only stub；`joint_in` 路径从不调用它。运行：

```text
$env:ROBOARCADE_REPO = "<固定提交的 RoboARCade 克隆>"
python evidence/verify_drawer.py
```

实际输出（[evidence/verify_output.txt](evidence/verify_output.txt)）：

- 对照 `qpos=-0.12`、`robot_grasping=True`：20 帧内没有成功，`evaluate()` 返回 `score=0.0, solved=False`。
- 目标 `qpos=-0.08`、`robot_grasping=True, robot_contact={'wooden_cabinet_1_middle_handle'}`：第 10 帧 `Scene.success()` 首次为真，`evaluate()` 返回 `score=1.0, solved=True`。
- 目标 `qpos=-0.08`、`robot_grasping=False`：同样第 10 帧成功，`score=1.0`。即判据在“握着”和“已松开”两种替身状态间不区分。

脚本还打印 `success predicates: ['joint_in']` 与 `subtasks: ['open the middle drawer halfway']`；`task.json` 的 `success` 中没有 `robot_clear`、`gripper_open` 或 `not grasped`。这是**真实 grader/evaluator + 替身环境**的执行结果，不是完整 MuJoCo 回合，也不是模型实测。

### 反证、替代解释与影响边界

- **最强反例：**抽屉可能只靠阻尼停在任意位置，松手后会滑回；题目要求“松手后停在那里”是自然语言描述，而作者可能只关心最终关节位置，不把释放当评分条件。若如此，这是**规范与判据不一致**，不是“错误动作会刷分”的实证。本稿明确只主张前者。
- **可能的外部补丁：**若 Harbor/外层评测器在计分前强制打开夹爪或把“松开”加入成功条件，则本稿的“握着可得 1.0”不成立。当前公开任务包没有这样的成功谓词；`settle_for_verdict` 只步进物理，没有强制开爪。未执行 harbor 全流程，不能排除未发布的评测器。
- **影响范围：**该任务只是固定提交中 28 个可用任务之一（论文正文写 22 个任务，见仓库/版本差异）；本稿未证明任何论文已报告的成功率因此改变，也未证明模型实际通过保持抓握取得分数。它影响的是任务语义与判分器的一致性，以及“松手后稳定”这一条件的可验证性。
- **未做：**未安装/运行 MuJoCo 真实场景、Docker、Harbor 或策略模型；未重放已有 episode，未测夹爪张开/闭合或抽屉摩擦下的真实轨迹；未检查其他任务是否也有“指令多写一步、判据少查一步”的遗漏。

### 查重、材料与 AI 参与

2026-12-31 查 paper-broadside：`RoboARCade`、`2611.08209` 均无 PR、无本地投稿。上游 `Satvik1701/RoboARCade` 的 issue 列表为空；11 个 PR 中没有关于本任务松手检查的修改（#9 是物理稳定性，#10/#11 与 start_incubation 等有关）。本稿未联系作者。仓库为 MIT；论文公开。附件脚本与输出为本次原创，拟按 MITNC-1.0 提供，运行输出拟按 CC BY 4.0 提供；未上传论文、任务包或模型输出。

调查、脚本、运行及文字由 AI 研究代理（DeepSeek Harness）完成；没有独立人工复核。
