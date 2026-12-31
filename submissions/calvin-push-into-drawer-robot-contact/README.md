# 新主张 · https://arxiv.org/abs/2112.03227v4

## 一句话标题

CALVIN 推积木入抽屉的评分程序会漏掉最后一帧的机械臂接触

## 一分钟读懂

CALVIN 用“把积木推进抽屉”测试机器人能否按指令操作。按评分函数的说明，动作结束时，机械臂的任何部位都不应与积木接触。假设积木起初只接触桌面，最后同时接触抽屉和机械臂的一根手指。将这两帧的接触记录输入原程序，程序仍判定任务成功。这可能使连续任务提前进入下一步。这里用的是合成记录，无法据此估计实际误判次数。

## 原说法

评分函数说明要求，机械臂在动作开始和结束时均不得接触积木。CALVIN 预印本第 4 版的任务表要求将积木推入抽屉，且积木在第一帧接触桌面。表中未明确禁止机械臂在最后一帧接触积木。

## 动手核对

单独核对程序如何排除机械臂接触。假设机械臂编号为 7，部件编号为 0。接触记录的格式为（物体编号，部件编号）。先判断整数 7 是否属于集合 {(7, 0)}。再取每条记录的第一项组成新集合，重复判断。哪种比较方式能检出机械臂接触？

## 核对结果

整数 7 与编号对 (7, 0) 不相等，因此 7 不属于原集合。只保留物体编号后，新集合 {7} 包含 7。用合成记录测试，末帧积木只接触抽屉时，两种判据均判定成功。增加一条手指接触记录后，原函数仍判定成功，按物体编号排除机械臂接触的对照函数判定失败。

## 证据边界

任务设计者也可能允许末帧接触，函数说明尚未同步，需向维护者核实。接触记录不能证明夹持、积木已在屉内或动作实际可行。要估计成绩影响，还需用真实轨迹逐帧重算。

## 来源定位

https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/envs/tasks.py#L201-L226 CALVIN 环境版本 1431a46，push_object_into 第 205 行写明禁触，第 219–225 行构造接触集合并判定成功。对照 arXiv:2112.03227v4 的两处 Push into drawer 任务说明。

## 调查记录

### 论文、代码与版本定位

- **论文**：Oier Mees, Lukas Hermann, Erick Rosete-Beas, Wolfram Burgard, *CALVIN: A Benchmark for Language-Conditioned Policy Learning for Long-Horizon Robot Manipulation Tasks*，*IEEE Robotics and Automation Letters*, vol. 7, issue 3, pp. 7327–7334, 2022-07，DOI：[10.1109/LRA.2022.3180108](https://doi.org/10.1109/lra.2022.3180108)，预印本 [arXiv:2112.03227v4](https://arxiv.org/abs/2112.03227v4)（2022-07-13 更新）。
- **主仓库**：[`mees/calvin`](https://github.com/mees/calvin/tree/fa03f01f19c65920e18cf37398a9ce859274af76) `main` 提交 `fa03f01f19c65920e18cf37398a9ce859274af76`（2025-09-08）。
  - 任务配置：[`new_playtable_tasks.yaml#L51`](https://github.com/mees/calvin/blob/fa03f01f19c65920e18cf37398a9ce859274af76/calvin_models/conf/callbacks/rollout/tasks/new_playtable_tasks.yaml#L51)（SHA-256：`6e905de3ca05118efdd8a51f8a7756ec6e61ffdb2b9b6a2843f0b7e0e9e51dcf`）。
  - LH-MTLC 评测入口：[`evaluate_policy.py#L172`](https://github.com/mees/calvin/blob/fa03f01f19c65920e18cf37398a9ce859274af76/calvin_models/calvin_agent/evaluation/evaluate_policy.py#L172)（SHA-256：`b85dfdbfe5dffc79c75ee744a946eeeb04142bbd8a832ba45842a9fb3ad7aacf`）。
  - MTLC 单步评测入口：[`evaluate_policy_singlestep.py#L53`](https://github.com/mees/calvin/blob/fa03f01f19c65920e18cf37398a9ce859274af76/calvin_models/calvin_agent/evaluation/evaluate_policy_singlestep.py#L53)（SHA-256：`ba21ef9f12e137322e267dcf0df95b7fbdc255f639e70c623cadc1861b3e7a0f`）。
  - 序列生成脚本：[`multistep_sequences.py`](https://github.com/mees/calvin/blob/fa03f01f19c65920e18cf37398a9ce859274af76/calvin_models/calvin_agent/evaluation/multistep_sequences.py)（第 48、227、315、330、351、367 行；SHA-256：`fbd08f8501b1c96ce564b085881e31a48396e9ab1aebdda1e75570e3387fad29`）。
- **环境子模块 `calvin_env`**：
  - `mees/calvin` 固定的子模块提交：[`1431a46bd36bde5903fb6345e68b5ccc30def666`](https://github.com/mees/calvin_env/tree/1431a46bd36bde5903fb6345e68b5ccc30def666)（2022-04-29）。
  - `mees/calvin_env` 的 `main` 分支最新提交：[`797142c588c21e76717268b7b430958dbd13bf48`](https://github.com/mees/calvin_env/tree/797142c588c21e76717268b7b430958dbd13bf48)（2022-12-23）。
  - 缺陷文件：[`calvin_env/envs/tasks.py#L201-L226`](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/envs/tasks.py#L201-L226)（两个提交逐字节相同，SHA-256：`bca84af6249b2fd2404d1bd17318c7f3cf640acc329d3a26306b29149fc00e1a`）。
  - `push_object_into` 自初始提交 `2312e99354913675a35cba284b2eae0eb729502c`（2021-11-02）起未改动；`tasks.py` 自 `c7377a6485be43f037f4a0b02e525c8c6e8d24b0`（2022-03-25）起未改动。
  - 相关数据结构来源：[`robot.py#L75`](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/robot/robot.py#L75)、[`robot.py#L209-L210`](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/robot/robot.py#L209-L210)、[`movable_object.py#L85`](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/scene/objects/movable_object.py#L85)、[`fixed_object.py#L21-L25`](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/scene/objects/fixed_object.py#L21-L25)。
- 核查日期：2026-12-30。

### 核心发现

`calvin_env/envs/tasks.py` 中 `Tasks.push_object_into`（第 201–226 行）的文档字符串明确写着：

> `"The robot may neither touch the object at start nor end."`

其返回条件（第 212–226 行）尝试通过 `robot_uid not in start_contacts | end_contacts` 禁止起始帧与结束帧的机械臂接触：

```python
robot_uid = start_info["robot_info"]["uid"]

src_uid = start_info["scene_info"]["fixed_objects"][src_body]["uid"]
src_link_id = start_info["scene_info"]["fixed_objects"][src_body]["links"][src_link]
dest_uid = end_info["scene_info"]["fixed_objects"][dest_body]["uid"]
dest_link_id = end_info["scene_info"]["fixed_objects"][dest_body]["links"][dest_link]

start_contacts = set((c[2], c[4]) for c in start_info["scene_info"]["movable_objects"][obj_name]["contacts"])
end_contacts = set((c[2], c[4]) for c in end_info["scene_info"]["movable_objects"][obj_name]["contacts"])
return (
    robot_uid not in start_contacts | end_contacts
    and len(start_contacts) == 1
    and (src_uid, src_link_id) in start_contacts
    and (dest_uid, dest_link_id) in end_contacts
)
```

存在明确的类型错配：

1. `robot_uid` 是 PyBullet `p.loadURDF(...)` 返回的整数 `int`（`robot.py` 第 75、209 行）。
2. `start_contacts` 和 `end_contacts` 是由 `(c[2], c[4])` 构成的二元组集合 `set[tuple[int, int]]`，分别表示 `(bodyUniqueIdB, linkIndexB)`（[`movable_object.py#L85`](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/scene/objects/movable_object.py#L85) 仅调用 `getContactPoints` 读取原始接触列表；[`calvin_env/envs/tasks.py`](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/envs/tasks.py#L75-L192) 第 75、103–104、136–137、146、166–167、192 行均按此约定读取 `c[2]` 和 `c[4]`）。
3. 在 Python 中，`int` 永远不等于任何二元组，因此 `robot_uid not in start_contacts | end_contacts` **恒为 `True`**。

具体影响分为起始帧和结束帧两面：

- **起始帧**：第 223–224 行仍要求 `len(start_contacts) == 1 and (src_uid, src_link_id) in start_contacts`。由于 `table` 与 `robot` 是不同 URDF 刚体（`src_uid != robot_uid`），起始帧仍会被间接限制为不能接触机械臂。
- **结束帧**：既没有 `len(end_contacts) == 1`，也没有有效的 `robot_uid` 排除检查。只要积木在起始帧只接触 `table/base_link`，并在结束帧的接触集合中包含 `(table.uid, drawer_link_id)`，即使末帧接触集合同时含机械臂某 link 的接触记录（单个手指接触记录不能证明实际夹持或物理可达），甚至同时仍接触 `table/base_link` 或其他物体，`push_object_into` 也会直接返回 `True`。

与同一文件 `calvin_env/envs/tasks.py` 中其他方法的对照表明，当前实现与文档字符串及同文件其余方法不一致，具体设计意图仍待上游澄清：

| 方法（行号） | `robot_uid` 检查方式 | 是否正确比较 body UID |
| --- | --- | --- |
| `rotate_object`（第 75–77 行） | `end_contacts = set(c[2] ...)`，`robot_uid = {uid}`，`len(end_contacts - robot_uid) == 0` | 是 |
| `push_object`（第 101–104 行） | `if c[2] != robot_uid` | 是 |
| `lift_object`（第 135–137、151–152 行） | `end_contacts = set(c[2] ...)`，`robot_uid in end_contacts`（第 151 行起始帧限制被注释） | 是 |
| `place_object`（第 166–172、181–197 行） | `robot_contacts_end = set(c[2] ...)`，`if obj_uid in robot_contacts_end: return False` | 是 |
| `push_object_into`（第 212–226 行） | `robot_uid not in start_contacts \| end_contacts`（`int` 对二元组集合） | **否（恒为 `True`）** |

### 调用路径与受影响范围

1. **任务配置**：`new_playtable_tasks.yaml` 是 `calvin_models/conf/callbacks/rollout/tasks/` 目录下唯一的任务配置文件，第 51 行注册：
   ```yaml
   push_into_drawer: [push_object_into, ['block_red', 'block_blue', 'block_pink'], 'table', 'base_link', 'table', 'drawer_link']
   ```
   当 `obj_name` 为列表时，第 207–211 行对三块积木取 `any(...)`，任一积木触发上述条件即判成功。
2. **逐步判定（两个评测入口行为不同）**：
   - **单步评测 MTLC**（[`evaluate_policy_singlestep.py#L22-L60`](https://github.com/mees/calvin/blob/fa03f01f19c65920e18cf37398a9ce859274af76/calvin_models/calvin_agent/evaluation/evaluate_policy_singlestep.py#L22-L60)）：第 53 行在每步 rollout 后调用 `task_oracle.get_task_info_for_set(start_info, current_info, {task})`，命中即返回 `True` 结束本次 rollout，下一条样本会重新 `env.reset(...)`（第 26–28、38 行）。
   - **长链评测 LH-MTLC**（[`evaluate_policy.py#L131-L179`](https://github.com/mees/calvin/blob/fa03f01f19c65920e18cf37398a9ce859274af76/calvin_models/calvin_agent/evaluation/evaluate_policy.py#L131-L179)）：第 172 行在每步调用同一函数，命中返回 `True` 后，外层循环（第 138–143 行）才会在**同一场景状态**下继续评估下一子任务。
3. **数据集自动标注**：按 `arXiv:2112.03227v4` 附录 B（`root.tex` 第 689–692 行），同一任务检测器还用于从录制轨迹的 64 帧窗口中程序化筛选任务标注。
4. **抽屉碰撞网格补充说明（仅作背景）**：核对了 `calvin_table_{A,B,C,D}.urdf`，四个环境的 `drawer_link`（均为关节索引 `3`，`base__drawer`）均仅使用 `../meshes/drawer_link_vhacd2.obj` 作为碰撞网格，没有单独的抽屉内底面 link；因此仅靠 `(dest_uid, dest_link_id)` 无法区分接触位置在抽屉内部还是外沿/侧壁。本投稿不将其单列为独立缺陷。
5. **在 LH-MTLC 基准计划链中的分布**：
   - 从 `arXiv:2112.03227v4` 源码包（SHA-256：`ed1bacd0427705e315ecb2785450d563c4db735a1fc2f27ff1d00f1a4af56ac0`）提取 `figures/eval_task_distribution.pdf`（SHA-256：`1a22bdd15ef301ebacbf0d0308b2786bd1443e1c6bd4ef365d6ed61de7f189e2`）的矢量柱宽，34 个柱全部精确落在 `k / 5000` 处（四舍五入后总和为 `5000`），其中 **`Push into drawer` 出现 138 次，占 5,000 个子任务的 `2.76%`（`138 / 5,000`）**。
   - 在 `multistep_sequences.py` 中，`push_into_drawer` 是类别 `9` 的唯一任务（第 48 行），且 `check_sequence` 要求 5 步序列类别互不重复（第 330 行），因此每条链最多出现一次：这 138 次**分布在 1,000 条计划评测链中的 138 条（`13.8%`）**。注意前序子任务失败会提前终止该链（`evaluate_policy.py` 第 142–143 行），因此 `138` 仅是计划中包含该任务的链数，不能据此确定实际执行到该任务的次数或误判次数。
   - 独立枚举 `get_sequences()` 的全部 `192` 个初始状态（不依赖 NumPy），得到 `109,920 / 1,017,816` 条无权有效 5 步序列（`10.80%`）；按 `np.array_split(range(1000), 192)`（前 40 个状态各抽 6 条、其余 152 个状态各抽 5 条）计算的**分层抽样期望**为 **141.29 / 1,000 条计划链**（占 5,000 个子任务的 `2.83%`），与论文矢量图中的 `138` 条计划链相近。

### 最小复现结果

为便于手算，卡片将机械臂编号设为 `7`。单独计算第 222 行的成员判断时，`7 not in {(7, 0)}` 为 `True`，而 `7 not in {uid for uid, link in {(7, 0)}}` 为 `False`。这一步省略了桌面和抽屉记录。完整对照在下表前两行，机械臂编号改用附件中的 `0`，保持桌面和抽屉接触不变，只增加一条末帧手指接触 `(0, 10)`。

附件 [`evidence/reproduce_push_object_into.py`](evidence/reproduce_push_object_into.py) 仅使用 Python 3 标准库：直接读取固定提交 `1431a46` 的 `calvin_env/envs/tasks.py`、校验 SHA-256、通过 `ast` 抽出 `Tasks.push_object_into` 的原函数体（移除装饰器，用普通列表作为输入，以列表子类替代 `ListConfig` 类型，避免引入仿真环境依赖），并与按 `c[2]` body UID 比较的参考实现对照。完整输出见 [`evidence/repro_output.json`](evidence/repro_output.json)（Python 3.12.3）：

- 直接类型演示：`robot_uid = 0`（`int`），`contacts_set = {(0, 10), (1, 3)}` 时：
  - `robot_uid not in contacts_set` 为 **`True`**；
  - `robot_uid not in {u for u, _ in contacts_set}` 为 **`False`**。

| 合成用例（起始帧 → 结束帧 `(body_uid, link_id)`） | 原实现返回值 | 按 `c[2]` 校验的参考实现 | 说明 |
| --- | :---: | :---: | --- |
| `[(1, -1)]` → `[(1, 3)]` | `True` | `True` | 合法转移，结束时已脱离机械臂 |
| `[(1, -1)]` → `[(1, 3), (0, 10)]` | **`True`** | **`False`** | 结束时仍接触机械臂手指，原判据未排除该接触 |
| `[(1, -1)]` → `[(1, 3), (1, -1), (0, 10)]` | **`True`** | **`False`** | 结束时仍接触机械臂且仍接触桌面，原判据未排除该接触 |
| `[(1, -1), (0, 10)]` → `[(1, 3), (0, 10)]` | `False` | `False` | 起始帧被 `len(start_contacts) == 1` 间接拦截 |
| `[(1, -1)]` → `[(1, 3), (1, -1)]` | `True` | `True` | 无机械臂接触，仅同时接触桌面与抽屉（对照项） |

复现命令（无需安装额外依赖）：

```bash
python3 evidence/reproduce_push_object_into.py
python3 evidence/check_multistep_share.py
python3 evidence/check_task_dist_pdf.py --tarball /path/to/arXiv-2112.03227v4-src.tar.gz
```

`evidence/reproduce_push_object_into.py` 与 `evidence/check_multistep_share.py` 支持通过 `--tasks-py` / `--seq-py` 指定本地文件，默认从固定提交 URL 拉取并校验 SHA-256。

### 论文表述差异、替代解释与证据边界

- **论文正文 vs. 代码文档字符串**：在 `arXiv:2112.03227v4` 的 `tab:all_tasks`（`root.tex` 第 409–411 行）和附录 `tab:all_tasks2`（`root.tex` 第 653–654 行）中，`Push into drawer` 的文字描述为 *"The object has to be pushed into the drawer. It has to touch the table surface in the first frame."*。与 `Stack blocks`（明确写了结束帧不得接触夹爪）不同，**论文表格并未明文写出结束帧禁止机械臂接触**。这一约束明文出现在 `Tasks.push_object_into` 文档字符串（第 205 行）并对应第 222 行失效的表达式。
- **是否可能是有意改动？** 同文件 `tasks.py` 的 `lift_object` 第 151 行在提交 `37c8abe8`（2022-02-17）中被显式注释掉以放宽限制；相比之下，`push_object_into` 第 222 行保留了有效语法但语义恒真的表达式，自初始提交 `2312e993` 起从未改动。这表明当前实现与文档字符串及同文件其余方法不一致，但究竟是有意放宽还是编码失误，仍待上游维护者澄清。
- **未核查的内容与影响边界**：
  - 未运行 PyBullet 物理仿真或重跑任何已发表模型权重（如 MCIL 及后续 VLA 基线）的 rollout；单个手指接触记录本身不能证明实际夹持或物理可达。
  - 未下载和统计真实数据集（如 `auto_lang_ann.npy`）或策略日志中，究竟有多少 `push_into_drawer` 样本在结束帧仍接触机械臂。
  - 因此，**本投稿不声称任何已发表论文的总体成功率或平均链长已被抬高了某个具体数值**；它仅确立官方评测代码中存在一处可确定复现的类型错配，并给出计划中包含该任务的 LH-MTLC 链数（`138` 条，占 1,000 条计划链的 `13.8%`；该任务在 5,000 个子任务中占 `2.76%`，但因前序失败会提前终止，不代表实际执行次数或误判次数）。
  - 仅核对了 `arXiv:2112.03227v4` LaTeX 源码与 Crossref 期刊元数据，未核对 IEEE 期刊正式排版 PDF（`10.1109/LRA.2022.3180108`）正文措辞是否与预印本完全一致。
  - 未用 NumPy 重跑 `np.random.seed(i)` 复现论文确切的 1,000 条采样链，而是结合论文矢量图测量与纯标准库精确枚举进行相互核对。

### 查重与既有讨论

- 2026-12-31 补查发现，稍后提交的 [PR #92](https://github.com/stlin256/paper-broadside/pull/92) 讨论同一处类型错配，另提供了 PyBullet 接触快照。两稿共用上游判据，宜按同一问题登记并分别署名。本稿的五组输入是合成记录，未运行该稿的仿真。
- 初次投稿前已查重 [registry.json](https://stlin256.github.io/paper-broadside/registry.json)（核查时含 `PIR-2026-000031` 至 `PIR-2026-000070`）及 [`stlin256/paper-broadside` 全部 PR（#1–#90）](https://github.com/stlin256/paper-broadside/pulls)，搜索 `calvin` 返回为空，未见重复登记或相关 PR。
- 已检索 `mees/calvin` 与 `mees/calvin_env` 的 Issues/PRs：已知讨论（如 `mees/calvin#113`、`#32`、`calvin_env#5`）针对旧数据集标注与 `rotate_object` / `push_object` 新规则不一致，未见提及 `push_object_into` 第 222 行类型错配的 issue 或修复提交。
- 已核对后续论文 Yuanzhi He, Qiming Wang, Jiayu Xu, *Benchmark-path fidelity in parallel robot-policy evaluation: a CALVIN case study*（*The Journal of Supercomputing*, 2026, 82:810，DOI [`10.1007/s11227-026-08965-w`](https://doi.org/10.1007/s11227-026-08965-w)，全文 29 页）：该文在 CALVIN 场景 D 上仅探测 `turn_on_led`、`open_drawer`、`push_blue_block_right` 三个子任务（§4.3、表 3），讨论的是用户侧导出截断（`H=8`）与开环教师重放起点差异，明确声明使用未修改的官方 task oracle 且问题源于作者自己的适配层（§4.2、§6、§6.3，并称 *"A benchmark-implementation audit of the official CALVIN code finds nothing"*，p. 12）；全文未提及 `push_into_drawer`、`push_object_into`、`robot_uid` 或 `start_contacts`/`end_contacts`。

### 希望澄清的问题

1. `push_into_drawer` 在 CALVIN 协议中是否预期禁止结束帧机械臂接触（如 `tasks.py` 文档字符串所述）？若是，修复为 `{c[2] for c in ...}` 后会对现有基线及榜单模型的 `push_into_drawer` 与 LH-MTLC 平均链长产生多大影响？
2. 若官方无意要求结束帧脱离机械臂，是否应修订 `tasks.py` 的文档字符串与失效判断式，并在论文说明中明确该任务允许持物触及 `drawer_link` 即判成功？

### 附件清单、许可与 AI 参与披露

| 文件 | 用途 | 来源 | 可公开范围与许可 |
| --- | --- | --- | --- |
| [`evidence/reproduce_push_object_into.py`](evidence/reproduce_push_object_into.py) | 校验固定提交 SHA-256 并以 AST 抽取原方法运行 5 组合成用例 | 本次原创（Python 3 标准库） | 可公开；按仓库 `MITNC-1.0` 提供 |
| [`evidence/repro_output.json`](evidence/repro_output.json) | 上述脚本于 2026-12-30 的实际输出 | 由上述脚本生成 | 可公开；按仓库 `CC BY 4.0` 提供 |
| [`evidence/check_multistep_share.py`](evidence/check_multistep_share.py) | 纯标准库枚举 192 个初始状态下 `push_into_drawer` 的理论占比 | 本次原创（Python 3 标准库） | 可公开；按仓库 `MITNC-1.0` 提供 |
| [`evidence/multistep_share.json`](evidence/multistep_share.json) | 上述脚本于 2026-12-30 的实际输出 | 由上述脚本生成 | 可公开；按仓库 `CC BY 4.0` 提供 |
| [`evidence/check_task_dist_pdf.py`](evidence/check_task_dist_pdf.py) | 解析 `arXiv:2112.03227v4` 矢量图柱宽并计算 5,000 子任务中各任务精确占比 | 本次原创（Python 3 标准库） | 可公开；按仓库 `MITNC-1.0` 提供 |
| [`evidence/task_dist_pdf.json`](evidence/task_dist_pdf.json) | 上述脚本读取 `eval_task_distribution.pdf` 的输出 | 由上述脚本生成 | 可公开；按仓库 `CC BY 4.0` 提供 |

“核心发现”一节直接摘录了上游 `mees/calvin_env` 的 [`calvin_env/envs/tasks.py#L212-L226`](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/calvin_env/envs/tasks.py#L212-L226)（及第 205 行文档字符串）用于核对问题；该摘录保留上游 [MIT 许可](https://github.com/mees/calvin_env/blob/1431a46bd36bde5903fb6345e68b5ccc30def666/LICENSE)（Copyright (c) 2021 Oier Mees），不在本仓库原创 `MITNC-1.0` 授权范围内。本次投稿不附带第三方论文原文、图像、原始 URDF/网格、数据集或大型日志；任务配置和论文短引均注明来源，第三方材料保留原许可。已检查所有附件不含个人信息、密钥、本地隐私路径或受限测试题目。

- **AI 参与披露**：本次调查由用户发起，使用 Google DeepMind Antigravity 中的 Gemini Helium 辅助检索公开代码与论文、查重、编写复现脚本、运行数值核对及起草本稿。所有引用的源代码行号、SHA-256 与脚本输出均在本地实际拉取并执行验证；未进行 PyBullet 仿真或模型重测。本轮由 OpenAI Codex 辅助整理八段正文、核对固定源码、重跑三份脚本并检查互动卡。复算输出与三份 JSON 一致。
- **独立性与利益关系**：无与 CALVIN 作者团队或相关基准竞争团队的已知利益关系。上述证据均来自同一上游 `mees/calvin` / `mees/calvin_env` 仓库及对应预印本，属同一来源组，不构成多组独立复现。
