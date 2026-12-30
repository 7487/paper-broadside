# [新主张] RoboLab · 「三个香蕉」任务成功判据漏数箱内原有两根

## 一句话标题

RoboLab 公开版「三个香蕉」任务：成功判据漏数了箱内原有的两根

## 一分钟读懂

RoboLab 用模拟家务机器人测试通用策略，任务是否完成由代码里的成功条件自动判定。其中“三个香蕉”任务开始时灰箱里已有两根，目标是凑够三根。公开版却只检查后来放进去的三根候选，不检查原来两根是否还在。于是假设一根新香蕉放进箱、原有的一根同时离开，箱里仍只有两根，却可能被记为完成。这里只核对公开代码和状态组合，未运行机器人，也不量化论文成绩变化。

## 原说法

论文 §III-C 与 Table IV 把 Succ% 定义为完整完成任务的回合比例。该任务题面要求灰箱里有 3（three）根香蕉，specific 写直到箱内恰好三根。公开代码的初始场景显示箱内已有两根，目标是总数达到三根。

## 动手核对

假设所有在箱香蕉都脱离夹爪。公开版只数候选集合 banana、banana_01、banana_03 中“在箱且脱离”的根数，并要求等于 1。先看初始箱内 banana_02、banana_04：候选数和实际总数各是多少，谓词真假？再看假设状态：箱内是候选 banana_01 和原有 banana_02，各是多少，谓词真假？

## 核对结果

复算：初始有 0 根候选、实际 2 根，谓词为假；假设状态有 1 根候选、实际仍为 2 根，谓词却为真。离线运行官方判定函数穷举 32 种限定状态：被接受的 12 种里只有 3 种真有 3 根，相对于“总数等于 3”有 9 个假阳性。这是 CPU 逻辑核对，不是机器人实测。

## 证据边界

两根是假设的成员状态，未模拟其物理可达性；只有环境未冻结且终止步数大于 2 时首次触发，才据此记录成功，先成功后掉出不会重写。未运行仿真、策略或取得逐回合日志；论文表格所用提交未确认，不能推算实际误判率或分数变化。若原有两根始终留在箱内，剩下 8 种状态全部判对。

## 来源定位

https://arxiv.org/html/2604.09860v4 §III-C、§IV-A、Table IV 的 counting 行；https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/tasks/benchmark/bananas_in_bin_three.py#L20-L35 固定提交 364f1b88 的成功项；同提交 robolab/core/environments/env.py#L97-L110，以及 robolab/eval/summarize.py#L163-L202。

## 调查记录

以下保留支撑导读的公开来源、公式与代码定位、复算、反例、局限、AI 参与及许可细节。

### 1. 对象、版本与查重

- **论文**：Jenai Xuning Yang、Rishit Dagli、Alex Zook、Hugo Hadfield、Ankit Goyal、Stan Birchfield、Fabio Ramos、Jonathan Tremblay，*RoboLab: A High-Fidelity Simulation Benchmark for Analysis of Task Generalist Policies*，RSS 2026（arXiv 元数据 `journal_ref: Robotics: Science and Systems XXII`）；核对版本 [arXiv:2604.09860v4](https://arxiv.org/abs/2604.09860v4)（2026-08-14 更新，[HTML](https://arxiv.org/html/2604.09860v4)）。
- **原文位置**：§III-C “Metrics for Evaluation”（任务成功与归一化分数）；§IV-A（RoboLab-120 每任务重复 10 回合）；Table IV “Capability metrics per task category” 的 `counting` 行（`# = 7`）。
- **官方代码与资产**：[`NVlabs/RoboLab@364f1b88`](https://github.com/NVlabs/RoboLab/tree/364f1b8888b6e15f45a87bc918f815cc5ac845ab)，2026-12-11；2026-12-30 再次查询 `main` 仍为该提交。下文行号均属此固定快照。本稿只读取/链接官方文件，不在附件中转载其源码、二进制模型或图片。
- **受影响任务**：[`robolab/tasks/benchmark/bananas_in_bin_three.py`](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/tasks/benchmark/bananas_in_bin_three.py)，类 `BananasInBinThreeTotalTask`。同目录的 `bananas_in_bin_one_more.py`、`bananas_in_crate.py` 只作对照。
- **查重**：2026-12-30 核对最新登记库 70 条记录与 GitHub 当时可见的 81 个 PR，未发现 RoboLab 或该香蕉计数任务的既有投稿／案件。上一轮由本会话提交的 EvaLearn 是不同论文，不在本次范围。
- **复算附件**：[`evidence/verify_robolab_banana_predicate.py`](evidence/verify_robolab_banana_predicate.py)、[`evidence/verify_output.txt`](evidence/verify_output.txt)、[`evidence/truth_table.csv`](evidence/truth_table.csv)。

### 2. 论文声称怎样算成功

论文把 RoboLab-120 定义为 120 个手工设计的任务；§III-C 说明用任务成功等指标评估策略，§IV-A 说明每个任务做 10 回合，Table IV 明示 `Succ%` 是“完整完成任务（fully complete the task）”的回合比例。Table IV 的 `counting` 类只有 7 个任务，却报告了很高的成功率，例如 π0.5 为 **65.7%**（score 0.75），π0-FAST 为 **44.3%**（score 0.59）。维护者公开的任务元数据数组有 120 条，其中 `attributes` 含 `counting` 的正好 7 条；`BananasInBinThreeTotalTask` 在该数组中**下标为 6（从 0 起），即全表第 7 条；按原件顺序筛选 counting 的 7 条后为第 2 条**（[`task_metadata.json` 第 129–147 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/tasks/_metadata/task_metadata.json#L129-L147)）。

受影响任务自己的题面（源码第 20–35 行）是：

- default：`Make sure there are 3 (three) bananas in the grey bin.`
- specific：`... add one more banana to the grey bin until there are exactly three bananas inside`

即初始已有两根，目标是让箱内的**总数**成为三根；`specific` 甚至明确写了 `exactly three`。这不是要求“随便有一根新香蕉在箱里，原来的可以不算”。

### 3. 官方判据实际只检查三根候选

[`bananas_in_bin_three.py` 第 20–35 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/tasks/benchmark/bananas_in_bin_three.py#L20-L35)：

```python
success = DoneTerm(
    func=object_in_container,
    params={"object": ["banana", "banana_01", "banana_03"], "container": "grey_bin",
            "logical": "choose", "K": 1, "require_gripper_detached": True,
            'require_contact_with': False})
```

而该任务的 `contact_object_list` 是 **全部五根**香蕉加 `grey_bin`、`table`（第 26 行）；五根香蕉的 USD 名称都实际存在。漏掉的 `banana_02`、`banana_04` 在环境里，只是没传给成功函数。

调用的 [`object_in_container` 第 272–314 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/core/task/conditionals.py#L272-L314) 只对 `object` 列表逐项检查“质心在开顶容器内”并按需要求夹爪脱离，然后调用 `evaluate_spatial_condition`。后者的向量化路径调用 [`evaluate_logicals_vectorized` 第 55–65 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/core/task/predicate_logic.py#L55-L65)，其中 `logical="choose"` 的精确定义是：

```python
return stacked.sum(dim=0) == N
```

这里 `N` 就是传入的 `K=1`。因此这个任务的成功布尔值在逻辑上化简为：

> **三根初始在箱外的候选 `{banana, banana_01, banana_03}` 中，恰好一根在箱内且已脱离夹爪；两根原有香蕉在不在箱内完全不影响结果。**

这不是名称只差一个后缀的近似计数：代码里没有另外检查 `banana_02`、`banana_04`，也没有把它们加回总数。

### 4. 公开版本如何记录回合 `success`

沿官方评测链核对：

1. [`robolab/core/environments/env.py` 第 97–110 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/core/environments/env.py#L97-L110) 对尚未冻结的终止环境，若 `ep_len <= 2` 视为物理伪影并正常重置；只有回合步数大于 2 才置 `_frozen_envs[eid] = True`，并把 `self._env_results[eid]` 设为 `bool(success_terms_fired(self.termination_manager, [eid])[0])`。已冻结环境不会再次进入该分支，因此先前写入的结果不会被后续状态重写。
2. [`termination_utils.py` 第 11–26 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/core/utils/termination_utils.py#L11-L26) 对所有名字以 `success` 开头的终止项取 OR；本任务的终止类恰好有一个名为 `success` 的项，即上面的 `object_in_container`。
3. [`env.py` 第 138–147 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/core/environments/env.py#L138-L147) 的 `get_env_results()` 把该值作为每条结果的 `'success'` 返回；[`robolab/eval/episode.py` 第 245–250 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/eval/episode.py#L245-L250) 直接把 `env.get_env_results()` 交给调用方。
4. [`robolab/eval/summarize.py` 第 163–202 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/eval/summarize.py#L163-L202) 的逐回合 summary 在 `success` 字段（第 168 行）读取 `env_result["success"]`；子任务 `score`（第 194–202 行）是**另外**从 HDF5 的 subtask score 或 events 最后分数读取。两者不是同一个值，不能把 `success` 的判据问题当作 `score` 必然同步出错。

因此公开代码的准确结论是：**这个任务的成功项确实进入公开版本记录的布尔 `success`**，并非演示文字或未用 helper。在环境尚未冻结、记录终止时步数大于 2、且该谓词首次触发为真的情形，它会写入成功；若先记录成功后才发生香蕉位移，后续状态不能用来解释或推翻已冻结的成功。本稿没有核实论文表格成绩由哪一个历史提交和协议产生，故对论文数值只作条件性推断。

### 5. 初始状态确有两根在箱内

任务指定的 [`assets/scenes/bananas_5_grey_bin.usda`](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/assets/scenes/bananas_5_grey_bin.usda) 是 Git-LFS 资产。固定提交中的指针 OID 为 `2a808fa6360bcfe6ad503e6c091ac11bb513154b40911196820126efd71f12c0`，实际取回的 USD 内容长度 10,604 字节，SHA-256 正是该 OID。同提交的仓库自带初始渲染 [`assets/scenes/_images/bananas_5_grey_bin.png`](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/assets/scenes/_images/bananas_5_grey_bin.png) 的 LFS OID 为 `a1a8eb7f900d78e3383e7ada67a9ad6297200b0627787612870c7a223a8ace78`，取回 PNG 的 SHA-256 与之相同；已亲自查看，画面是灰色箱内有**两根**香蕉、桌面另有三根。

USD 的世界坐标也与“箱内两根＝`banana_02`、`banana_04`”吻合（附件脚本从原始 USDA 解析，不靠人工抄坐标）：

| 对象 | 世界坐标平移 `(x, y, z)` / m | 到 `grey_bin` 中心水平距离 / m |
|---|---|---:|
| `grey_bin` | (0.5018, −0.2270, 0.0500) | 0 |
| `banana` | (0.4572, 0.1328, 0.0688) | 0.3625 |
| `banana_01` | (0.5052, 0.1755, 0.0917) | 0.4025 |
| `banana_02` | (0.4588, −0.2314, 0.0758) | **0.0433** |
| `banana_03` | (0.5302, 0.0160, 0.0684) | 0.2446 |
| `banana_04` | (0.5551, −0.2031, 0.0760) | **0.0584** |

两根离箱心最近的香蕉正是成功函数漏掉的 `banana_02`、`banana_04`；五根均在同一场景与 `contact_object_list` 中，USD 中两根原有香蕉并未被设为不可移动，判据代码也没有冻结或保证它们留在箱内的条件。初始在箱内实有 2 根；按下一节明确的“脱离且在箱”位定义，它们初始均未被夹持，故位和为 2，而谓词因候选位全为 0 而为假。

### 6. 在明确限定域内穷举 32 种状态

附件脚本只做离线布尔核验：从固定提交的原始 `predicate_logic.py` 抽取**未改写的** `evaluate_logicals_vectorized`（为兼容本机 Python 3.8，仅在内存中去掉类型注解，函数体原样编译），并读取任务源码 AST 里的 `success` 参数。

**每个位是什么：** 对五根香蕉各设一位，1 表示该香蕉通过 `object_in_container` 的单个对象检查——“在开顶箱内**且**夹爪脱离检查通过”，0 表示不是。脚本穷举这五个位的全部 $2^5=32$ 种指派，只把三根候选的位交给官方 `choose`。

**分母与解释范围：** 只有限定在“所有实际处于箱内的香蕉都通过脱离检查”的状态，位的个数才可直接解释为在箱总数；若某根被夹着却仍在箱内，它的位是 0，本表没有把它计作在箱。下面全部反例、真阳性和混淆矩阵均在该**全脱离的限定域**内；它不等于任意夹持状态的完整真实世界计数。记 $O$ 为原有两根中位为 1 的数量，$N$ 为三根候选中位为 1 的数量，$T=O+N$ 为“脱离且在箱”的总数（限定域内即实际在箱数）。官方谓词接受当且仅当 $N=1$，与 $O$ 无关。完整 32 行见 [`truth_table.csv`](evidence/truth_table.csv)，汇总：

| 状态 | 结果 |
|---|---|
| 初始 `{banana_02, banana_04}`（均未夹持） | $T=2$，谓词 **False** |
| 正常单调放入一根：`{banana_01, banana_02, banana_04}` | $T=3$，谓词 **True**（正确） |
| **反例**：`{banana_01, banana_02}` | $T=2$，谓词 **True（假阳性）** |
| 官方谓词判成功的 12 个状态（占 32 个的 12/32） | 脱离且在箱总数：$T=1$ 有 **3** 个，$T=2$ 有 **6** 个，$T=3$ 仅 **3** 个 |
| 目标为 $T=3$（32 个状态中 10 个） | TP=3，**FP=9**，FN=7，TN=13 |

**反例是假设的成员状态，不是已观测轨迹。** 设终止判定时箱内为 `{banana_01, banana_02}`，两根都通过脱离检查，则初始仍 False：候选位从 0 变 1；但 $T=2$，谓词变 True。逻辑上可把它理解为放入候选 `banana_01` 同时原有 `banana_04` 已离开的“位置替换”；它在几何上不要求畸形，但本稿未模拟，不能声称该搬放在物理引擎中一定可达或曾在任何模型轨迹中发生。结算时点也有限定：只有该状态在环境尚未冻结且终止步数大于 2 时首次触发，公开代码才会据此记录成功；若此前更早的成功已先触发，后来才碰掉一根，已记录的结果不会重写，本表不把那种历史当作误判。即使把题面宽读为“至少三根”，$T=1$ 或 $T=2$ 的 9 个被接受限定域状态仍全部违规；表中 7 个假阴性按 `specific` 的 **exactly three** 口径计算（例如限定域内实际正好三根，但 $N=3\ne1$ 判失败）。在“正常只增加、不碰出原有”的轨迹上谓词表现正确，所以这不是说所有成功回合都判错。

### 7. 旁证、可能解释与边界

- **相邻任务显示这像是沿用了“再放一根”的判据。** [`bananas_in_bin_one_more.py`](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/tasks/benchmark/bananas_in_bin_one_more.py#L17-L33) 的题面确实是“再放一根”，三根候选、`choose,K=1` 对它合理；`bananas_in_bin_three.py` 的 `success` 参数与之完全相同。对照 [`bananas_in_crate.py` 第 15–29 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/tasks/benchmark/bananas_in_crate.py#L15-L29)：源码注释写明该场景已有一根在箱内，它的成功项却列全五根、要求 `K=2`，并明说“crate 中恰好两根”；只有子任务的候选排除了已在箱内的那一根。两者对“总数目标是否计入初始占位”的处理相反，较弱的总数任务反而漏计。
- **仓库已有通用总计数原语，但本任务未使用。** [`conditionals.py` 第 1045–1074、1104–1130 行](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/robolab/core/task/conditionals.py#L1045-L1074) 提供 `get_object_count_in_container`／`object_count_in_container`，可对显式五根或 `object=None` 的全部香蕉求数量并按 `==, >=, ...` 判定；同提交 [`tests/test_counting_in_sim.py`](https://github.com/NVlabs/RoboLab/blob/364f1b8888b6e15f45a87bc918f815cc5ac845ab/tests/test_counting_in_sim.py#L1-L140) 明说启动 `BananasInBinThreeTotalTask` 检查对五根香蕉的计数。它检查的是通用 count helper，并没有断言该任务的 `BananasInBinTerminations.success` 已改用它；检索任务目录也没有调用这两个计数条件的任务。
- **不能确定的结果。** 本稿**没有运行 Isaac Sim、GPU 测试或任何策略**，没有逐回合日志，不能告诉读者 π0.5、π0-FAST 等模型是否实际碰掉过原有香蕉、9 个假阳性状态是否在已发表评测中出现过，也不能给出成功率会下降多少。$12/32$ 是谓词接受的 32 个状态占比；$9/12$ 是 12 个被接受状态中只有 1 或 2 根的比例；若把 FP 与 FN 合计为 16 个与目标 $T=3$ 不一致的判定，则其中 $9/16$ 为假阳性。这些只是限定域内抽象状态的计数，不是实际误判率、失败率或分数膨胀量。论文 Table IV 的汇总值不是逐任务结果，无法从它反推出本任务分数。固定提交内也未见逐回合策略结果；作者跑论文表格时的具体提交与协议未在本次核查中独立确认。
- **可能的替代解释。** 若作者本意仅是“新放进去恰好一根”，它对 `BananasInBinOneMoreTask` 成立；但不能解释为何同名 `ThreeTotal` 任务用同一谓词，更不能使最终实际仅一根或两根的回合满足“完整完成 three-total 任务”。初始谓词为 False、正常放入一根为 True 也都与“有缺陷总数判据”相容。是否存在未公开的额外进程级后处理或版本差异，本稿不能排除，欢迎作者提供协议、版本与原始回合记录。

### 8. 影响与修正方向

若官方公开提交就是论文评测所用实现，且在尚未冻结、步数大于 2 的首次成功记录时确实出现了上述 $T=1$ 或 $T=2$ 的限定域状态，则公开版本的 `success` 会给出假阳性，并可能传导到该任务记录的完整成功率、`counting` 类成功率及总体成功率。`summarize.py` 另行读取的 subtask `score` 不由这个布尔值自动决定，本稿未审计其是否或如何受事件路径影响；论文把 `Succ%` 定义为完整成功，故不能用部分分反驳对 `success` 字段的代码结论。当前证据只锁定公开代码中的**一个任务（120 个中的 1 个；7 个 counting 任务中的 1 个）**，不足以声称整个基准或所有成功数失实，也不能由模型总体成绩倒推真实发生率；实际影响须由作者用逐回合状态、冻结时点和日志核定。

修正时应让任务的成功条件基于**全部五根香蕉的实际总数**等于目标三根（或在题面明确改为只要求新增数量，但那样应改名且 `specific` 的 exactly three 仍需改），并加入反例回归：`{banana_01, banana_02}` 必须 False；实际三根但由两根新候选加一根原有组成的终态必须按所声明的 `exactly`／`at least` 目标判定。仓库已有总计数 helper 可供维护者评估是否接入，本稿不代替作者修改代码。

### 9. 附件、复算、AI 参与与许可

**环境与范围**：Windows，Python 3.8.3，PyTorch 1.10.1+cpu，`CUDA available=False`。只跑 CPU 布尔真值表；无模型 API、无模拟器、无网络请求。官方 `tests/test_counting_in_sim.py` 需要 CUDA，本次未执行，也不把未执行的测试说成已复现。

```text
python evidence/verify_robolab_banana_predicate.py \
  --robolab-dir /path/to/RoboLab \
  --scene-file /path/to/bananas_5_grey_bin.usda \
  --render-file /path/to/bananas_5_grey_bin.png \
  --table-output truth_table.csv --output verify_output.txt
```

`--robolab-dir` 为固定提交的官方检出；两个资产参数指向 Git LFS 的**实际内容**而非 130 字节指针。脚本对 8 个官方源码、场景和渲染图逐一核对 SHA-256，哈希不符会中止。

- [`evidence/verify_robolab_banana_predicate.py`](evidence/verify_robolab_banana_predicate.py)：本次原创离线核验脚本（与正文均按仓库现行 **MITNC-1.0（No Claude）**贡献；未使用 Claude，未复制第三方源码）；抽取官方函数的 AST、读取任务参数与 USD、跑 32 状态并生成 CSV。本次修订明确打印位定义与全脱离限定域，将“实际总数”列改名为 `detached_inside_total`，反例称为假设的成员状态。边界见脚本说明。
- [`evidence/verify_output.txt`](evidence/verify_output.txt)：重新生成的实际 UTF-8 输出，含全部哈希、题面、参数、坐标距离、位定义和限定域、假想反例与混淆矩阵（原始输出数据 CC BY 4.0）。
- [`evidence/truth_table.csv`](evidence/truth_table.csv)：重新生成的 32 行限定域状态表。五列 `*_detached_inside` 是每根香蕉“在箱且通过夹爪脱离检查”的位；`candidates_detached_inside`、`initial_occupants_detached_inside`、`detached_inside_total` 分别给出候选、原有香蕉与全部五根的位和；另有官方谓词值、目标 `total==3` 与分类。只有全脱离限定域中，位和才解释为实际在箱总数（原创数据 CC BY 4.0）。可用任意表格软件复核全部计数。

三份附件均为原创，不含个人信息、模型权重、策略日志、未授权图片或其他第三方原文；场景图片只在正文链接官方固定版本，下载件仅用于私下有哈希核对的观察，不随投稿转载。

- **AI 参与**：候选检索、论文/代码核查、布尔复算、脚本/正文撰写由 AI 助手 **DeepSeek V4.1 Flash（经 DeepSeek Harness）**完成；使用 shell、GitHub API／公开仓库、arXiv、PyTorch CPU。先由 AI 子任务初筛同一线索，主助手随后重新读取固定源文件、核对哈希、另写并运行最终脚本。未调用被评机器人策略或模型 API，未联系作者或第三方举报。
- **独立性与利益关系**：投稿人与 NVIDIA、RoboLab 作者及 RSS 无隶属、资助、经济或声誉合作关系；本稿是代码级自动辅助核查，不是人工同行评审，不是对数据造假、主观意图或个人责任的认定。
- **操作者确认**：操作者已亲自核对公开的八段定稿、完整调查记录、互动问题与揭晓文案、重新生成的附件及复制出的证据卡，确认技术修订、本次重排和最终公开范围并同意公开；明确同意原创正文／核验脚本按仓库现行 **MITNC-1.0（No Claude）**、原创输出与 CSV 按 **CC BY 4.0** 授权。AI 已在官方投稿表单实际切换「原说法 → 动手核对 → 揭晓结果」，确认动手步骤不提前显示结果，并复制完整证据卡向操作者展示；复制的分享文案含标题、导读、原说法、操作、结果、边界与来源，可脱离正文阅读。此次确认覆盖前述边界、位定义、定位、重生成脚本／日志／CSV及八段 GenUI 定稿；不授权 AI 自行合并或联系作者。

### 10. 希望作者／维护者核查的问题

1. `BananasInBinThreeTotalTask` 的 `success` 是否应名为并实现“三根总数”？若是，请修正为对全部五根的计数，检查并重算该任务经 `success` 字段进入的完整成功率、`counting`／总体汇总，并核对另行记录的 subtask `score` 是否需要联动；若是另一套设计，请解释为何在限定域中实际总数 1 或 2 可算 `fully complete`。
2. 能否提供该任务在论文各策略下被判成功回合的终态成员（或逐回合结果），以量化 9 个假阳性接受状态是否出现过及对 Table IV 的影响？在原始记录公开前，本稿明确把这项影响留作未测。
