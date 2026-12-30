# 新主张 · https://arxiv.org/abs/2402.14008

## 一句话标题

OlympiadBench 判分脚本反转参数顺序，错配多答案容差

## 一分钟读懂

OlympiadBench 用于评测模型解答数学与物理竞赛题的能力。部分题目包含多个答案，各自允许的数值误差不同。官方推理评测脚本将模型答案放在标准答案的位置，使容差可能绑定到错误的数值。使用真实题目标注构造候选答案后，能够复现本应拒绝的答案被接受，以及本应接受的答案被拒绝。

## 原说法

math_judger.py L67–69 约定 judge(exp1, exp2, precision) 默认 exp1 为标准答案，L102 按其索引绑 precision[idx]；auto_scoring_judge.py:378 与 math_judger.py:455 均按 (标准答案, 模型答案, 容差) 调用。

## 动手核对

看 ba5b26a7e284 的 judge.py:84 传参顺序 (model_answer, final_answer[0], precisions)。用 id=1350（标注 '142, 293.6'，容差 [1.0, 0.1]）测人工候选 '293.0, 142' 与 '293.6, 142.5'，并测单答案 ('5','500.5',0.1) 正反序。

## 核对结果

真实 sympy+antlr4 实测：反序调用 judge.py:84 时，应拒绝候选 '293.0, 142'（差 0.6>0.1）判 True，应接受候选 '293.6, 142.5'（差 0.5≤1.0）判 False；正序为 False/True。单答案 judge('5','500.5',0.1) 为 False 而反序为 True。

## 证据边界

反例使用真实题目标注和人工构造的候选输出。已发现 8 道含不等分项容差的纯文本候选题，尚未逐题验证实际误判。缺少历史模型输出及确切实验快照，无法量化论文成绩变化。上游 Issue #20 已先期披露参数顺序问题。

## 来源定位

https://github.com/OpenBMB/OlympiadBench/blob/ba5b26a7e2849940b598a9159c1190daa2b9175f/inference/judge.py#L76-L90 L78/L84/L87/L89；同仓 math_judger.py L67–69/L101–109/L170–189/L455、eval/auto_scoring_judge.py L378、Issue #20；数据集 Hothan/OlympiadBench（id=1350，Apache-2.0）；论文 arXiv:2402.14008v2。

## 调查记录

> **先期披露与定性说明**：本投稿整理并独立复核了上游 Issue [`#20`](https://github.com/OpenBMB/OlympiadBench/issues/20)（`@damienen`，`2026-11-02T16:08:17Z`，`OPEN`，0 评论）已公开披露的参数反转问题，补充 `Hothan/OlympiadBench` 纯文本划分扫描、人工构造的双向判分反例（含单答案不对称反例）及同文件两处附带缺陷分析，**不主张首次发现**。本稿为待人工复核草稿，**未分配**任何 `PIR` / `EVID` / `EVT` 编号，**不**主张 ACL 2024 论文表格成绩虚高，亦**不**构成学术不端指控或动机推断。

### 一、基本信息、许可边界与查重

| 项目 | 信息 |
|---|---|
| 论文 | *OlympiadBench: A Challenging Benchmark for Promoting AGI with Olympiad-Level Bilingual Multimodal Scientific Problems*（Chaoqun He 等 14 人；ACL 2024 Main）<br>• `arXiv:2402.14008v1`：`2024-02-21T18:49:26Z`；`v2`：`2024-06-06T13:19:44Z`（许可：**`nonexclusive-distrib/1.0`**，本稿**零**论文正文原文摘录） |
| 官方代码仓库 | `OpenBMB/OlympiadBench`（许可：**`MIT License`**，`Copyright (c) 2024 OpenBMB`），`main` HEAD **`ba5b26a7e2849940b598a9159c1190daa2b9175f`**（`2025-06-08`） |
| 数据集 | `Hothan/OlympiadBench`（许可：**`Apache-2.0`**）；[`./evidence/affected_items.csv`](./evidence/affected_items.csv) 仅收录 `8` 条最小元数据字段，无完整题干 |
| 上游关联 Issue | [`#20`](https://github.com/OpenBMB/OlympiadBench/issues/20)（`2026-11-02T16:08:17Z`，参数反转，0 评论，无修复 PR）；[`#21`](https://github.com/OpenBMB/OlympiadBench/issues/21)（同作者，元组/区间维度）；[`#10`](https://github.com/OpenBMB/OlympiadBench/issues/10)（`2024-10-10`，询问 `auto_scoring_judge.py` 与 `judge.py` 差异，0 评论） |
| 目标仓库查重 | `stlin256/paper-broadside` @ `e1ceb6376258d88f2fed6e3e5629fd087eb4daf4`（共 `256` PR、`5` Issue）：`2402.14008`、`OlympiadBench`、`math_judger` 均 **`0` 命中** |
| 关联证据附件 | [`./evidence/repro_judge_arg_swap.py`](./evidence/repro_judge_arg_swap.py)、[`./evidence/affected_items.csv`](./evidence/affected_items.csv)、[`./evidence/sources.md`](./evidence/sources.md) |

### 二、核心代码差异（`ba5b26a7e284`）

- **与论文实验的关联**：仓库 `inference/readme.md` L4 说明 `inference/code` 为论文实验所用的评测代码，L16–L20 与 L28–L32 均指引用户运行 `python judge.py` 与 `python calculate_accuracy.py`（发布时仅微调部分提示词）。`README.md` L74 则另行链接 `eval/auto_scoring_judge.py`。
- **4 处反转调用（`inference/judge.py`）**：
  - `L78`（`Tuple` 分支）：`judger.judge(model_answer, question['final_answer'][0])`
  - **`L84`（含逗号的多容差列表分支，触发分项容差错配）**：`judger.judge(model_answer, question['final_answer'][0], precisions)`
  - `L87`（单容差分支）：`judger.judge(model_answer, question['final_answer'][0], precision)`
  - `L89`（默认容差分支）：`judger.judge(model_answer, question['final_answer'][0])`
- **对照约定与正确调用**：
  - `inference/code/math_judger.py` L67–L69：`judge(self, expression1, expression2, precision=1e-8)` 注释明确默认 `expression1` 为 `Ground_Truth`；L101–L102 取 `item1 = temp_list1[idx]` 与 `self.precision = precision[idx]` 绑定。
  - `eval/auto_scoring_judge.py` L378 与 `math_judger.py` L455 自测代码均按正确顺序 `(ground_truth, model_output, precision)` 调用。
- **两处附带已核实代码缺陷（`math_judger.py`）**：
  1. **`L109` 原地修改调用方容差列表**：`precision.remove(self.precision)` 直接修改传入的 `list` 对象（复现调用后，调用方持有的 `[1.0, 0.1]` 被清空为 `[]`）。若后续复用同一容差列表，将导致容差丢失。
  2. **`L170–L189` 默认 `include_percentage=True`**：`numerical_equal` 将候选参考值扩展为 `[reference / 100, reference, reference * 100]`，并使用绝对容差 `self.precision * 1.01`。在未涉及百分号的数值比对中，`judge('5', '500', 1e-8)` 与 `judge('5', '0.05', 1e-8)` 均返回 `True`（而 `10×` 偏差的 `judge('5', '50', 1e-8)` 返回 `False`）。
- **单答案不对称反例（人工构造，未取自历史模型输出）**：当默认百分比换算与绝对容差共同作用时，单答案数值比较也会因参数顺序不同改变判定：
  - `judge("5", "500.5", 0.1)` → **`False`**（扩展参考值 `500` 与 `500.5` 相差 `0.5 > 0.101`）。
  - `judge("500.5", "5", 0.1)` → **`True`**（扩展参考值 `5.005` 与 `5` 相差 `0.005 ≤ 0.101`）。

### 三、`Hothan/OlympiadBench` 纯文本 `OE_TO_*` 划分扫描与人工构造反例

经 [`./evidence/repro_judge_arg_swap.py`](./evidence/repro_judge_arg_swap.py) `--scan-hf` 复扫全部 `5` 个纯文本 `OE_TO_*` 划分（共 `2,673` 行），结果与 [`./evidence/affected_items.csv`](./evidence/affected_items.csv) 逐项一致：

| 划分（`OE_TO_*`） | 已扫描行数 | 不等分项容差候选题数 | 题目 ID（`error`） |
|---|---:|---:|---|
| `OE_TO_physics_en_COMP` | `236` | **`7`** | `1066` (`1e-2,1e-3`)、`1073` (`1e3,1e5`)、`1214` (`,1e-12`)、`1215` (`,1e-1`)、`1350` (`1e-0,1e-1`)、`1354` (`0,`)、`1482` (`,1e-3`，注：数据集中 `is_multiple_answer=false`) |
| `OE_TO_maths_zh_COMP` | `408` | **`1`** | `356` (`,1e-2`) |
| `OE_TO_physics_zh_CEE` | `115` | `0` | — |
| `OE_TO_maths_en_COMP` | `674` | `0` | — |
| `OE_TO_maths_zh_CEE` | `1,240` | `0` | — |

- **扫描口径与边界**：在已扫描的 `2,673` 道纯文本开放题中，发现 `8` 道具有不等分项容差标注的候选题目。其中 `1` 道（`id=1350`）已用于构造可复现的双向判分差异。尚未逐题证明其余题目均实际发生误判（本稿亦**不**将 `8/2,673` 表述为实际误判率）。`5` 个多模态 `OE_MM_*` 划分在本环境中触发 HTTP `429` 限流而**未能扫描**。
- **基于真实题目标注构造的判分反例（`OE_TO_physics_en_COMP` `id=1350`）**：`final_answer = ["142, 293.6"]`，`error = "1e-0,1e-1"`（对应容差 `[1.0, 0.1]`），`is_multiple_answer = true`，`answer_type = "Numerical"`。以下候选输出为人工构造，正确性按官方判分器的无序配对及标准答案容差绑定规则定义，未取自历史模型推理记录：
  - **按标准容差应拒绝的候选答案** `'293.0, 142'`（其中 `293.0` 与标准值 `293.6` 相差 `0.6`，超出 `0.1` 容差）：反序调用错误地将 `293.0` 绑上 `1.0` 容差，返回 **`True`**；正序调用返回 **`False`**。
  - **按标准容差应接受的候选答案** `'293.6, 142.5'`（`293.6` 精确，`142.5` 与 `142` 相差 `0.5 ≤ 1.0`）：反序调用错误地将 `142.5` 绑上 `0.1` 容差，返回 **`False`**；正序调用返回 **`True`**。

### 四、可能解释、严格边界与核查缺口

- **可能解释**：编写 `inference/judge.py` 时将常见的 `(prediction, reference)` 惯例误用于约定 `(Ground_Truth, prediction)` 的 `MathJudger.judge`；而 `eval/auto_scoring_judge.py` 与单元测试则遵守了原约定。`precision.remove` 与 `include_percentage=True` 属于常见的局部逻辑简化或继承写法。
- **触发范围与严格边界**：目前已确认，多答案不等容差与答案重排的组合能够触发容差错配。此外，默认百分比换算与绝对容差共同作用时，单答案数值比较也可能因参数顺序不同而改变判定。实际影响范围尚未完整统计。仓库未归档模型原始输出，**不能**宣称论文 ACL 2024 表格成绩被虚高或偏移；除了 `inference/readme.md` 的关联说明外，亦无法确认论文实验当年所跑的具体 commit 快照是否与 `ba5b26a7e284` 逐行相同。
- **已直接核实**：`arXiv:2402.14008v1/v2` 提交时间与 `nonexclusive-distrib/1.0` 许可；`OpenBMB/OlympiadBench` @ `ba5b26a7e284` 上述全部代码行与 `MIT` 许可；`Hothan/OlympiadBench`（`Apache-2.0`）全部 `5` 个 `OE_TO_*` 划分共 `2,673` 行经 `--scan-hf` 复扫且与 `affected_items.csv` 逐项一致；`repro_judge_arg_swap.py` 全部模式通过（离线/`-O` 镜像校验、系统 `python3 --fetch`/`-O --fetch` 数值路径隔离模式、以及在临时虚拟环境 `/tmp/ob_venv` 中以真实 **`sympy=1.14.0` + `antlr4-python3-runtime=4.11.1`** 零 monkey-patch 运行 `--fetch --real-sympy` 与 `-O --fetch --real-sympy` 均退出 `0`；系统 `python3` 缺少依赖时 `--fetch --real-sympy` 干净报错退出 `1`）。
- **未执行 / 核查缺口**：未针对其余 `7` 道不等容差候选题（尤其是含符号表达式的 `1214`/`1215`/`1354`/`1482`/`356`）逐题构造并测试端到端符号判分反例；`5` 个 `OE_MM_*` 划分因 HTTP `429` 未扫描；未运行任何 LLM 推理或历史输出重评。

### 五、确定性复核输出（`./evidence/repro_judge_arg_swap.py`）

离线默认执行命令：`python3 ./evidence/repro_judge_arg_swap.py`（纯 Python 3 标准库，零 `assert` 语句，兼容 `python3 -O`，退出码 `0`）。**注意**：默认离线模式仅核验**内部最小逻辑镜像与内容级 `affected_items.csv` 的一致性**；`--fetch` 运行**数值路径隔离模式**（桩模块屏蔽 `sympy` 与 `expression_equal`/`equation_equal` 分支）；`--fetch --real-sympy` 使用真实 `sympy` + `antlr4-python3-runtime` 无 monkey-patch 运行未修改 `MathJudger`；`--scan-hf` 在线复扫全部 `5` 个 `OE_TO_*` 划分（`2,673` 行）。

```text
=== OFFLINE Minimal Mirror Check (internal snapshot only; use --fetch for live GitHub) ===
- id=1350 synthetic (should reject) swapped '293.0, 142' vs '142, 293.6' -> True
- id=1350 synthetic (should accept) swapped '293.6, 142.5' vs '142, 293.6' -> False
- id=1350 synthetic (should reject) correct '142, 293.6' vs '293.0, 142' -> False
- id=1350 synthetic (should accept) correct '142, 293.6' vs '293.6, 142.5' -> True
- id=1350 same-order controls: should_reject=False, should_accept=True
- Synthetic single-answer asymmetry (tol=0.1): judge('5','500.5',0.1)->False | judge('500.5','5',0.1)->True
- Bonus L109 mutation: res=True, caller precision list after call=[]
- Bonus L170-189 include_percentage=True: ('5','500')->True, ('5','0.05')->True, control ('5','50')->False
- affected_items.csv check: 8 rows x 8 cols, content/uniqueness/tolerance verified, OK.

ALL CHECKS PASSED.
```

### 六、附件来源与许可说明表

| 附件（相对路径） | 来源 | 用途 | 许可与公开范围 | 核验命令 |
|---|---|---|---|---|
| [`./evidence/repro_judge_arg_swap.py`](./evidence/repro_judge_arg_swap.py) | 原创 Python 3 脚本，镜像参考 `OpenBMB/OlympiadBench`（`MIT`） | 离线镜像与内容级 CSV 校验；`--fetch`（数值隔离）；`--fetch --real-sympy`（真实 `sympy`+`antlr4`）；`--scan-hf`（零 `assert`） | 原创脚本拟按 `MITNC-1.0 (No Claude)` 贡献；参考逻辑归属 `MIT License` | 见 `./evidence/sources.md` 第 5 节 |
| [`./evidence/affected_items.csv`](./evidence/affected_items.csv) | 经 HF `datasets-server` API 提取自 `Hothan/OlympiadBench`（`Apache-2.0`） | 收录 `5` 个 `OE_TO_*` 划分检出的 `8` 道不等分项容差候选题最小元数据（无完整题干） | 原创结构化数据（拟按 `CC BY 4.0` 贡献）；上游数据归属 `Apache-2.0` | 见 `./evidence/sources.md` 第 5 节 |
| [`./evidence/sources.md`](./evidence/sources.md) | 原创索引与简短中文概述 | 固定论文/代码/数据集/Issue URL、UTC 时间戳、许可边界与复核命令 | 原创说明文档（拟按 `MITNC-1.0 (No Claude)` 贡献） | 见 `./evidence/sources.md` 第 5 节 |

### 七、AI 参与披露、共享依赖与利益冲突声明

- **多阶段 AI 辅助与复核披露**：
  - **Multi-agent Gemini Helium XHigh workflow**：`llm-eval-scout` 完成 Round 2 查重并初筛 `OlympiadBench`；`verifier-llm` 独立核验 `ba5b26a7e284` 源码、`5` 个 `OE_TO_*` 划分与 `Issue #20/#21/#10`；`verifier-embodied` 执行了初版包独立复核；`author` 导出 `affected_items.csv`，加固 `repro_judge_arg_swap.py`（补入单答案不对称反例、`--real-sympy`、`--scan-hf` 及内容级 CSV 校验），并在本机临时环境 `/tmp/ob_venv` 实测 `sympy=1.14.0` + `antlr4-python3-runtime=4.11.1` 与 `--scan-hf` 全量扫描（`2,673` 行）。
  - **GPT/Codex 对抗性预审复核**：首轮在独立环境中用真实 `sympy 1.14.0` 与 `antlr4-python3-runtime 4.11.1` 复现了未修改 `MathJudger`，发现单答案参数不对称反例 `judge("5", "500.5", 0.1) -> False` vs `judge("500.5", "5", 0.1) -> True`，并提出人工构造反例与真实标注区分、隔离模式如实命名、内容级 CSV 校验、`8/2,673` 候选题口径及标题/卡片精修意见；修订后完成第二轮复审并通过。多次 AI 审查**不等同于**独立实验复现，均未运行 LLM 推理或历史输出重评。
- **共享依赖与人工复核**：本发现与上游已公开的 Issue `#20`（`2026-11-02`）指向同一核心缺陷（关联 `#10` 与 `#21`），请维护者按 `parents`/`group` 标注该先期公开披露，不应重复计为独立发现。提交前已在 `stlin256/paper-broadside`（`e1ceb63`，`256` 条 PR、`5` 条 Issue）完成实时查重（`0` 命中），操作者已确认完成二审与网页预览。
- **利益冲突披露**：无已知利益冲突；提交 PR 时由操作者在表单中勾选确认。

### 八、结案与更新条件

若上游合并修复提交使 `inference/judge.py` 按 `(ground_truth, model_output, precision)` 传参（并同步处理 `precision.remove` 原地修改与 `include_percentage` 边界），或说明论文实际评测采用的是另一套未受影响的代码版本，应据此更新本记录（既有历史版本 `ba5b26a7e284` 中的行为仅作为历史版本差异保留）。若后续扫描 `OE_MM_*` 划分、逐题验证其余 `7` 道候选题或重评归档模型输出得到实测影响幅度，亦应补充登记。
