# 新主张 · RoboCasa365（arXiv:2603.04356v1；代码 main 8471065）

## 一句话标题

RoboCasa365 温度分装：夹爪仍贴着食物也判成功

## 一分钟读懂

RoboCasa365 是厨房机器人评测基准。PackFoodByTemp 要求把两样热食和两样冷食分装进两个保鲜盒，两种冷热配对都算对。判分代码写成“分支 A 或 分支 B 且四个夹爪远离检查”，但 Python 先算且、再算或，分支 A 因此完全跳过四个夹爪远离检查。用假仿真状态调用真实成功函数：两分支归位且夹爪远离都通过；分支 A 归位、四个夹爪检查全为假时仍返回成功，分支 B 同样状态返回失败。这里只执行真实判分函数，没跑 MuJoCo、机器人或策略；影响幅度未测。

## 原说法

RoboCasa365（arXiv:2603.04356v1）称提供 365 个任务（300 个复合任务）用于评测，附录 G.2 规定在时限内达到任务成功条件即记为成功。main 的 PackFoodByTemp 要求把两热两冷分装进两个保鲜盒，其 _check_success 在返回表达式中写了四个 gripper_obj_far 检查。

## 动手核对

在提交 8471065 打开 pack_food_by_temp.py 第193–211行。按 Python 优先级给第204–211行补括号，再判断：热食进 tupperware0、冷食进 tupperware1（分支 A），四个物体都在盒中但夹爪贴近时，_check_success() 返回什么？把冷热容器对调（分支 B）后再判断一次，并与夹爪远离的对照比较。

## 核对结果

实测真实 _check_success()（桩仿真状态）：两分支正确且夹爪远离时都返回 True；分支 A 正确、四个 gripper_obj_far 全为 False 时仍返回 True；分支 B 正确、同样四个检查全 False 时返回 False。另用夹爪贴近 hot0 的对照，A 为 True、B 为 False，差别只来自分支顺序。

## 证据边界

本次只执行固定提交的真实成功函数和真实 object_utils，仿真状态是手工构造的桩，未跑 MuJoCo、资产、机器人或策略；不知道真实轨迹中该分支多常出现，也不能推算某个模型或 300 任务平均分变化。当前 main 与 v1.0 仍含此表达式。

## 来源定位

https://github.com/robocasa/robocasa/blob/8471065f52d088a0070d310c0d6ed599d099089e/robocasa/environments/kitchen/composite/packing_lunches/pack_food_by_temp.py#L193-L211 main 提交 8471065f（2026-12-03），第193–211行 _check_success，第204–211行返回表达式；第57–62行任务语言，第160–189行两个保鲜盒的放置配置；论文 arXiv:2603.04356v1（2026-03-04）§3.3、§4.1/Table 1、附录 G.2。

## 调查记录

### 固定版本与来源

- **论文**：*RoboCasa365: A Large-Scale Simulation Framework for Training and Benchmarking Generalist Robots*，[arXiv:2603.04356v1](https://arxiv.org/abs/2603.04356)（2026-03-04），CC BY 4.0。摘要称 365 个任务、2,500 个厨房环境；§3.3 说明 65 个原子任务加 300 个复合任务（其中 83 个沿用 RoboCasa、217 个新增）；§4.1/Table 1 的 multi-task 结果在 300 个任务上报告平均成功率；附录 G.2 写明每个评测任务跑 30 次，在时限内若满足任务的二元成功条件，该回合记为成功。以上是我们限定影响范围的依据：`PackFoodByTemp` 是仓库登记的 300 个复合任务之一，但本稿没有运行论文中的任一模型，不能给出具体表格数字的变化。
- **代码版本**：`robocasa/robocasa` main 提交 [`8471065f52d088a0070d310c0d6ed599d099089e`](https://github.com/robocasa/robocasa/tree/8471065f52d088a0070d310c0d6ed599d099089e)（2026-12-03），v1.0 标签 `8f3c96ec8d1bfcd8126cad2bca887da98d30e997`（2026-02-18）包含同一任务文件；任务在 RoboCasa365 发布提交 `0c81ff9c39b771afc330349cbbe50be9776a74fa`（2026-02-17）引入。访问日期：2026-12-30。
- **文件与位置**：任务文件 `robocasa/environments/kitchen/composite/packing_lunches/pack_food_by_temp.py`，SHA-256 `b0319b4e1656aea41eeddb4eb52344df4a7e5b6c8a6177ca81bfceab6696e23e`（main 与 v1.0 相同）。`robocasa/utils/object_utils.py`（main）SHA-256 `3a7ddb8ba503c5f397baa1513b7b5f370c3c3b2a6a67fa723e83c9472c58af4a`。仓库代码为 MIT，资产为 CC BY 4.0；本稿不转载源码或资产，只按固定提交读取并引用行号。任务在 `robocasa/__init__.py` 第485行登记，`docs/composite_tasks/task_attributes.json` 和 `docs/composite_tasks/composite_tasks_dropdown.js` 也列出 `PackFoodByTemp`。

### 判分表达式与 Python 优先级

main 第204–211行（原文；缩进省略）：

```python
return (
    (hot0_in_0 and hot1_in_0 and cold0_in_1 and cold1_in_1)
    or (hot0_in_1 and hot1_in_1 and cold0_in_0 and cold1_in_0)
    and OU.gripper_obj_far(self, "hot0")
    and OU.gripper_obj_far(self, "hot1")
    and OU.gripper_obj_far(self, "cold0")
    and OU.gripper_obj_far(self, "cold1")
)
```

记分支 A 为“热食进 `tupperware0`、冷食进 `tupperware1`”，分支 B 为冷热容器对调。由于 Python 中 `and` 的优先级高于 `or`，返回式实际解析为：

```
A or (B and far(hot0) and far(hot1) and far(cold0) and far(cold1))
```

四个 `gripper_obj_far` 检查只约束分支 B；分支 A 只要四项食物都在对应容器中就直接为真。两个分支在任务上完全对称（`get_ep_meta` 只说一个保温盒放冷食、另一个放热食，`_check_success` 自己接受两种配对），没有理由只对分支 B 要求夹爪远离。合理的意图是 `(A or B) and` 四个 `far`，即给前两行加括号，或写成两个都带 `far` 的合取分支。

`gripper_obj_far`（main `object_utils.py` 第349–356行）取机器人右 eef site 与物体 body 中心的距离，默认阈值 0.25 m，距离大于 0.25 m 才算“远离”。因此 `far=False` 包括夹爪正抓着物体、或者刚松开但仍在 25 cm 内的状态。`check_obj_in_receptacle`（同文件第323–337行）要求物体与容器接触且两者水平中心距离小于 `recep.horizontal_radius * 0.7`；它并不要求夹爪已松开。

### 任务语言与容器对应（静态核对）

任务语言第57–62行写：

> Place the cold items (...) from the fridge in one tupperware on the dining counter. Place the warm items (...) in the stove area in another tupperware.

但 `_get_obj_cfgs` 第160–189行把 `tupperware0` 与 `tupperware1` 都放在 `self.dining_counter` 上（第164、180行 `fixture=self.dining_counter`）；热食 `hot0` 初始在 `self.stove` 的锅里（第103–115行），`hot1` 在 stove 旁的 `self.counter`（第116–131行），冷食 `cold0`/`cold1` 在 `self.fridge`（第133–156行）。成功判定只用 `check_obj_in_receptacle` 检查四样食物与两个 `tupperware` 的配对，**不检查 `tupperware` 是否仍在餐台**。因此语言的“warm items ... in the stove area in another tupperware”和 docstring 第13–14行的“both ... on the dining counter”并不一致；不过只要热食/冷食分别进入两个不同 `tupperware`，无论盒子被放在餐台还是炉灶区，成功判定都可能为真。容器名称没有写死：两种冷热—`tupperware0/1` 配对都被接受。**本稿的主主张只是上面的 `gripper_obj_far` 优先级问题，语言与 docstring 的这处不一致仅作为观察记录，不单独作为投稿主张。**

### 复算脚本与结果

证据脚本 [evidence/verify_packfood_far.py](evidence/verify_packfood_far.py) 执行以下步骤：

1. `git rev-parse HEAD` 核对 main 位于 `8471065...`，`git show` 读取固定提交的任务文件与 `object_utils.py`，核对 SHA-256。
2. 只桩掉 `robosuite`、`mujoco`、`robocasa.environments.kitchen.kitchen` 的导入以及 `Kitchen` 占位类；从固定提交**原样加载** `robocasa/utils/object_utils.py`（真实的 `check_obj_in_receptacle`、`gripper_obj_far`）和任务模块（真实的 `PackFoodByTemp._check_success`，未改写）。
3. 假环境有 6 个对象（4 个食物、2 个保鲜盒；盒 `horizontal_radius=0.30`）、`body_xpos`、一个 `site_xpos` 和 `check_contact` 关系。食物记为“在盒中”时，其 body 位置设为盒中心且与盒接触；否则放在远处且不接触。夹爪 site 位置按场景设置。
4. 调用真实 `_check_success()`，并分别计算分支 A、分支 B、四个 `far` 值，以便对照。否定结论的口径为 `(A or B) and 四个 far`。

完整输出见 [evidence/verify_output.txt](evidence/verify_output.txt)。核心场景如下（`far` 中四个值依次为 hot0、hot1、cold0、cold1）：

| 场景 | 分支 | 四个 far | 真实 `_check_success()` | 预期 `(A or B) and far` |
| --- | --- | --- | --- | --- |
| 正常对照：分支 A 正确、夹爪远离 | A=True | T,T,T,T | True | True |
| 正常对照：分支 B 正确、夹爪远离 | B=True | T,T,T,T | True | True |
| 对照：未归位、夹爪远离 | A=B=False | T,T,T,T | False | False |
| 夹爪贴近 hot0：分支 A 正确 | A=True | F,F,T,T | **True** | False |
| 夹爪贴近 hot0：分支 B 正确 | B=True | F,F,T,T | False | False |
| 紧凑反例：分支 A 正确、四个 far 全 False | A=True | F,F,F,F | **True** | False |
| 紧凑反例：分支 B 正确、四个 far 全 False | B=True | F,F,F,F | False | False |

“夹爪贴近 hot0”的两个场景把 eef site 放在 hot0 的中心：分支 A 与分支 B 的四个 far 标志相同（均为 `F,F,T,T`），真实函数却分别返回 True 与 False。这排除了“四个 far 本来就该只在某些分支生效”的随机解释，直接显示两个对称分支的检查不对称。

“紧凑反例”把两个盒子放在 x=±0.10 m、eef 放在原点，令四个物体都在 0.10 m 内，从而四个 `far` 全为 False；这是为了让四个谓词同时取假而手工构造的判分状态，**不是从 MuJoCo 布局采样出的可达状态**，也不代表真实机器人能这样摆放。它只说明真值表的这一行确实被真实函数判成功。更接近真实操作的“夹爪贴近 hot0”场景只让两个 far 为假，已足以触发分支 A 的假阳性。

### 查重、上游讨论与替代解释

- **paper-broadside 查重**（2026-12-30）：本地 `data/`、`submissions/` 无 RoboCasa；在线 [registry.json](https://stlin256.github.io/paper-broadside/registry.json) 中 `RoboCasa` 出现 0 次。`gh pr list -R stlin256/paper-broadside --state all --search 'RoboCasa'` 只找到开放 PR [#117](https://github.com/stlin256/paper-broadside/pull/117)，其对象为 `obj_inside_of` 的未归一化阈值问题，任务与函数均不同；搜索 `PackFoodByTemp`、`pack_food_by_temp` 无结果。
- **上游 `robocasa/robocasa`**：用 `gh issue list`/`gh pr list --state all --search` 检索 `PackFoodByTemp`、`pack_food_by_temp`、`precedence`、`operator precedence`、`gripper_obj_far`、`tupperware` 等，未找到专门报告本问题的 issue 或 PR。相关但不同的条目包括开放的 StackCans 问题 #248/#249、GetToastedBread #252、ClusterUtensilsInDrawer #253，以及已合并的 PrepareCoffee #241；一般性反馈 #215 已被作者以“成功判定是启发式”回应并关闭，#216 是 ArrangeDrinkware 的重置即成功（已修复）。不排除搜索遗漏，至少截至 2026-12-30 未见重复。
- **是否可能是有意只检查分支 B？** `get_ep_meta` 只要求一个盒子放冷食、另一个放热食；代码自己用 `(A or B)` 接受两种配对；分支 B 明确有四个 `far`；论文附录 G.2 把任务成功定义为达到成功条件。若允许分支 A 在夹爪还贴着食物时成功、分支 B 不允许，就得让两个完全对称的摆放方案承担不同的“完成”标准，任务文字和相邻任务中都没有这种依据。最简解释是漏加括号。也不能完全排除作者想要“分支 A 不要求松开”的特殊规则，但本稿给出的是代码行为与任务说明/对称性的具体差异，而不是对作者意图的断言。
- **影响边界**：当前 main 与 v1.0 都仍有此表达式。若某策略按分支 A 把 4 件食物放进两个盒子，在夹爪尚未离开 0.25 m 的任一时刻，`_check_success()` 已经可能为真；论文附录 G.2 是“时限内任一步满足即回合成功”，所以短暂的提前成功也会被计数。但本稿没有运行 MuJoCo、机器人或策略，不知道真实轨迹中这有多常见，不能给出某个模型、某张表或榜单的数值变化。任务在 300 个复合任务中占多少权重、是否属于某个具体 50 任务目标集，也未从论文正文核实，故不作定量推断。

### 复核方式

```bash
git clone --filter=blob:none https://github.com/robocasa/robocasa.git robocasa-main
git -C robocasa-main checkout 8471065f52d088a0070d310c0d6ed599d099089e
python evidence/verify_packfood_far.py --repo robocasa-main
```

脚本只依赖 Python 3.10+、`git` 和 NumPy；不修改仓库、不联网、不安装 MuJoCo。本次实际运行在 Windows / Python 3.11.9 / NumPy 2.4.2 上，使用本工作区浅克隆的 main 仓库；完整输出见 [evidence/verify_output.txt](evidence/verify_output.txt)。

### 附件清单

| 文件 | 用途 | 来源与许可 | 可公开范围 |
| --- | --- | --- | --- |
| [evidence/verify_packfood_far.py](evidence/verify_packfood_far.py) | 核对固定提交与 blob SHA-256；从 git 对象加载真实 `object_utils` 和 `PackFoodByTemp`，在桩仿真状态上调用真实 `_check_success()`；输出正常对照、单点反例与全 False 紧凑反例，并打印语言/容器静态核对 | 本次独立编写的原创脚本（Python 标准库 + NumPy），按 paper-broadside 规则以 MITNC-1.0 提供；不内嵌或再分发 RoboCasa 源码 | 完全公开，无隐私、密钥或受限内容 |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 固定提交上的完整运行输出，含提交、哈希、语言/容器核对、全部场景和断言 | 本次运行生成，按 CC BY 4.0 提供 | 完全公开 |

### AI 参与与利益关系

本调查的选题、源码阅读、脚本编写、运行与草稿撰写由 AI 助手（DeepSeek）完成；与 RoboCasa 作者、维护者或相关论文作者无利益关系。用户已明确授权本次任务无需逐稿人工确认、按仓库规则直接提交 Draft PR；尚未经过独立第三方人工科学复核。RoboCasa 仓库代码为 MIT、资产为 CC BY 4.0，论文为 CC BY 4.0；本稿只链接并按固定提交读取公开源码，不再分发源码或资产。
