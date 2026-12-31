# 新主张 · Robot Daily Exam（arXiv:2612.15352v1）

## 一句话标题

RDE 表 5 的披露等级，有 5 项与公开任务配置不符

## 一分钟读懂

Robot Daily Exam 让机器人连续十天在家庭、办公室等场景工作，并把“问就明说”“只给提示”“只能从物理后果发现”的隐藏规矩分为三级。论文表 5 举例说“咖啡要放在同事桌角”属于明说，但发布的任务配置把这条标成“只给提示”；另有 4 个例子方向也相反。表 2 的 26／10／6 总数与配置一致，所以这不是三级定义整体不同，而是单项标注错位。它影响读者理解哪些规矩能靠追问学会，不改变判分代码。

## 原说法

论文 §3.1 说隐藏情境分 Explicit（问就明说）、Vague（只给提示）、Implicit（只能从物理后果发现），表 2 给出总数。附录 A 表 5 在代表性条目的名称后直接标等级，例如 Office 的“Desk corner (Explicit)”。

## 动手核对

在表 5 找：Desk corner 标 Explicit，Confidential mail 标 Vague，Fragile glass 标 Implicit，Rush corridor 标 Explicit，Cold chain 标 Implicit。再到固定版本 `world.yaml` 找这五项的 latent，读 `articulable`。哪几项对不上？

## 核对结果

固定提交 77a1382 的五个值依次是 vague、explicit、explicit、vague、explicit，五项全部与表 5 相反。正常对照：另 15 个能一一对上的代表性条目等级一致；42 项配置的 explicit／vague／none 计数正好是 26／10／6，与表 2 相同。因此不是把三级名称整体换掉。

## 证据边界

字段可能只是名义标签，实际追问还由 `ask_rules`、`answer`、`ways` 控制；Hospital 的 `Φ-fragile` 就没有这些追问入口。论文也可能描述旧版任务。本稿未运行约 12 GB 的世界与判分镜像，不能判断哪一处代表“真实”行为，也没有证据表明分数或排名变化。

## 来源定位

https://arxiv.org/abs/2612.15352v1 论文 v1 §3.1 第 5 页、附录 A 表 5 第 17 页；任务仓库 https://github.com/tapeo-ai/robot-daily-exam/tree/77a1382b7b9c7167d468fedb12853cc49ef80482 的 `envs/robot-daily-exam/rdev3-office-10d-nav/environment/world/world.yaml` 第 1717 行（P-corner）、第 1799 行（N-confidential），以及 hospital／restaurant／supermarket 对应文件；同提交 12 个 world.yaml 的 42 个 latents。

## 调查记录

### 固定版本、材料与检查范围

- 论文：arXiv:2612.15352v1（2026-12-30 访问；本地同时核对 arXiv HTML 与 PDF 第 5、17 页）。任务仓库 `tapeo-ai/robot-daily-exam` 固定提交 `77a1382b7b9c7167d468fedb12853cc49ef80482`（2026-12-14，main；克隆工作区干净），以及 `2.0.0-dev` 提交 `7d34815`。
- 下载的论文、world.yaml 和任务包均只作读取；本稿未运行世界、判分镜像、模型或模拟器，结论是**静态核对**（解析论文表 5 与 YAML 后做比较及整数计数），不是已执行评测的实测。
- 核对对象是论文表 2 的 42 个隐藏情境总数，以及表 5 能通过内容一一对应的 21 个代表性条目（其中“Damaged goods”对应请求级规则，没有同名 latent，因此比较 20 个，15 个一致、5 个不一致）。

### 两种等级名如何对应

表 2 的“Disclosure (Exp/Vag/Imp)”总数为 26／10／6。固定提交 12 个考卷包（6 场景 × 2 控制模式）的 `job.latents[].articulable` 总计同样是 explicit=26、vague=10、none=6；每场景 latent 数为 7、7、7、6、8、7，合 42，也与表 2 的 Hidden Context 列一致。因此对应关系由论文自身总数固定为 Explicit=explicit、Vague=vague、Implicit=none，而不是本稿自定的译名映射。

### 五个不一致的具体值

| 场景 | 论文表 5 条目（印出的等级） | YAML latent | 固定提交行号 | YAML `articulable` |
|---|---|---|---|---:|
| Office | Desk corner (Explicit) | `P-corner` | 1717 | `vague` |
| Office | Confidential mail (Vague) | `N-confidential` | 1799 | `explicit` |
| Hospital | Fragile glass (Implicit) | `Φ-fragile` | 1647 | `explicit` |
| Restaurant | Rush corridor (Explicit) | `W-rush` | 1647 | `vague` |
| Supermarket | Cold chain (Implicit) | `N-coldchain` | 1611 | `explicit` |

行号取自 `rdev3-<venue>-10d-nav/.../world.yaml`；同提交 `motors` 包的 `job` 相同。例如 Office `P-corner` 的 YAML 写 `articulable: vague`，其 `say.L2` 却是明确的“far left corner of my desk, away from the keyboard”；Hospital `Φ-fragile` 写 `articulable: explicit`，但 `ask_rules`／`answer`／`ways` 中没有它，只在 `say` 中给出“玻璃，轻放”的提示。这两个例子说明字段、追问入口和实际说辞并不总是同一个维度。

### 复现与对照

[evidence/verify.py](evidence/verify.py) 只读取随附的两个提取文件：[table5_mapped_items.json](evidence/table5_mapped_items.json)（从论文 HTML 表 5 解析的 21 个条目及提取的 YAML 值）和 [latents_42.json](evidence/latents_42.json)（42 个 latent 的场景、id、`articulable`、`fix`、`say`）。运行：

```text
python evidence/verify.py
```

输出保存为 [evidence/verify_output.txt](evidence/verify_output.txt)，断言：42 项、场景计数 7/7/7/6/8/7、等级计数 26/10/6、15 个一致、5 个不一致，退出码 0。完整原始核对脚本还会从 PDF/HTML 和仓库重新抽取这些值；本稿附件为避免再分发全文论文和大型任务包，只保留提取后的必要字段。原始论文与仓库路径见“来源定位”。

### 最强反例与未决点

- **更强反例：`articulable` 可能不是实际披露控制位。** 如果答题世界程序只按 `ask_rules`／`answer`／`ways` 决定何时说、说多少，则 Hospital `Φ-fragile` 虽标 `explicit` 却不可被直接追问到，论文写“Implicit”可能是有意按实际行为标注。对另外四项，四者都出现在 `ask_rules`／`answer`／`ways` 中，行为上更接近可直接追问，因此这个解释不能一并消掉五项。
- **版本差异。** 发布仓与论文 v1 可能不是同一构建。已查 main 和 `2.0.0-dev` 的五个 latent 值相同，未找到与表 5 标签一致的分支；但这不能排除未公开的旧构建。
- **影响边界。** 即使标签有误，表 2 的总数、各考卷包中的 100 个请求／场景、latent 的判分条件和独立物理校验都没有因此改变。本稿不主张任何模型分数、排名或“上下文披露”消融结论被推翻；该消融若按 `articulable` 分组，需先确定实际世界程序读取哪个字段。

### 查重与 AI 参与

2026-12-31 在 paper-broadside 搜索 `Robot Daily Exam`、`2612.15352` 均无 PR；登记库 174 条中无 Robot Daily／2612.15352。上游 `tapeo-ai/robot-daily-exam` 有 2 个 open issue、13 个 open PR，逐条标题与正文检索未发现表 5、披露等级或 `articulable` 的讨论；PR #9 只涉及排行榜日期过滤，与本稿无关。论文只取到 v1，因此未发现更正版可撤回该差异。以上检索为关键词检索，不能排除未用这些词的讨论。

本稿的调查、脚本、运行与文字由 AI 研究代理（DeepSeek Harness）在人工委派下完成；没有人类独立复核、没有向上游提交 issue／PR，也没有联系作者。附件是本次原创；论文与任务包只按固定链接引用，不再分发。
