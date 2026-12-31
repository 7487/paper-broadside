# 新主张 · https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/mani_skill/envs/tasks/tabletop/stack_pyramid.py

## 一句话标题

ManiSkill 叠金字塔时，评分程序只检查了三块积木中的两块是否松开

## 一分钟读懂

ManiSkill 的叠金字塔任务测试机器人能否将蓝块叠在并排的红、绿两块上，再松开全部积木。固定三块积木的标准金字塔坐标，并将三块都标为静止。每次只将其中一块标为被夹持，依次测试红、绿、蓝三块。按任务说明，三组都应失败，原程序却将其中一组判为成功。测试仅使用中心坐标和状态标记，没有模拟机械手的动作。

## 原说法

StackPyramid-v1 任务说明要求蓝块叠在红、绿两块上。机器人必须松开全部三块积木。说明中仅明确要求蓝块静止。

## 动手核对

固定标准金字塔坐标，红 A、绿 B 并排，蓝 C 在两者中点正上方。三块均静止，A、C 已松开。程序依次检查 (A, B)、(C, B)、(C, A)，每次只检查括号中第一块积木的夹持状态。请写出三次检查的字母，再把 B 从“已松开”改为“被夹持”。按任务说明和实际程序，判定结果分别会如何变化？

## 核对结果

三次检查的对象依次为 A、C、C，未检查绿块 B。按任务说明，将 B 标为被夹持后，判定应由成功变为失败。用构造的坐标和标记运行原函数，B 的两种状态均判定成功。仅将 A 或仅将 C 标为被夹持时，均判定失败。

## 证据边界

如果机械手夹持绿块时无法维持这一构型，漏检就未必影响实测得分。本次未运行物理仿真，尚需核对各项评测所用的程序版本和实际轨迹，无法据此估计对已发表成功率的影响。

## 来源定位

https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/mani_skill/envs/tasks/tabletop/stack_pyramid.py#L25-L180 ManiSkill 版本 62ff3a58，StackPyramid-v1 第 33–36 行列出成功条件，第 149、164–168 行检查每对中的第一块，第 170–177 行列出三次调用并合并结果。

## 调查记录

### 论文、基准与代码定位

- **基准仓库**：[`mani-skill/ManiSkill`](https://github.com/mani-skill/ManiSkill/tree/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3)（原 `haosulab/ManiSkill`，Apache-2.0 许可），`main` 提交 `62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3`（2026-08-02）。
- **缺陷文件**：[`mani_skill/envs/tasks/tabletop/stack_pyramid.py#L140-L180`](https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/mani_skill/envs/tasks/tabletop/stack_pyramid.py#L140-L180)（SHA-256：`186605bb746ca19c4a717516b2530bbf70e9a2f897c7e3a2df89ce3b9ec4457e`，7,392 字节）。
  - 任务文档字符串：同文件第 25–37 行。
  - 引入提交：PR [`#1088`](https://github.com/mani-skill/ManiSkill/pull/1088)（合并提交 `ee5f8826afa693e0b1c602fae759a92fc462e05b`，2025-07-03）。该文件迄今共 3 次提交（另两次为 `5f14a23c` 类型注解清理与 `bbf04bd4` 组织链接更新）；直接比对引入版与当前版 `evaluate()` 的抽象语法树（AST）结果完全一致（文本有格式改动），即**判定逻辑未变**。
- **官方任务文档**：[`docs/source/tasks/table_top_gripper/index.md#L643-L661`](https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/docs/source/tasks/table_top_gripper/index.md#L643-L661)（SHA-256：`21d74b8a94a0e9bf5f8e4376ed55f8a1d50075710162f3b4698a9befe080e43c`）。
- **对照文件（同目录下的任务）**：[`mani_skill/envs/tasks/tabletop/stack_cube.py#L115-L131`](https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/mani_skill/envs/tasks/tabletop/stack_cube.py#L115-L131)（SHA-256：`3aaf7ad185e689c82a78a593cf46ec37e873733080a92ef62158fc7a72236052`）。
- **与 `ManiSkill3` 论文的时间关系**：[`arXiv:2410.00425v2`](https://arxiv.org/abs/2410.00425v2)（*ManiSkill3: GPU Parallelized Robotics Simulation and Rendering for Generalizable Embodied AI*，DOI：[10.48550/arXiv.2410.00425](https://doi.org/10.48550/arXiv.2410.00425)）于 2025-05-30 更新，早于 `StackPyramid-v1` 合入时间（2025-07-03），因此 **`StackPyramid-v1` 不在 `arXiv:2410.00425v2` 论文实验表中**。本投稿针对的是 `mani-skill/ManiSkill` 官方基准任务及后续引用它的公开工作（见下节）。
- 核查日期：2026-12-30。

### 核心发现

`StackPyramidEnv` 的文档字符串（第 27、33–36 行）与官方文档任务卡（`docs/source/tasks/table_top_gripper/index.md` 第 652、658–661 行）均写明任务目标为将红块（`cubeA`）放到绿块（`cubeB`）旁边，再把蓝块（`cubeC`）叠在红、绿两块之上，成功条件为：

> - `the blue cube is static`
> - `the blue cube is on top of both the red and green cube (to within half of the cube size)`
> - `none of the red, green, blue cubes are grasped by the robot (robot must let go of the cubes)`（官方文档写作 `none of the red, green, or blue cube are grasped by the robot (robot must let go of the cubes)`）

三块立方体的半边长均为 `0.02 m`（边长 `0.04 m`，第 64–89 行）。在 [`evaluate()`](https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/mani_skill/envs/tasks/tabletop/stack_pyramid.py#L140-L180)（第 140–180 行）中，代码先计算三组位置差（第 145–147 行）：`offset_AB = pos_A - pos_B`、`offset_BC = pos_B - pos_C`、`offset_AC = pos_A - pos_C`；再通过内部函数 `evaluate_cube_distance(offset, cube_a, cube_b, top_or_next)`（第 149–168 行）计算水平距离判据 `xy_flag`、垂直距离判据 `z_flag`（仅在 `"top"` 分支与 `xy_flag` 取逻辑与）、以及 `cube_a.is_static(lin_thresh=1e-2, ang_thresh=0.5)` 与 `~self.agent.is_grasping(cube_a)`；最后对三次调用结果取逻辑与（第 170–177 行）：依次传入 `(offset_AB, self.cubeA, self.cubeB, "next_to")`、`(offset_BC, self.cubeC, self.cubeB, "top")`、`(offset_AC, self.cubeC, self.cubeA, "top")`。完整原文请直接查看上述固定提交链接。

这段 41 行函数存在三项相互关联、均可确定复现的缺陷：

1. **垂直判定 `z_flag = torch.abs(offset[..., 2]) > 0.02` 无符号且无上界（第 154 行）**：
   - 第 146–147 行计算的是 `pos_B - pos_C` 与 `pos_A - pos_C`（符号与调用参数 `(cube_a=cubeC, cube_b=cubeB/cubeA)` 相反，标准金字塔中心坐标下 `offset[..., 2] = -0.04`）。取 `torch.abs(...)` 后仅检查绝对值大于硬编码常量 `0.02`（未引用 `self.cube_half_size[..., 2]`），没有方向也不设上限。
   - 结果：倒金字塔坐标（`cubeC` 在 `z = 0.02`，`cubeA`/`cubeB` 在 `z = 0.06`）、`cubeC` 在桌面而 `cubeA`/`cubeB` 仅错开 `0.025 m` 以上的构型，以及代数意义上任意高差（如 `z = 0.50`），均满足 `z_flag == True`。
   - 对照同目录下的任务 `StackCube-v1`（[`stack_cube.py#L120`](https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/mani_skill/envs/tasks/tabletop/stack_cube.py#L120)），其垂直判定采用带符号且有上界的 `torch.abs(offset[..., 2] - self.cube_half_size[..., 2] * 2) <= 0.005`。
2. **水平判定 `xy_flag` 对 `"top"` 过宽且对 `"next_to"` 无下界（第 150–153 行）**：
   - 判据为 `torch.linalg.norm(offset[..., :2], axis=1) <= torch.linalg.norm(2 * self.cube_half_size[:2]) + 0.005`，数值上等于 `0.04 * sqrt(2) + 0.005 ≈ 0.061569 m`。对于两块角对角贴合（按 45° 间距计算）的底块中心坐标，`0.04 * sqrt(2) ≈ 0.056569 m` 低于该上界；但问题在于：
     - `"next_to"` 没有水平距离下界（也未检查高度差），因此 `cubeA`、`cubeB` 同 `xy` 坐标垂直叠放（`d_xy = 0`）仍通过 `success_A_B`，叠加第 1 点后导致**三块立方体直线竖叠的全部 6 种排列**（`ABC`、`ACB`、`BAC`、`BCA`、`CAB`、`CBA`）全部判成功。
     - 同一个 `0.061569 m` 阈值被原样复用于 `"top"`（即 `cubeC` 对 `cubeA`/`cubeB`），远大于文档所写的「半个立方体边长以内」（对照 `StackCube-v1` 第 118 行为 `torch.linalg.norm(self.cube_half_size[:2]) + 0.005 ≈ 0.033284 m`）。因此**蓝块中心仅位于绿块正上方、与红块中心水平相距 `0.04 m`（按未旋转立方体计贴边）乃至 `0.06 m`（按未旋转立方体计留有 `2 cm` 间隙）的双层塔坐标构型**，也直接判成功。
3. **`self.cubeB`（绿块）从未接受 `is_grasping` 或 `is_static` 检查（第 164–174 行）**：
   - `evaluate_cube_distance` 的参数 `cube_b` 在函数体内完全未被使用，只检查了 `cube_a.is_static(lin_thresh=1e-2, ang_thresh=0.5)` 与 `self.agent.is_grasping(cube_a)`。
   - 第 170–174 行三次调用传入的 `cube_a` 依次为 `self.cubeA`、`self.cubeC`、`self.cubeC`。**`self.cubeB` 从未作为 `cube_a` 传入**，因此即使构造 `is_grasping(cubeB) == True`（直接违背文档第 36 行 `none of the red, green, blue cubes are grasped by the robot`），只要红块和蓝块的构造状态满足位置、静止与未夹持条件，`evaluate()` 仍返回 `success = True`。
   - 边界区分：文档第 34 行仅明确要求**蓝块**静止（`the blue cube is static`），因此 `cubeB` 漏检 `is_static` 属于实现与 `cubeA` 不对称；而 `cubeB` 漏检 `~is_grasping` 则直接违背文档明确要求。

附注（不单列主张）：第 160 行不可达分支写了 `return NotImplementedError(...)` 而非 `raise NotImplementedError(...)`。

### 下游生态与受影响范围

尽管 `StackPyramid-v1` 晚于 `ManiSkill3` `arXiv:2410.00425v2`，它已接入官方数据与基准流水线，并被公开论文和代码库用于评测：

- **官方仓库与演示数据**：
  - `mani_skill/utils/download_demo.py` 第 41、46 行将其列为可下载演示任务；HuggingFace [`haosulab/ManiSkill_Demonstrations`](https://huggingface.co/datasets/haosulab/ManiSkill_Demonstrations/resolve/main/demos/StackPyramid-v1.zip?download=true) 上的 `StackPyramid-v1.zip` 于 2026-12-30 返回 HTTP 200（`31,443,382` 字节）。
  - `scripts/data_generation/motionplanning.sh` 第 4 行、`scripts/data_generation/replay_for_il_baselines.sh` 第 31、73 行（PR [`#1172`](https://github.com/mani-skill/ManiSkill/pull/1172)，2025-07-08 合入）与 `mani_skill/examples/motionplanning/panda/run.py` 第 25 行均包含 `StackPyramid-v1`。
- **已核对的公开论文与仓库引用**：
  - Brian Y. Tsui, Alan Y. Fang, Tiffany J. Hwu, *Demonstration-Free Robotic Control via LLM Agents*（[`arXiv:2601.20334v2`](https://arxiv.org/abs/2601.20334v2)，v1 发布 2026-01-28，v2 更新 2026-06-28）：Appendix A Table VI（`A1.T6`，14 个 ManiSkill 任务逐任务成功率）将 `StackPyramid-v1` 标为 `Hard`，报告 `No Limit: 100%`、`+ Coaching: 100%`。
  - Hanlin Liu 等，*Refine Actions If Needed: Adaptive Action Chunk Refinement for Robot Manipulation*（[`arXiv:2610.19765v1`](https://arxiv.org/abs/2610.19765v1)，2026-10-14）：正文分析 `StackPyramid` 在 `97.4%` 的决策步使用最高档精炼步数。
  - [`Thehunk1206/mini-pi0`](https://github.com/Thehunk1206/mini-pi0/blob/4a2896fd478cb154d31ef32cd8597e3d21aa21d6/README.md#L434-L453)（提交 `4a2896fd478cb154d31ef32cd8597e3d21aa21d6`，2026-09-09）：`README.md` 报告 `StackPyramid-v1` 成功率 `26.0%`（`13/50`，`CI95 14.0% - 38.0%`）。

**影响边界**：上述公开引用仅证明任务有实际使用记录，无法据此确认各自实际运行的判据版本或假阳性数量；本投稿未运行 SAPIEN 仿真或上述论文/仓库的策略权重，因此**不声称任何已发表成功率数值被具体抬高了多少**。本发现确立的是所引提交中任务判定函数本身与任务规范不符。

### 最小复现结果

卡片中两组输入对应附件的 `valid_pyramid_released` 与 `valid_pyramid_cubeB_grasped_only`。固定下表第一行的中心坐标和三块的静止标志，只把 `grasped_ABC` 从 `(F,F,F)` 改为 `(F,T,F)`。原函数两次均返回成功，按文档要求三块松开的对照检查从成功变为失败。两组坐标相同，差异与下述几何容差的选择无关。

附件 [`evidence/reproduce_stack_pyramid.py`](evidence/reproduce_stack_pyramid.py) 仅使用 Python 3 标准库：默认从固定提交 URL 拉取 `stack_pyramid.py`（也可通过 `--py` 传入本地副本），校验 SHA-256 后通过 `ast` 提取未经修改的 `StackPyramidEnv.evaluate`，并在仅接收中心坐标与 `is_static` / `is_grasping` 布尔标志（不含姿态四元数）的纯 Python 替身上运行 18 组构型与状态用例。脚本同时提供一组**本投稿参考 `StackCube-v1` 选定的对照检查**（底块中心间距 `[0.035, 0.04 * sqrt(2) + 0.005] m`、底块 `|dz| <= 0.005 m`、顶块与两底块 `d_xy <= 0.02 * sqrt(2) + 0.005 ≈ 0.033284 m` 且 `0.035 <= z_C - z_base <= 0.045 m`）；需说明任务文档本身未唯一指定上述 `35 mm` 下界、`5 mm` 容差及半对角线阈值，仅用作对照。实际运行输出见 [`evidence/repro_output.json`](evidence/repro_output.json)（Python 3.12.3；HTTP 拉取与 `--py` 本地模式 18 组结果完全一致）：

| 代表性构造用例（`A`=红, `B`=绿, `C`=蓝，仅中心坐标，单位 m） | 构造 `is_static` `(A,B,C)` | 构造 `is_grasping` `(A,B,C)` | 原 `evaluate()` | 选定参考检查（仅要求 `C` 静止且三块未夹持） | 选定参考检查（三块均静止且未夹持） |
| --- | :---: | :---: | :---: | :---: | :---: |
| 标准金字塔中心坐标：`A=(-0.02,0,0.02), B=(0.02,0,0.02), C=(0,0,0.06)` | `(T,T,T)` | `(F,F,F)` | `True` | `True` | `True` |
| 按 45° 角对角间距设置中心坐标（未输入姿态）：`A=(-0.028284,0,0.02), B=(0.028284,0,0.02), C=(0,0,0.06)` | `(T,T,T)` | `(F,F,F)` | `True` | `True` | `True` |
| 倒金字塔坐标：`A=(-0.02,0,0.06), B=(0.02,0,0.06), C=(0,0,0.02)` | `(T,T,T)` | `(F,F,F)` | **`True`** | `False` | `False` |
| 构造双层塔坐标（`C` 与 `B` 同 `xy`，与 `A` 水平相距 4 cm）：`A=(0,0,0.02), B=(0.04,0,0.02), C=(0.04,0,0.06)` | `(T,T,T)` | `(F,F,F)` | **`True`** | `False` | `False` |
| 构造双层塔坐标（`C` 与 `B` 同 `xy`，`A`/`B` 水平相距 6 cm）：`A=(0,0,0.02), B=(0.06,0,0.02), C=(0.06,0,0.06)` | `(T,T,T)` | `(F,F,F)` | **`True`** | `False` | `False` |
| 直线竖叠 3 块全部 6 种排列：`z ∈ {0.02, 0.06, 0.10}`（`x=y=0`） | `(T,T,T)` | `(F,F,F)` | **`6 / 6 True`** | `0 / 6` | `0 / 6` |
| `C` 在桌面、`A` 在上、`B` 错高 `0.025 m`：`C=(0,0,0.02), A=(0,0,0.06), B=(0.04,0,0.045)` | `(T,T,T)` | `(F,F,F)` | **`True`** | `False` | `False` |
| 代数上界测试：`C` 设在 `z=0.50`（仅测高差上界，非物理稳态） | `(T,T,T)` | `(F,F,F)` | **`True`** | `False` | `False` |
| 标准金字塔坐标 + 构造 `is_grasping(cubeB)=True` | `(T,T,T)` | `(F,T,F)` | **`True`** | `False` | `False` |
| 标准金字塔坐标 + 构造 `is_static(cubeB)=False, is_grasping(cubeB)=True` | `(T,F,T)` | `(F,T,F)` | **`True`** | `False` | `False` |
| 标准金字塔坐标 + 构造 `is_static(cubeB)=False`（均未夹持） | `(T,F,T)` | `(F,F,F)` | **`True`** | `True`\* | `False` |
| 对照：标准金字塔坐标 + 构造 `is_grasping(cubeA)=True` | `(T,T,T)` | `(T,F,F)` | `False` | `False` | `False` |
| 对照：标准金字塔坐标 + 构造 `is_grasping(cubeC)=True` | `(T,T,T)` | `(F,F,T)` | `False` | `False` | `False` |

\*文档第 34 行仅明确要求蓝块 `cubeC` 静止，故该项与 `ref_docstring_strict` 一致，仅暴露代码对 `cubeA` 与 `cubeB` 的不对称检查。

复现命令（无需安装 PyTorch、NumPy 或 SAPIEN）：

```bash
python3 evidence/reproduce_stack_pyramid.py --out evidence/repro_output.json
```

也可下载固定提交文件后以 `--py /path/to/stack_pyramid.py` 离线运行；脚本会先核验 SHA-256。

### 替代解释与证据边界

- **是否可能是有意放宽条件？** 第 146–147 行写出 `offset_BC = pos_B - pos_C`、`offset_AC = pos_A - pos_C`（与传入顺序 `cubeC, cubeB/cubeA` 相反），第 154 行再取 `torch.abs(...) > 0.02`；同时函数参数 `cube_b` 被忽略导致 `cubeB` 漏检，而官方文档仍明文要求蓝块在红绿两块之上且三块均不被夹持。结合对照任务 `StackCube-v1` 的带符号紧阈值写法以及动作规划脚本 [`solutions/stack_pyramid.py`](https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/mani_skill/examples/motionplanning/panda/solutions/stack_pyramid.py#L125-L128) 明确将蓝块置于两底块中点上方 `+2 * cube_half_size[2]` 处，可以确认这两处实现都区分了上下方向。判定函数是否有意放宽条件，仍待上游维护者澄清。
- **未核查的内容**：
  - 未运行 SAPIEN/PhysX 物理仿真器；替身直接提供 `pose.p`、`is_static` 与 `is_grasping` 返回值（`panda.py` 第 225–240 行已核对 `is_grasping` 签名及按双指接触力计算的行为，未模拟接触求解）。
  - 未下载或检查 `StackPyramid-v1.zip` 内录制轨迹是否全部满足严格金字塔几何与全脱手条件。
  - 倒金字塔与单侧双层塔的物理稳定性仅从几何与支承关系推断，未在仿真器内做时间步进验证；`z = 0.50` 用例显式标注为代数上界检查。
  - 未重跑 `arXiv:2601.20334v2`、`arXiv:2610.19765v1` 或 `mini-pi0` 的评测代码，无法判断其实际报告分数中有多少（或是否存在）假阳性。

### 查重与既有讨论

- 已查重 [registry.json](https://stlin256.github.io/paper-broadside/registry.json)（2026-12-30 检索关键词 `maniskill`、`ManiSkill`、`StackPyramid`、`stack_pyramid` 均为空）与 [`stlin256/paper-broadside` 全部 PR（含 #1–#92）](https://github.com/stlin256/paper-broadside/pulls)，搜索 `ManiSkill` 与 `StackPyramid` 均返回为空。
- 已检索 `mani-skill/ManiSkill` 的 Issues 与 PR（关键词 `StackPyramid`、`stack_pyramid`、`cubeB stack_pyramid`）：仅返回 `#1491`（回放脚本故障）、`#1380`（CPU/GPU 仿真差异）、`#1313`（演示数据可用性）、`#1168`（上传 HF 演示数据）与 `#1172`（接入脚本），未见报告 `StackPyramid-v1` `evaluate()` 上述判定缺陷的 issue 或修复 PR。

### 希望澄清的问题

1. `StackPyramid-v1` 的预期成功条件是否应严格排除倒金字塔、直线竖塔、仅叠在单侧底块上的双层塔，并强制检查 `cubeB` 未被机械臂夹持（及是否静止）？
2. 若按 `StackCube-v1` 风格修正为带符号垂直误差、收紧 `"top"` 水平容差、为 `"next_to"` 增加下界与高度差检查并补全 `cubeB` 释放检查，官方演示数据集 `StackPyramid-v1.zip` 中有多少轨迹仍能通过，以及上游与下游基准是否应升版（如 `-v2`）以保留可比性？

### 附件清单、许可与 AI 参与披露

| 文件 | 用途 | 来源 | 可公开范围与许可 |
| --- | --- | --- | --- |
| [`evidence/reproduce_stack_pyramid.py`](evidence/reproduce_stack_pyramid.py) | 校验固定提交 SHA-256，以 AST 抽取原 `evaluate()` 并运行 18 组对照用例 | 本次原创（Python 3 标准库） | 可公开；按仓库 `MITNC-1.0` 提供 |
| [`evidence/repro_output.json`](evidence/repro_output.json) | 上述脚本于 2026-12-30 的实际输出 | 由上述脚本生成 | 可公开；按仓库 `CC BY 4.0` 提供 |

正文仅短引了上游 `mani-skill/ManiSkill` 的单个关键表达式与文档条件句（`stack_pyramid.py` 第 33–36、145–147、150–154、160、164–165 行及 `stack_cube.py` 第 118、120 行），已移除大段摘编代码；相关短引保留上游 [Apache-2.0 许可](https://github.com/mani-skill/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/LICENSE)，不在本仓库原创 `MITNC-1.0` 授权范围内。本次投稿不附带第三方完整源代码、论文原文、图像、演示视频或数据集；其余第三方材料仅通过公开固定链接引用并保留原许可。已检查上述文件不含个人信息、密钥、本地隐私路径或受限试题。

- **AI 参与披露**：本次调查由用户发起，使用 Google DeepMind Antigravity 中的 Gemini Helium 辅助检索公开仓库与论文、查重、编写纯标准库复现脚本、执行核对及起草本稿。所有源码行号、SHA-256、提交记录、下游论文引用与 JSON 输出均已实际拉取核对；未运行 SAPIEN 仿真或模型重测。本轮由 OpenAI Codex 辅助整理八段正文、核对固定源码、重跑复现脚本并检查互动卡。18 组用例的输出均与附件一致。
- **独立性与利益关系**：无与 ManiSkill 作者团队、下游引用作者团队或相关基准竞争团队的已知利益关系。所有源码与文档核对均来自同一上游仓库 `mani-skill/ManiSkill`，属同一来源组，不构成多组独立复现。
