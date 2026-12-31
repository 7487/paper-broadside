# [新主张] LIBERO-Plus · 变体文件名污染策略指令

## 一句话标题

非语言扰动的文件名元数据会进入策略指令

## 一分钟读懂

论文把相机、光照、背景和噪声等当作独立的单维扰动。固定版本的公开代码却在非 `language` 变体上把文件名下划线改成空格，直接生成 `task.language`；OpenPI 示例又把它作为模型 prompt。公开 BDDL 的“put the bowl on the stove”在 `table_1` 变体中会变成“put the bowl on the stove table 1”。这证明输入同时变了，尚未证明某个模型的分数必然变化。

## 原说法

论文摘要和 §2.1 将七类变化描述为受控扰动，分别衡量模型对视觉、状态、语言和噪声变化的鲁棒性。若要把某类结果称为该扰动的表现，传给策略的任务指令应保持原任务含义。

## 动手核对

打开固定提交的 `benchmark/__init__.py`，看 `grab_language_from_filename`。用同一公开任务的基础、`_table_1`、`_language_1` 三个文件名对照 `:language`。运行附件脚本，比较生成的 `task.language`，再看 OpenPI 如何把它送入 prompt。

## 核对结果

脚本实跑通过：基础文件与自身 BDDL 均为“put the bowl on the stove”；`_language_1` 读自身改写句，与自身 BDDL 一致但不同于基础句；`_table_1` 尾部多出 `table 1`，偏离自身 BDDL；相机名留 `view 0 0 100 2 352 initstate 0`。属静态复算，非模型实测。

## 证据边界

现有证据能证明提示词被改写，不能单独证明论文表格的每个分数都因此改变。模型可能忽略尾部词，任务名也可能被作者有意当作提示。要区分两种解释，应固定图像、状态、种子和模型，只把 filename-derived prompt 换成 BDDL 原文做逐变体配对评测。Issue #65 报告过一组 396 个相机变体的配对差异，但本稿未把该结果当作自己的实测。

## 来源定位

https://arxiv.org/abs/2510.13626v3 摘要、§2.1、表 1。 https://github.com/sylvestf/LIBERO-plus/blob/4976dc30028e805ff8094b55501d532c48fec182/libero/libero/benchmark/__init__.py#L46-L72。 https://github.com/Physical-Intelligence/openpi/blob/15a9616a00943ada6c20a0f158e3adb39df2ccac/examples/libero/main.py#L189-L196、#L130-L144。

## 调查记录

### 固定版本与路径

论文按 arXiv:2510.13626v3 固定，API 查询显示 v3 是当前版本，检查日期为 2026-12-31（新加坡时区）。LIBERO-Plus 固定在 `4976dc30028e805ff8094b55501d532c48fec182`，OpenPI 示例固定在 `15a9616a00943ada6c20a0f158e3adb39df2ccac`。论文 §2.1 把七类变化写成单维扰动，表 1 也把 Camera、Light、Background、Noise 分列。

### 代码追踪

在 LIBERO-Plus 的 `grab_language_from_filename` 中，文件名不含 `_language_` 时走 `" ".join(x.split("_"))`，并截掉 `.bddl`；只有 `_language_` 分支才读取 BDDL 的 `:language`。公开 `put_the_bowl_on_the_stove.bddl` 与 `put_the_bowl_on_the_stove_table_1.bddl` 的 `:language` 都是“Put the bowl on the stove”。因此，`table_1` 只是文件名后缀，却会进入 `task.language`。在 OpenPI 示例中，`_get_libero_env` 将 `task.language` 赋给 `task_description`，随后 `element["prompt"]` 直接传给策略。

### 最小见证与对照

`evidence/check_prompt_metadata.py` 只重放上述公开分支，不导入仿真器或模型，并对三个公开 BDDL 文件分别传入真实 `:language` 文本，区分“与自身 BDDL 一致（`matches_own_bddl`）”与“与基础句相同（`matches_base_sentence`）”：

- 基础文件 `put_the_bowl_on_the_stove.bddl`：与自身 BDDL 及基础句均一致（`put the bowl on the stove`）。
- 语言变体 `put_the_bowl_on_the_stove_language_1.bddl`：第 3 行真实 `:language` 为 `place the round deep dish used for serving food onto the appliance used for cooking`；函数对其直接读自身 BDDL 语言字段，因此与自身 BDDL 一致、有意不同于基础句，且不含文件名后缀。
- 最小反例 `put_the_bowl_on_the_stove_table_1.bddl`：自身 `:language` 仍为 `Put the bowl on the stove`，但文件名后缀使 `task.language` 变成 `put the bowl on the stove table 1`，既偏离自身 BDDL 也偏离基础句。
- 相机示例沿用 Issue #64 文件名，确认 `view 0 0 100 2 352 initstate 0` 片段留在提示词中。

输出 JSON 记录了每项的 `own_bddl_language`、生成的 `task_language` 和两项布尔核对，运行命令见 `evidence/commands.txt`。

### 反证、替代解释与未做项

我查过 arXiv v3、作者仓库的 Issue #28、#36、#41、#61、#64、#65、#76 及开放 PR 列表。#28 是 goal/long 结果整理错误，#36/#76 是任务统计版本问题，未见作者否认文件名进入 `task.language`。#65 的配对评测说明该差异可能影响成绩，但仍不能代替对所有模型和变体的复跑。本轮未下载模型、未启动 MuJoCo、未复算表 1，也未把 Issue 附件纳入证据。

### 公开范围、许可与 AI 参与

- **原创代码与文档（`MITNC-1.0（No Claude）`）**：`README.md`、`evidence/check_prompt_metadata.py`、`evidence/check_masked_share.py`、`evidence/commands.txt`、`evidence/interactive_card_record.md`、`evidence/LICENSE.txt` 按本仓库 `LICENSE`（MITNC-1.0，No Claude）提供。
- **原创数据（`CC BY 4.0`）**：`evidence/check_prompt_metadata.json`、`evidence/check_masked_share.json`、`evidence/sources.json` 及本稿原创整理的结构化结果、注释与描述按本仓库 `DATA-LICENSE.md` 的 `CC BY 4.0` 授权。
- **第三方材料**：上游代码与 BDDL 只以固定 HTTPS 链接引用，未随稿复制，不随本稿重新授权；上游仓库在固定提交未提供 LICENSE 文件。不含模型权重、私有数据、个人信息或原论文副本。
- **AI 参与**：全程仅使用当前 Codex（GPT-6.3 Astra）和公开工具，未调用 Claude。AI 用于检索、版本固定、代码路径整理和文字初稿，结论由公开文件逐行核对及本地脚本实跑支持，无外部利益关系。

附件：[`evidence/check_prompt_metadata.py`](evidence/check_prompt_metadata.py)、[`evidence/check_prompt_metadata.json`](evidence/check_prompt_metadata.json)、[`evidence/sources.json`](evidence/sources.json)、[`evidence/commands.txt`](evidence/commands.txt)、[`evidence/interactive_card_record.md`](evidence/interactive_card_record.md)、[`evidence/LICENSE.txt`](evidence/LICENSE.txt)。
