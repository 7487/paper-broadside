# 投稿类型 · 新主张 · haosulab/ManiSkill OpenCabinetDrawer-v1

## 一句话标题

OpenCabinetDrawer 文档称抽屉开 90% 才成功，代码实际 75% 即通过

## 一分钟读懂

拉开柜子抽屉是移动机器人任务。ManiSkill3 的说明要求抽屉至少打开 90%、且移动很慢；固定提交的代码却用 0.75 当成功线，即从下限到上限的 75%。设行程 0 到 0.4 米，文档线是 0.36，代码线是 0.30。把抽屉停在 0.30、速度设为 0，真实 evaluate() 返回成功，按说明应失败；[75%,90%) 内结论相反。这是说明与判据不一致，未跑完整仿真，榜单影响未知。

## 原说法

`OpenCabinetDrawer-v1` 类文档“Success Conditions”写：抽屉至少打开 90%（"open at least 90% of the way"），且抽屉连杆角速度、线速度很小。仓库文档字符串与任务说明未另改此比例。

## 动手核对

取关节限位 qmin=0、qmax=0.4，设角速度、线速度都为 0。按源码第 219 行算代码阈值 0 + 0.4×0.75 = 0.30，按文档 90% 算 0.36。令抽屉 qpos=0.30，读第 311 行 `qpos >= target_qpos`，先判断成功与否，再运行 evidence 脚本验证。

## 核对结果

用固定源码执行真实 evaluate()（torch 桩）：0.30 时 open_enough=True、success=True；0.359 也成功，按 90% 线都该失败。对照：0.37 两种口径都成功，0.29 都失败；角速度三轴 2.0（模长 3.46）或线速度三轴 0.2（模长 0.35）时失败。这是执行函数体与复算，不是 SAPIEN 仿真。

## 证据边界

未安装 SAPIEN、未加载真实 PartNet-Mobility 资产或跑完整回合；示例限位是自行设定的，但比例不依赖资产。若文档“90%”另指别的参考量，或“75%”是有意改口径而未更新说明，则这是说明陈旧而非判据错误；无论哪种，公开说法与判据不一致。分数与排名影响未评估。

## 来源定位

https://github.com/haosulab/ManiSkill/blob/62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3/mani_skill/envs/tasks/mobile_manipulation/open_cabinet_drawer.py 提交 62ff3a5：L45 文档称 90%；L60 `min_open_frac = 0.75`；L217–219 `target_qpos = qmin + (qmax-qmin)*min_open_frac`；L307–318 `evaluate()` 以 `qpos >= target_qpos` 及速度门限判定；L362 子类 `OpenCabinetDoorEnv` 未覆盖该常数。

## 调查记录

**固定版本与范围。** 仓库 haosulab/ManiSkill 固定到提交 `62ff3a5896b4d5b4cf0ac4c8d79afe600c9404a3`（2026-08-01 20:59:43 -0700，`[Feature] Demonstrate actor builder API in PushCube (#1479)`）。只读源码，未修改工作树。

**原说法定位。** `open_cabinet_drawer.py` L40–51 的类文档列 Randomizations 与 Success Conditions；L45 原文 `- The drawer is open at least 90% of the way, and the angular/linear velocities of the drawer link are small`。同一文件 L60 定义 `min_open_frac = 0.75`；`_initialize_episode` 把全部关节设到下限 qmin（L276–277）；L217–219 在 `_load_scene`/初始化阶段取目标关节 `self.handle_link.joint.limits`，得到 `self.target_qpos = qmin + (qmax - qmin) * self.min_open_frac`；L307–318 `evaluate()` 计算 `open_enough = self.handle_link.joint.qpos >= self.target_qpos`，`link_is_static = (‖angular_velocity‖ ≤ 1) & (‖linear_velocity‖ ≤ 0.1)`，返回 `success = open_enough & link_is_static`。全局检索 `min_open_frac` 仅 L60、L219 两处；`OpenCabinetDoorEnv`（L362）继承 `OpenCabinetDrawerEnv`，未重写常数或 `evaluate`。

**复算方法与实测/静态区分。** `evidence/check_open_cabinet_drawer.py` 用 `ast` 从固定源文件定位类 `OpenCabinetDrawerEnv`：读类文档并断言含 "at least 90% of the way"；读类属性 `min_open_frac` 字面量 0.75；定位 L219 公式原文；取 `evaluate` 的 `FunctionDef` 重新编译，在 namespace 里仅注入 `torch`，以桩 `self`（`handle_link.joint.qpos`、`angular_velocity`、`linear_velocity`、`target_qpos`、`handle_link_positions()=zeros`）实际调用真实函数体。`target_qpos` 按 L219 公式在脚本内复算（float32 0.30000001 / 0.35999998）。因此：`evaluate` 函数体执行是**实测**；`target_qpos` 是**按源码公式复算**；未运行 SAPIEN，属**静态环境外复现**，不声称测过物理引擎行为。

**正常对照与最小反例**（关节限位示例 [0, 0.4]，速度 0）：

| 打开比例 | qpos | 代码 target | 90% target | 真实 evaluate | 按文档 90%（位置+速度门） |
|---|---|---|---|---|---|
| 72.5% | 0.29 | 0.30 | 0.36 | False | False |
| 74.975% | 0.2999 | 0.30 | 0.36 | False | False |
| 75% | 0.30 | 0.30 | 0.36 | **True** | **False** |
| 87.5% | 0.35 | 0.30 | 0.36 | **True** | **False** |
| 90% | 0.36 | 0.30 | 0.36 | True | True |
| 92.5% | 0.37 | 0.30 | 0.36 | True | True |
| 92.5%，角速度三轴 2.0 | 0.37 | 0.30 | 0.36 | False（open_enough=True） | False |
| 92.5%，线速度三轴 0.2 | 0.37 | 0.30 | 0.36 | False（open_enough=True） | False |

最小反例：qpos=0.30（恰好 75%），所有速度 0 → 真实 `evaluate()` 返回 `success=True`，文档口径要求 ≥0.36 → False。两者结论相反的区间为 [0.30, 0.36)，即打开比例 [75%, 90%)；边界取等号因代码用 `>=`、文档说 "at least"。float32 下 0.30 与 target 0.30000001 的比较仍为真（表中实测），0.2999 为假。

输出把“仅位置过线”单独记为 `doc90_open_enough`；`doc90_success` 再施加与真实 `evaluate()` 相同的速度门（角速度模长 ≤1、线速度模长 ≤0.1）。两个高速对照把三轴分量都设为 2.0 或 0.2，实际模长分别为 3.464102 与 0.346410，因此真实函数与文档口径都判失败；只比较位置时会看到 `doc90_open_enough=True`。

**最强反证与排除。** ① 可能 90% 相对另一个参考量（如 qmax 的 90% 或把手行程）：代码直接用 `qmin + 0.75*(qmax-qmin)`，且初始 qpos=qmin，所以 75% 就是全行程的 75%，不是 90%。② 可能有子类/配置覆盖 0.75：全仓库 grep 仅两处，`OpenCabinetDoorEnv` 继承未改。③ 可能是文档笔误/陈旧而 75% 才是有意设计：这不能消除“公开任务说明与 success 判据不一致”，但不能据此断言代码错了或分数被抬高。④ 其他文件如 `mobile_manipulation/__init__.py` 仅导入注册，无覆盖。最强替代解释仍是文档陈旧，故主张限定为“说明与判据不一致”，不说造假、不说排名变化。

**影响与未做项。** 未测该差异在实际评测中命中的回合数、对成功率或 RL 奖励的影响；未加载 `partnet_mobility_cabinet` 资产，未验证不同抽屉关节 qmax 的具体数值（比例与资产无关）；未运行 GPU/CPU 仿真、渲染或训练。若需升级，可安装 SAPIEN 后跑 1 个回合让抽屉停在 75%–90% 并读 `info["success"]`，或统计基准轨迹里落在该区间的终态比例。

**查重。** `gh pr list --repo stlin256/paper-broadside --state all --limit 500 --search 'ManiSkill'` 返回 3 条：PR #297 RDT terminated、#239 LiftPegUpright、#93 StackPyramid；另有 #318 ManiSkill2 peg insertion。按任务名单独检索 `OpenCabinetDrawer`、`OpenCabinet`、`Drawer` 均无命中；`OpenCabinetDrawer` 在 #318/#239/#93 中亦未涉及。未发现已有 PR 覆盖本任务本问题。

**运行命令与退出码。** `python evidence/check_open_cabinet_drawer.py <ManiSkill 克隆路径>` → exit 0，写出 `evidence/output.json` 与 `evidence/output.txt`（stdout JSON）。仓库 HEAD 校验在脚本内断言，失败会非零退出。脚本仅依赖 Python 3.11、torch 2.5.1（CPU 张量）、标准库；无网络、无 SAPIEN。

### 附件清单

| 文件 | 用途、来源与许可 | 公开范围 |
| --- | --- | --- |
| [evidence/check_open_cabinet_drawer.py](evidence/check_open_cabinet_drawer.py) | 本次自写的复算脚本；从固定提交提取真实 `evaluate()` 与文档，按源码公式算阈值并构造对照；按 MITNC-1.0 提供，不内嵌源码 | 可公开 |
| [evidence/output.json](evidence/output.json)、[evidence/output.txt](evidence/output.txt) | 固定提交上的完整运行输出；本次运行生成，按 CC BY 4.0 提供 | 可公开 |
| [evidence/interactive-card-record.md](evidence/interactive-card-record.md) | 站点投稿页实际生成证据卡、三步切换、反向检查并读回剪贴板的记录；本次运行生成，按 CC BY 4.0 提供 | 可公开 |
| [evidence/share-card.txt](evidence/share-card.txt) | 从系统剪贴板读回的 7 行独立文案；本次运行生成，按 CC BY 4.0 提供 | 可公开 |
| [evidence/ui-step-1.png](evidence/ui-step-1.png)、[evidence/ui-step-2.png](evidence/ui-step-2.png)、[evidence/ui-step-3.png](evidence/ui-step-3.png)、[evidence/ui-full-page.png](evidence/ui-full-page.png) | 三步与整页预览截图；本次运行生成，按 CC BY 4.0 提供 | 可公开 |

AI 参与：由 AI 助手（DeepSeek）编写复算脚本并完成调查；与 ManiSkill 作者、维护者无利益关系，未经独立第三方人工科学复核。ManiSkill 仓库代码为 Apache-2.0，本稿只链接并按固定提交读取公开源码。
