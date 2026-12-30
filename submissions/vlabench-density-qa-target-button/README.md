# 新主张 · VLABench（arXiv:2412.18194v1）

## 一句话标题

VLABench density_qa：约三分之二配置把正确按钮判错

## 一分钟读懂

VLABench 用机器人操作等任务测试具身智能体。density_qa 给三个不同材料的物体各配一个按钮，要求按指令找密度最小、居中或最大的物体。指令按目标在密度排序中的名次生成，代码却把这个名次当成按钮编号。复算 1000 个随机种子，约三分之二配置把成功按钮接到别的物体：按钮从左到右是 metal、stone、wood，问题问“密度最小”时应按最右的 wood，条件却锁最左的 metal，按对反而判失败。本文只复算配置与判定函数，未跑物理仿真，不能推算已发表榜单分数。

## 原说法

论文 arXiv:2412.18194v1 附录表 6 把 Density QA 列为 Primitive / M&T, PHY / Press 任务：按材料判断物体相对密度，例子要求按能浮在水面的物体前的按钮。公开代码 DensityQAConfigManager 按目标材料的密度名次写指令，成功条件设为按某个 target_button。

## 动手核对

看固定提交 density_qa.py 第 9–36 行和本次 seed 0 配置：按钮从左到右装着 metal、stone、wood，指令含“Choose the object with the smallest density.”，条件的 press_button.target_button 是 button0。先判断：指令要哪个材料、应按哪个按钮？代码又把成功锁在哪个按钮？

## 核对结果

实测 ButtonPressedCondition：seed 0 按 button2（wood）不满足，按 button0（metal）却判成功。1000 个 seed 中，条件按钮与指令所指按钮不一致：seen 687/1000（68.7%）、unseen 662/1000（66.2%）；按对按钮时仅 31.3% 与 33.8% 判成功。

## 证据边界

只复算配置生成与条件函数，未启动 MuJoCo、渲染器或策略，不能量化已发表分数或排名变化。公开的 5 个 policy track（10 个任务）不含 density_qa，受影响的仅是用该环境做成功判定的运行。若按钮顺序恰好等于密度名次（实测约 1/3），判定正确；对照 seed 7 即如此。上游未见同任务报告。

## 来源定位

https://github.com/OpenMOSS/VLABench/blob/cf588fe60c0c7282174fe979f5913170cfe69017/VLABench/tasks/hierarchical_tasks/primitive/physical_series/density_qa.py#L9-L36 固定提交 cf588fe（2025-11-10；2026-12-30 main 同此）第 9–36 行：第 13 行算密度名次，第 27 行把名次当按钮下标；同提交 condition.py 第 111–120 行、config_manager.py 第 168–190 行；论文 arXiv:2412.18194v1（2024-12-24）附录表 6 第 28 页 Density QA 行。

## 调查记录

### 固定版本、许可与查重

- **论文**：Shiduo Zhang et al., *VLABench: A Large-Scale Benchmark for Language-Conditioned Robotics Manipulation with Long-Horizon Reasoning Tasks*, [arXiv:2412.18194v1](https://arxiv.org/abs/2412.18194v1)（2024-12-24 提交；2026-12-30 访问时 arXiv 只有 v1）。仓库内 `docs/pdf/paper.pdf` 共 34 页；附录表 6（第 28 页）的 Density QA 行写：Primitive, M&T, PHY, Press；“Visually judge the material of an object and determine the relative density of objects made from different materials. Example: ‘Press the button before the object can float on water.’” 表 6 的说明为 “Task List. Include the name, type, ability required, and detailed description of all the tasks.”
- **代码**：`OpenMOSS/VLABench` 固定提交 [`cf588fe60c0c7282174fe979f5913170cfe69017`](https://github.com/OpenMOSS/VLABench/tree/cf588fe60c0c7282174fe979f5913170cfe69017)（2025-11-10 18:18:37 -08:00，Merge pull request #72 from OpenMOSS/dev_joey）。2026-12-30 通过 GitHub API 查询，`main` 仍指向该提交。仓库为 MIT License（`LICENSE.txt`）。
- **固定提交文件 SHA-256**（git blob 字节，由证据脚本输出）：`VLABench/tasks/hierarchical_tasks/primitive/physical_series/density_qa.py` 为 `2b0694833070b762002c7a324fcc12978744894be43f5967a7a1972106700078`；`VLABench/tasks/condition.py` 为 `cefcb2e4a06ba636c1c252529b1af8753aa3f1c4039c251f1aee906a8634d877`；`VLABench/tasks/config_manager.py` 为 `5bfd2aeca968becd1cfb1598ae14f181a6ee1ef8016d5d98e8ca5cba10dcaced`。
- **查重**：2026-12-30，在 paper-broadside 本地 `main`（`6de2750`）的 `data/`、`submissions/` 做 `git grep -il vlabench`，无匹配；`gh pr list -R stlin256/paper-broadside --state all --search VLABench` 只返回 open 的 [PR #78](https://github.com/stlin256/paper-broadside/pull/78)，其内容是 VLM 高层规划的 `get_final_score` 漏计 SPR/PM 与纯召回饱和，位于评分函数层，与本稿的任务成功判定不同。上游 `gh issue list` 与 `gh search issues` 中检索 `density_qa` 为空；检索 `button` 只命中 [Issue #90](https://github.com/OpenMOSS/VLABench/issues/90)（select_mahjong/select_painting 的指令与检查器不一致，另有 [PR #92](https://github.com/OpenMOSS/VLABench/pull/92) 在改）。其他相关但不同的事项有 Issue #77/#82/#95 与 PR #71/#96/#97（VLM 总分、通用评测、实体编号类型）。未检索到针对 density_qa 或按钮答案映射的报告与修复 PR。

### 代码路径与推导

`DensityQAConfigManager.load_objects`（固定提交第 9–36 行）：

```python
chosen_materials = random.sample(materials, self.num_object)          # 第 10 行：随机顺序
density_order = self.get_density_order(chosen_materials)              # 第 11 行：按密度升序重排
target_material = random.choice(chosen_materials)                     # 第 12 行
self.target_material_order_idx = list(density_order.keys()).index(target_material)  # 第 13 行：名次
...
for i, (button_config, material, geom_type) in enumerate(zip(button_configs, chosen_mateials, geom_types)):
    if i == self.target_material_order_idx:                           # 第 27 行：i 是按钮列表下标
        self.target_button = button_config["name"]
    geom_config = dict(name=f"{material}_{geom_type}", ..., material=material, ...)
    button_config["subentities"] = [geom_config]
```

`get_instruction`（第 45–53 行）只根据 `target_material_order_idx` 选“密度最小/居中/最大”的措辞；材质 `material` 被放在对应按钮的 `subentities[0]` 上，供渲染/视觉判断。`PressButtonConfigManager.get_condition_config`（`config_manager.py` 第 168–176 行）把 `press_button.target_button` 写进条件；`LM4ManipBaseTask.init_conditions`（`dm_task.py` 第 202–223 行）把该字符串换成实体；`ButtonPressedCondition.is_met`（`condition.py` 第 111–120 行）只返回该按钮的 `is_pressed()`；`should_terminate_episode`（`dm_task.py` 第 298–303 行）用 `self.conditions.is_met(physics)` 决定终止，`Evaluator.evaluate_single_episode` 在看到 `timestep.last()` 时记 `success=True`。因此 `target_button` 接错就是成功标签接错。

- 随机抽样把材料以任意顺序分配给按钮 0、1、2；`target_material_order_idx` 是该材料在按密度升序排列后的名次（0/1/2）。第 27 行却拿按钮下标 `i` 去等于名次，等价于假设 `chosen_materials` 已按密度升序排好，实际没有。
- 正确的 target 应满足 `chosen_materials[i] == list(density_order.keys())[target_material_order_idx]`。等价修法（未改上游）：在循环里用 `material == list(density_order.keys())[self.target_material_order_idx]` 选按钮，或先按密度排好 `chosen_materials` 再与按钮 `zip`。

### 复算方法、正常对照与最小反例

证据脚本 [evidence/verify_density_qa.py](evidence/verify_density_qa.py) 从本地固定提交读取源码，只把无关的渲染/物理类换成桩：真实的 `DensityQAConfigManager`、`PhysicalQAConfigManager`、`PressButtonConfigManager`、`BenchTaskConfigManager`、`register`、`ButtonPressedCondition`、`ConditionSet` 都从提交的源文件加载；`VLABench.utils.utils.find_key_by_value` 用 `ast` 从真实源文件抽出执行（该模块顶层还会 import open3d/cv2/sklearn，本路径用不到）；`Button`/`RandomGeom`、按钮等实体类、`name2class_xml` 的 button 表项与实际未使用的任务基类用桩。**没有运行 MuJoCo 或渲染器。** 完整输出见 [evidence/verify_output.txt](evidence/verify_output.txt)。

对 seen（默认材料 `["wood","metal","stone"]`）与 unseen（`["rubber","glass","metal"]`）各枚举 seed 0–999：每次 `random.seed(seed)` 后新建 `DensityQAConfigManager("density_qa")` 并调用 `get_seen_task_config()` / `get_unseen_task_config()`，读取生成的按钮配置（每个按钮的 `subentities[0]["material"]`）、指令列表与 `conditions["press_button"]["target_button"]`。按 `DENSITY_ORDER = ["wood","rubber","water","glass","stone","metal"]` 给三个材料排升序，取指令要求的第 `target_material_order_idx` 个材料，找到承载该材料的按钮，再与条件里的按钮比较。

| 分割 | n | 名次 0 错/总 | 名次 1 错/总 | 名次 2 错/总 | 合计错配 |
| --- | ---: | ---: | ---: | ---: | ---: |
| seen | 1000 | 241/346 | 227/328 | 219/326 | **687/1000 (68.70%)** |
| unseen | 1000 | 241/346 | 214/326 | 207/328 | **662/1000 (66.20%)** |

- **理论对照**：三个不同材料共有 6 种按钮排列、3 个目标名次，18 种组合里只有 6 种满足 `chosen_materials[rank] == sorted[rank]`，即任意一个随机配置的正确率应为 1/3。实测按名次匹配的配置为 seen 313/1000（31.30%）、unseen 338/1000（33.80%），与 1/3 相符；按指令按对按钮时，`ConditionSet` 判成功的也正是这个比例。
- **反例（seed 0，seen）**：按钮为 `button0=metal, button1=stone, button2=wood`；指令要求最小密度（或能浮在水面），按 `DENSITY_ORDER` 正确材料是 `wood`，对应 `button2`；配置里的 `target_button` 是 `button0`。真实 `ButtonPressedCondition` 包在真实 `ConditionSet` 里：只按 `button2` → `is_met=False`（判失败）；只按 `button0` → `is_met=True`（判成功）。unseen 的 seed 0 同样：`button0=glass, button1=metal, button2=rubber`，正确是 `button2`（rubber），条件锁 `button0`，结果相同。
- **正常对照（seed 7，seen）**：按钮为 `button0=wood, button1=stone, button2=metal`，密度名次与按钮下标恰好一致；正确材料 `wood` 对应 `button0`，条件也是 `button0`；只按 `button0` → `is_met=True`。这说明脚本能通过真实条件函数同时得到 False 和 True，不是条件函数恒真/恒假。

### 替代解释、影响边界与未做项

- **是否本意就是“按钮按密度固定排序”？** 生成器没有把材料按密度排好：`random.sample` 后再 `zip(button_configs, chosen_mateials, geom_types)`，材料与按钮的对应是随机的；论文附录把任务描述为按物体材料判断相对密度并“press the button before the object ...”，按钮的 `subentities` 正是承载那些材料物体的位置。因此“按钮 0 永远是最小密度”与代码/论文都不符，除非作者本意是固定按钮顺序而随机材料只是装饰；若如此，指令里的密度描述就无法通过按钮顺序作答。更保守的结论是：**指令所问的物体、被渲染材料的物体与成功条件指定的按钮三者不一致**，而且是否一致取决于随机排列。
- **能说明什么**：任何直接加载 `density_qa` 环境并用其终止/成功标志统计成功率的运行，在约 2/3 的随机配置中会惩罚按指令按对按钮的 agent，并奖励按错按钮的 agent。`get_task_progress()` 对该类任务也调用 `conditions.is_met`，因此进度分数在同一批配置中同样反转。
- **不能说明什么**：本稿没有运行 MuJoCo 物理、渲染、VLA/VLM 推理或任何已发表策略，不能估计论文表 2/4/5/6 或图 5/16/17 的具体分数变化，也不能推断某一模型实际命中错配配置后的排名。公开的 5 个 policy track 文件（`configs/evaluation/tracks/track_{1,2,3,4,6}_*.json`，各 10 个任务、共 2,460 条配置）只覆盖 10 个 primitive 任务，不含 `density_qa`；`configs/evaluation/dim2task.json`（6 个维度、41 个任务名）的 `PhysicsLaw` 维度含 `density_qa` 与 `friction_qa`；论文附录表 6 也列出 Density QA。VLM 高层规划评测（`VLMEvaluator`）不读取这个 `target_button`，本稿不主张该层的分数变化。
- **未做项与后续**：没有运行完整 100 任务套件，没有下载或检查 `VLM/vlm_evaluation_v1.0` 的逐条 GT，没有检查真实 episode 日志；没有逐一审计其他 physical QA 任务（静态阅读中，`friction_qa` 按 `geom == target_geom_type`、`speed_of_sound_qa`/`thermal_expansion_qa` 按 `material == target_material`、`weight_qa` 由 `get_volume2target_button` 显式算按钮 id，均不采用“名次当按钮下标”的写法）。要量化榜单影响，需要固定 seed/配置清单重跑 `density_qa` 的专家轨迹与模型轨迹，比较修正前后成功率。
- **建议的回归测试**：seed 0 的 seen/unseen 必须让按正确材料按钮（button2）成功、按错误按钮（button0）失败；seed 7 作为已正确配置的对照；再加任意按钮排列的三组断言，要求正确按钮恒等于承载 `sorted_materials[rank]` 的按钮。

### 复核方式

```bash
git clone https://github.com/OpenMOSS/VLABench.git
git -C VLABench checkout cf588fe60c0c7282174fe979f5913170cfe69017
python evidence/verify_density_qa.py --repo ../VLABench --n 1000
```

本次运行环境：Windows，Python 3.12（仅需 numpy 与标准库；`--repo` 指向克隆目录）。输出会打印提交号、三个文件的 SHA-256、每个 split 的错配计数、seed 0/7 对照和真实 `ButtonPressedCondition`/`ConditionSet` 的 True/False 结果。本稿附件是原创脚本；不内嵌或再分发 VLABench 的源码、模型权重或数据，只按固定提交链接引用（上游 MIT）。

### 附件清单

| 文件 | 用途 | 来源与许可 | 可公开范围 |
| --- | --- | --- | --- |
| [evidence/verify_density_qa.py](evidence/verify_density_qa.py) | 从固定提交加载真实配置生成器与条件函数；统计 1000 seed 的按钮-名次错配；运行 seed 0/7 反例与对照 | 本次独立编写的原创脚本（Python 标准库 + numpy），按 paper-broadside 规则以 MITNC-1.0 提供 | 完全公开，不含隐私、密钥或受限材料 |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 固定提交、SHA-256、全部统计、正反例与真实条件函数输出 | 本次运行生成，按 CC BY 4.0 提供 | 完全公开，仅含公开源码行号、随机种子和汇总数字 |

### AI 参与与利益关系

本调查的选题、源码阅读、证据脚本编写、1000-seed 复算与草稿撰写由 AI 助手（DeepSeek，经 DeepSeek Harness）完成；与 VLABench 作者、论文作者及 stlin256/paper-broadside 维护者无利益关系，没有财务或其他利益冲突。用户已明确授权本次任务无需逐稿人工确认、按仓库规则直接提交 Draft PR；尚未经过独立第三方人工科学复核。上游代码 MIT；论文为 arXiv 预印本，本稿只引用少量公开原文并链接固定版本。
