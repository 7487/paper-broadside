# [新主张] LIBERO · 固定初始状态不保存夹具位姿

## 一句话标题

LIBERO 固定初始状态不存夹具位姿，评测重置会重抽夹具

## 一分钟读懂

LIBERO 是机器人操作基准，想让各方法从同一初始局面开始比较。维护者称 `.pruned_init` 初始状态文件控制评测随机性，每任务预存 50 条。复算公开代码发现：文件只存时间、机器人及可移动物体的关节位置和速度；柜子、灶台、酒架等夹具没有可动基座，位姿不在文件里。评测每轮先重置环境，重置会重新抽样夹具，再载入初始状态。所以同一文件下，每轮夹具位置仍可能不同：130 个任务中 88 个含这类夹具。这是文件复算加替身演示，非 MuJoCo 实测，对成功率的影响未测。

## 原说法

维护者在 LIBERO issue #27 回复：init_files 保存随机生成的初始状态，用于控制评测随机性，“so everyone has a fair comparison on this benchmark”。评测代码注释也称读取的是固定初始状态，随后用 `set_init_state()` 载入。

## 动手核对

固定提交 `bddl_base_domain.py` 602–616、775–777：夹具采样写入 `sim.model.body_pos/body_quat`。`metric.py` 109–117 每轮先 `env.reset()` 再 `set_init_state()`。数酒瓶上架任务 `.pruned_init` 首行 1＋9＋7×4＋3＋1＋37＝79 个数。猜 两次重置后酒架会挪吗？

## 核对结果

实测：130/130 个初始数组宽度均等于 1+nq+nv，夹具只计内部关节；131 处夹具区域全是 2cm×2cm；88/130 个任务含随机夹具，酒架等 3 类夹具占 0 个 qpos 槽位。替身抽样中可移动物体位置相同，酒架 xy 为 (−0.2590, −0.2557) 与 (−0.2617, −0.2556)。未跑 MuJoCo，后果属静态推断。

## 证据边界

夹具每次只可能在每轴 2cm 内挪动；仅 10 个 spatial 任务的柜子另有最多约 3.6° 的偏航。是否改变已发表成功率，要跑真实重置对照才能判断，影响可能很小。另一种解释是维护者有意保留夹具随机；但固定文件管不到夹具，仍与“控制评测随机性”的原话有出入。

## 来源定位

https://github.com/Lifelong-Robot-Learning/LIBERO/blob/8f1084e3132a39270c3a13ebe37270a43ece2a01/libero/lifelong/metric.py#L103-L117 提交 8f1084e（2026-12-31 查上游 master 同）；另见 bddl_base_domain.py#L602-L616、#L738-L777，env_wrapper.py#L118-L145，libero_tabletop_manipulation.py#L42-L52；robosuite v1.4.0（requirements.txt 指定）utils/binding_utils.py#L213-L241、#L1140-L1169；issue #27 下 Cranial-XIX 2024-08-01 回复。

## 调查记录

### 固定版本、日期与范围

- LIBERO：`Lifelong-Robot-Learning/LIBERO`，commit `8f1084e3132a39270c3a13ebe37270a43ece2a01`（提交日期 2025-03-15）；2026-12-31 用 GitHub API 查询上游 `master`，仍指向该提交。
- robosuite：v1.4.0，由 LIBERO `requirements.txt` 固定；核对 `robosuite/utils/binding_utils.py`、`robosuite/environments/base.py` 的 v1.4.0 标签版本。
- 范围：130 个 BDDL、130 个 `.pruned_init`、夹具资产 XML、LIBERO 与 robosuite 相关源码。未运行 MuJoCo/robosuite，无仿真 rollout，也没有改动上游仓库。
- 下面所有计数与范围数字来自本机运行 `evidence/verify_init_fixture_pose.py`（输出见 `evidence/verify_output.txt`）。脚本运行时用 `git show 8f1084e...:<path>` 只读固定提交，不读工作区。

### 代码路径与关键行号

- `libero/libero/envs/problems/libero_tabletop_manipulation.py:42-52`（其余 5 个同类 problem 文件同样）用 `get_object_fn(fixture_category)(name=..., joints=None)` 创建夹具：夹具没有 free joint，qpos 里没有基座位姿。
- `libero/libero/envs/bddl_base_domain.py:602-616` 为每个夹具的 `(On fixture table_region)` 初始化谓词建立 `MultiRegionRandomSampler` 并加入 `placement_initializer`；`:738` 在 `not self.deterministic_reset` 时进入采样；`:757-765` 每次 `_reset_internal()` 都调用 `placement_initializer.sample()`；`:766-777` 可移动物体写 `self.sim.data.set_joint_qpos()`，夹具写 `self.sim.model.body_pos[body_id]` 与 `self.sim.model.body_quat[body_id]`。
- `libero/libero/envs/env_wrapper.py:118-119` 的 `get_sim_state()` 返回 `sim.get_state().flatten()`；`:127-128` 的 `set_state()` 调 `sim.set_state_from_flattened()`；`:136-145` 的 `set_init_state()` 只走 `regenerate_obs_from_state()` → `set_state()` 这条路。
- robosuite v1.4.0 `robosuite/utils/binding_utils.py:213-241`：`MjSimState` 只有 `time`、`qpos`、`qvel`，`flatten()` 也只拼这三项；`:1140-1169`：`get_state()` 只取 time/qpos/qvel，`set_state_from_flattened()` 只写回 time/qpos/qvel。`model.body_pos`、`model.body_quat` 不在状态里。
- robosuite v1.4.0 `robosuite/environments/base.py:128` 默认 `deterministic_reset = False`；`:238-259` 的 `reset()` 做硬重置后调用 `_reset_internal()`。在 LIBERO 固定提交里 `git grep deterministic_reset` 只命中 `bddl_base_domain.py:738`，没有被设为 True。
- `libero/lifelong/metric.py:103-117`：第 103 行注释“get fixed init states to control the experiment randomness”，第 107 行 `init_states = torch.load(...)`，第 109 行 `for i in range(eval_loop_num)`，每轮第 110 行先 `env.reset()`，第 117 行才 `obs = env.set_init_state(init_states_)`；整份 metric.py 没有 `seed` 调用。`libero/lifelong/evaluate.py:247-260` 先 `env.reset()`、第 248 行才 `env.seed(cfg.seed)`、第 254 行读初始文件、第 260 行 `set_init_state()`，即这次 reset 之前没有设过种子。

### 输入与输出

- 输入：固定提交中的 130 个 BDDL、130 个 `.pruned_init`（torch 保存的 numpy 数组）、fixture 资产 XML、上述源码；全部经 `git show 8f1084e:...` 读取。
- 130/130 个 `.pruned_init` 都是形状 (50, D) 的 float64 数组；130/130 的 D 等于 `1+nq+nv`，其中 `nq = 9 + 7×N_obj + K_fixture_internal`、`nv = 9 + 6×N_obj + K_fixture_internal`（`K_fixture_internal` 为夹具内部滑轨/铰链关节数）。若夹具带 free joint 或基座位姿被存进状态，每个夹具会多出 7 个 qpos 与 6 个 qvel 槽位，D 对不上。
- 夹具初始化条目共 131 个（BDDL `:init` 中以非桌面夹具为主语的所有 `On` 谓词；另有 9 个 `Open/Close/Turnon` 谓词不涉及位姿）。131 个区域的 x、y 宽度全部为 0.02 m，最大偏航范围 0.06283 rad（约 3.6°）。
- 按任务去重 88/130 个任务至少有一个随机放置的夹具。按条目计：wooden_cabinet 38、flat_stove 34、wine_rack 17、desk_caddy（桌面收纳架）14、white_cabinet 12、wooden_two_layer_shelf（两层架）10、microwave 6。
- qpos 中占 0 个槽位的夹具类别：desk_caddy、wine_rack、wooden_two_layer_shelf（3 类）。
- 8 个任务把可移动物体初始化在非桌面夹具的 site 上：3 个 `libero_90/KITCHEN_SCENE7_*`（`white_bowl_1` 在 `microwave_1_top_side`）和 5 个 `libero_spatial` 任务（`akita_black_bowl_1/2` 在 `wooden_cabinet_1_top_region`、`wooden_cabinet_1_top_side`、`flat_stove_1_cook_region`）。
- 62 个任务的 goal 引用了非桌面夹具的名字或 site（如 `Turnon flat_stove_1`、`On ... flat_stove_1_cook_region`、`Open wooden_cabinet_1_middle_region`）。
- 对照任务 `libero_goal/put_the_wine_bottle_on_the_rack`：数组形状 (50, 79)；4 个可移动物体（碗、奶油奶酪、酒瓶、盘子）＋柜子 3 个滑轨＋灶台 1 个旋钮 → nq=41、nv=37、1+nq+nv=79；`wine_rack_1` 计 0 个关节。其 `wine_rack_region` 的 ranges 为 `[[-0.27, -0.27, -0.25, -0.25]]`，偏航范围 `[3.141592653589793, 3.141592653589793]`（定值，不随重置变化）。

### 正常对照、最小反例与静态/实测区分

- 实测部分：上述计数、数组形状、区域范围和示例数值，都是本机对固定提交文件的读取与计算。
- 标注为“替身”的部分不是仿真：脚本只复现已经核对过的两步数据流——reset 从 BDDL 矩形采夹具 xy，`set_init_state` 只把存储数组的 time/qpos/qvel 写回。对相同的状态 0、相同的初始数组，用两个 RNG 种子（0/1）模拟两次重置：
  - 正常对照（可移动物体）：`wine_bottle_1` 的 xyz 两次都是 (-0.1942, -0.0372, 0.97)，完全一致，因为它来自存储数组的 qpos。
  - 最小反例（夹具）：`wine_rack_1` 的 xy 两次分别是 (-0.2590, -0.2557) 和 (-0.2617, -0.2556)，差 Δx=-0.0026 m、Δy=0.0001 m；整个采样矩形是 2cm×2cm，因此每轴最大可能差为 2cm。
- 静态推断（未运行）：在真实 robosuite 中，`set_state_from_flattened` 写 `data.qpos/qvel` 后 `model.body_pos/body_quat` 不变，因此同一初始状态在不同 reset 之后会对应不同的夹具位姿。这个后果没有用 MuJoCo 实测。

### 反证、已排除解释与可证伪条件

- “夹具位姿其实保存在 init 数组里”：130/130 的维度与只含夹具内部关节的公式一致；夹具以 `joints=None` 创建、无 free joint；robosuite 的 `MjSimState` 不含 `model.body_pos`。
- “`set_init_state` 会把夹具恢复到初始文件记录的位置”：`env_wrapper.py:136-145` 只调 `set_state_from_flattened`；v1.4.0 的 `binding_utils.py:1157-1169` 只写 time/qpos/qvel。
- “官方评测不会在加载初始状态前 reset”：`metric.py:109-117` 每轮先 `env.reset()` 再 `set_init_state()`；`evaluate.py:247-260` 也是先 reset 再设状态。
- “reset 可能走确定性分支、不重新采样”：robosuite v1.4.0 默认 `deterministic_reset=False`，LIBERO 固定提交没有把它设为 True；`bddl_base_domain.py:738` 的采样分支会被执行。
- “夹具不参与任务，随不随机无所谓”：62/130 个任务的 goal 引用非桌面夹具；131 个夹具初始化区域均存在且被采样；8 个任务还有可移动物体初始放在夹具 site 上。
- 能推翻本稿的情况：固定提交里某个夹具带 free joint 或以其他路径把基座位姿写进状态；`set_init_state` 实际恢复 `model.body_pos`；评测在 reset 前设了固定种子且后文不再改变。上述检查均未出现。

### 查重（2026-12-31）

- 用 `gh pr list --repo stlin256/paper-broadside --state all --limit 500` 拉取全部状态 PR，共 435 个，编号覆盖 1–442（7 个号未使用）。按标题匹配 LIBERO、fixture、robosuite、reset、init、初始状态、夹具：仅 #1、#7、#201、#285、#313、#364。其中 #1 是 LIBERO-Safety 约束检查器，#201 是 LIBERO PackNet 读档，#285/#313 是 LIBERO-Plus 文件名元数据，#7 是 LIBERO-Plus 负组合差距，#364 是 CaP-X robosuite 种子；均不涉及初始状态文件与夹具位姿。
- #432–#440 分别是 AgentBoard、WorkArena、BigCodeBench、LiveCodeBench、BigCodeBench、Deformable DETR、Lion、SegRNN 和一篇文档改动，与 LIBERO 无关。
- 上游 `main`（`f61d96eae0bd669c6e2419e11bd9416f493b86dd`）的 `submissions/` 中 LIBERO 相关目录只有 `libero-plus-compositional-gap`、`liberoplus-prompt-metadata`；`capx-robosuite-seed-dropped` 是 CaP-X 任务。GitHub code search `repo:stlin256/paper-broadside libero` 返回 28 个命中，逐项看均为上述案件、引用列表或登记数据。
- 上游 LIBERO 仓库 issue 搜索 `fixture` 无结果；issue #27 是提问如何生成 init 文件，回复即“原说法”所引。

### 局限与未做项

- 没有运行 MuJoCo/robosuite；夹具重采样对成功率的影响、是否让某些任务的起始状态失效，均未实测（本机没有安装 robosuite/mujoco）。
- 生成初始文件时的夹具位姿没有随文件保存，无法逐状态还原物体与夹具的错位量，也无法确定“本次 reset 采到的夹具”与“生成该状态时采到的夹具”差多少。
- 42/130 个任务不含非桌面夹具，不受此问题影响。
- 本稿只主张“固定 init 文件不能固定夹具基座位姿，且评测每轮重置会重新采样夹具”，不主张已发表分数有误，也不主张维护者造假。

### 复现与附件

- 环境：Windows，Python 3.11.9，numpy 2.4.2，torch 2.5.1+cu121，git 可用；需要一份 LIBERO 克隆（HEAD 为固定提交即可）。
- 命令：`python evidence/verify_init_fixture_pose.py --repo <LIBERO 克隆路径>`。脚本只调用 `git show 8f1084e...:<path>` 读取固定提交；退出码 0。Windows PowerShell 重定向可能写成 UTF-16，本目录的 `verify_output.txt` 是脚本 stdout 的 UTF-8 原样重定向。
- 附件清单（均在本目录 `evidence/` 下）：
  - [verify_init_fixture_pose.py](evidence/verify_init_fixture_pose.py)：原创核对脚本，用途是复算 130 个任务的数组宽度、夹具区域范围与替身对照；来源为本稿作者；按仓库 `LICENSE`（MITNC-1.0，No Claude）提供；可公开。
  - [verify_output.txt](evidence/verify_output.txt)：上述脚本在本机的运行输出（日期 2026-12-31）；来源为本机运行；按 `DATA-LICENSE.md` 的 CC BY 4.0 提供；可公开。
  - [interactive-card-record.md](evidence/interactive-card-record.md)：在站点投稿页实际生成证据卡、依次切换“原说法／动手核对／揭晓结果”、反向检查并读回剪贴板的记录；本次运行生成，按 CC BY 4.0 提供；可公开。
  - [share-card.txt](evidence/share-card.txt)：从系统剪贴板读回的 7 行独立分享文案；本次运行生成，按 CC BY 4.0 提供；可公开。
  - 预览截图：[第1步](evidence/ui-step-1.png)、[第2步](evidence/ui-step-2.png)、[第3步](evidence/ui-step-3.png)、[整页](evidence/ui-full-page.png)；本次运行生成，按 CC BY 4.0 提供；可公开。
  - 未内嵌上游源码、BDDL 或初始状态文件；上游代码与数据仅以固定 HTTPS 链接引用，不随本稿重新授权，可公开范围以原仓库许可为准。
### AI 参与

- AI 子代理 libero-scout 完成了初查、计数脚本、替身对照和初稿；AI 子代理 libero-finish 重跑了脚本、核对了源码行号、robosuite v1.4.0 源码与查重并定稿。未运行真实仿真，未做独立人工复核。无利益关系。
