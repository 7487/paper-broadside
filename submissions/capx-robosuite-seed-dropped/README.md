# 新主张 · CaP-X（arXiv:2603.22435v2）

## 一句话标题

CaP-X 七个 Robosuite 任务接收 trial 种子，却没传给场景

## 一分钟读懂

CaP-X 用反复试跑来测编程智能体能否写好机器人操作程序。为方便复现和配对比较，入口把试跑编号当随机种子传给环境；但七个 Robosuite 任务只新建了一个从未使用的随机数生成器，底层场景仍按系统熵摆放物体。于是同一个种子、甚至同一台机器重跑同一编号，会得到不同初始场景；换一个模型，也不一定是在比同一道题。本稿用固定提交的真实 `reset()` 加替身底层复现了这一点，但没有重跑 100 次评测。

## 原说法

论文 §4.1 称七个核心任务各评 100 次，并与专家程序在“相同环境与接口”下比较。公开入口 `trial.py:653` 调用 `env.reset(options={'trial': trial}, seed=trial)`，意图按试跑编号固定初始条件。

## 动手核对

在固定提交 `0743b9c` 打开 `robosuite_cube_lift.py` 的 `reset()`：它执行 `self._rng = default_rng(seed)` 后，调用的是无参 `self.robosuite_env.reset()`。再想：如果两轮都传 `seed=1`，初始方块位置由哪一个随机数生成器决定？这个新 `_rng` 在文件中被读过几次？

## 核对结果

实际模块里 `_rng` 读取 0 次，底层构造也没传 seed。用真实 Cube Lift、Cube Stack `reset()` 加替身底层：同一 seed 两次摆放不同，两个 worker 用同一 seed 也不同。仅把无参 reset 改成 `reset(seed=seed)` 后，同 seed 一致、不同 seed 不同。七个任务同此模式。

## 证据边界

每次独立随机的 100 次试跑仍是无偏蒙特卡洛估计，只是不可按编号重放，不同模型的“第 k 次”也不是配对场景；因此没有证据说论文平均数必错。LIBERO、BEHAVIOR 和真机路径未全查；本稿未运行 MuJoCo，未测成功率变化。

## 来源定位

https://arxiv.org/abs/2603.22435 论文 v2 §4.1 与附录 K.1；仓库 https://github.com/capgym/cap-x/tree/0743b9c 的 `capx/envs/trial.py:650-653`、`capx/envs/tasks/base.py:240-256`，以及 `capx/envs/simulators/robosuite_{cube_lift,cubes,cubes_restack,spill_wipe,nut_assembly,two_arm_lift,handover}.py` 的 `reset()`；固定参考 robosuite 提交 `97292732`。

## 调查记录

### 固定版本与代码路径

- 论文：arXiv:2603.22435v2（CaP-X，ICML 2026）；核对正文 §4.1 的 7 个核心任务、每任务 100 次试跑及“identical environments”表述，附录 K.1 的协议。页面/论文以本地保存的 v2 文本为准。
- 代码：`capgym/cap-x`，固定提交 `0743b9c`（2026-12-17，main；工作树干净）。
- 调用链：`capx/envs/trial.py:653` 的 `_run_single_trial` 执行 `env.reset(options={'trial': trial}, seed=trial)` → `capx/envs/tasks/base.py:240-256` 把 `seed` 传给 `low_level_env.reset`。
- 七个低层模拟器：`robosuite_cube_lift.py`（Cube Lift）、`robosuite_cubes.py`（Cube Stack）、`robosuite_spill_wipe.py`（Spill Wipe）、`robosuite_nut_assembly.py`（Peg Insertion）、`robosuite_cubes_restack.py`（Cube Restack）、`robosuite_two_arm_lift.py`（Two-Arm Lift）、`robosuite_handover.py`（Two-Arm Handover）。
- 这七个文件的 `reset(seed=...)` 均只执行 `self._rng = np.random.default_rng(seed)`，随后调用 `self.robosuite_env.reset()`（无参数）；整个模块中 `_rng` 作为读取表达式的次数为 0（仅赋值）。构造底层 `Lift/Stack/Wipe/NutAssemblySquare/TwoArm*` 时也没有传 `seed=`。
- 固定参考 robosuite `97292732`：`robosuite/environments/base.py:107,142` 在 `seed=None` 时用 OS 熵建立 RNG；`robosuite/environments/manipulation/stack.py` 的 `_reset_internal`／摆放采样（约 381–423 行）从该 RNG 抽位置。因此传入的 trial 编号没有到达实际摆放。

### 已执行的验证与对照

[evidence/verify_seed_bug.py](evidence/verify_seed_bug.py) 由两部分组成：

1. **静态 AST 扫描**七个文件：确认 `seed` 是形参、`self._rng` 有赋值、底层 `reset()` 无参、`_rng` 读取 0 次、构造器 `seed=` 参数 0 个。
2. **实际执行**从固定提交抽取的、未修改的 `reset()` 方法；用与固定 robosuite 行为一致的替身底层（`default_rng(None)` 使用 OS 熵，每次 `reset()` 从该 RNG 重新采样二维位置）。在 Cube Lift 与 Cube Stack 上各跑：
   - 同一 worker 连续两次 `seed=1`：摆位不同（应为相同）；`seed=2` 也不相同；
   - 两个替身 worker 各用 `seed=7`：摆位不同（应为相同）；
   - 仅把代码里 `robosuite_env.reset()` 改成 `robosuite_env.reset(seed=seed)` 的对照：同 seed 两次、两个 worker 均完全相同；`seed=1` 与 `seed=2` 不同。

运行方式（PowerShell）：

```text
$env:CAPX_REPO = "<本地 capgym/cap-x 固定提交克隆>"
python evidence/verify_seed_bug.py
```

实测完整输出见 [evidence/verify_output.txt](evidence/verify_output.txt)（2026-12-31；因为未播种路径来自 OS 熵，每次数值不同，但布尔结论相同；退出码 0）。脚本使用真实 `reset()` 代码，只替换底层 robosuite 的 RNG/仿真调用并抽取 AST；clone 工作区保持不变。这是**真实 `reset()` 加替身仿真**，不是完整 MuJoCo 实测。

### 反证、替代解释与影响边界

- **最强反例／限定：**每 trial 独立随机本身仍是合法的 Monte Carlo 估计；论文报告的是 100 次均值，而非同一 seed 可重放。因此本稿证明的是**种子接口失效与试跑不可配对**，不是“100 次均值必错”。如果作者用于论文的内部评测器另传了 `seed=`，或所有模型实际上由同一个固定场景/预热场景驱动，则影响只限于公开代码的复现路径；本稿未看到这种内部实现。
- **哪些路径不受影响：**`libero.py` 的 `reset()` 在 156 行附近调用 `self._env.seed(seed)`；BEHAVIOR 的 `r1pro_b1k.py` 在 301–302 行附近使用 seed。真机不受此 RNG 路径影响。本稿未运行这些路径，因此不对其正确性作额外保证。
- **可能影响：**公开的 S4 单轮和 M 系列多轮评测若按 `trial` 循环比较模型，模型 k 的 trial t 不是同一初始状态；按 trial 做配对统计或复现单条失败时会失效。未测分数变化，不能估计排名影响。
- **未做：**未安装/运行 MuJoCo 完整场景，未读取/运行 100 trials，未审计论文内部评分 log，未测不同随机种子的分数方差；未向上游提交修复或 issue。

### 查重、材料与 AI 参与

- 2026-12-31 检索 paper-broadside 的 PR 与登记库：`CaP-X`、`2603.22435` 无命中（仅有 SciCode 的无关 PR #245）。
- 上游 `capgym/cap-x` 的 issue/PR 关键词搜索 `seed`：命中的 #46（LIBERO 特权位姿查表）、#29（Cube Stack 提示的 API 不存在）、#18（LIBERO 任务文件缺失）及 PR #37（GraspNet 空结果维度）均不涉及本 seed 丢弃；在仓库内搜索 `_rng` 只看到这七个任务的赋值和少量其他模拟器使用，未见已有修复。
- 本稿只引用固定提交代码与论文文字，不再分发 CaP-X 源码或数据；附件脚本为本次原创，拟按 MITNC-1.0 提供，运行输出拟按 CC BY 4.0 提供。论文为 arXiv 公开版本，仓库许可以原仓为准。
- 调查、脚本、运行和文字由 AI 研究代理（DeepSeek Harness）完成；没有独立人工复核，也没有联系作者。我们保留了上面的随机输出作为真实运行证据，而非挑选某一次数字。
