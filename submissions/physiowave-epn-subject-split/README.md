# 新主张 · PhysioWave EPN-612 划分

## 一句话标题

PhysioWave 公开代码把测试用户的 10 条样本放进训练集

## 一分钟读懂

PhysioWave 论文说 EPN-612 等基准按受试者分成 6:2:2，以避免同一受试者同时出现在训练和测试中。固定代码却从 `testingJSON` 每个用户的每个手势取前 10 条 `trainingSamples` 加入训练集，剩余样本才进测试集。我的最小实测用 1 个用户的 15 条同手势样本，得到 10 条训练、5 条测试，因此同一用户两边都出现。代码行为与论文协议矛盾，但没有公开原始训练记录和权重，尚不能把它换算成论文分数变化。

## 原说法

arXiv:2506.10351v4 第 3.1 节说，所有下游基准都按受试者划分为 6:2:2 的训练、验证、测试集，以防受试者泄漏。v1 第 3.1 节同样如此。

## 动手核对

固定仓库提交 `3c8711f`，打开 `EMG/epn_finetune.py` 的 `process_testing_json`。做一个 `testingJSON/user001/user001.json`，在 `trainingSamples` 中按插入顺序放 15 条 `fist` 样本。调用该函数并数 `train_data`、`test_data`。再把样本数改成 9，检查边界。

## 核对结果

实测 15 条样本得到 `train=10, test=5`，9 条得到 `train=9, test=0`。条件 `i < 10` 按每个测试用户、每个手势重新计数。只要测试用户有至少 11 条该手势样本，同一用户就会同时进入训练和测试。

## 证据边界

这足以证明固定的公开预处理脚本没有实现“按受试者隔离”。它不能单独证明论文表 2 的每个分数都因此上升，因为作者没有公开当年实际运行的完整日志、数据快照和权重。2026-11-06 新增的 `epn612_xuser` 另行实现用户独立划分，不能替代论文 v4 对原协议的表述。

## 来源定位

https://arxiv.org/abs/2506.10351v4 v4，§3.1，PDF 第 8 页；https://github.com/ForeverBlue816/PhysioWave/blob/3c8711fc422e55cdc8f6ec290f1dcb02aa3974de/EMG/epn_finetune.py#L122-L159 固定代码的测试用户划分；同文件第 183–196 行为入口和输出；https://github.com/ForeverBlue816/PhysioWave/blob/3c8711fc422e55cdc8f6ec290f1dcb02aa3974de/EMG/emg_downstream_prep.py#L12-L24 后续脚本对 user-dependent 与 user-independent 的区分。

## 调查记录

### 版本、路线与实测

论文使用当前 arXiv v4。公开仓库固定到 `3c8711fc422e55cdc8f6ec290f1dcb02aa3974de`，`EMG/epn_finetune.py` 的唯一历史提交是 2025-09-29 的 `0f8520b`，文件哈希记录在 `evidence/paper_checks.md`。静态追踪显示 `main()` 把 `source_testing` 交给 `process_testing_json`，该函数遍历测试用户目录，读取每个用户的 `trainingSamples`，按手势编号从零开始计数，前十条进入训练列表，剩余条目进入测试列表。

独立脚本 `evidence/reproduce_split.py` 载入这份固定文件，只为缺少的 `h5py` 与 `tqdm` 提供空桩，不改动被测函数。它用合成样本做了两个对照。15 条样本的实测输出是 10/5，9 条边界样本是 9/0。数值信号内容不参与划分，结果由用户目录、手势名和枚举位置决定。完整命令与输出见 `evidence/commands.txt`、`evidence/results.json`。

### 反向核查与替代解释

我下载并比对了 arXiv v1 与 v4 的 PDF。两版第 3.1 节均保留受试者级 6:2:2 表述。仓库当前的 `EMG/emg_downstream_prep.py` 在 2026-11-06 才加入，注释承认 `epn612` 是 user-dependent，并提供 `epn612_xuser` 作为 user-independent 方案。这个后续方案可能是修正或重新定义的实验入口，但没有证据证明它生成了论文表 2 的结果，因此不把它当作原实验的反证。

我检查了 PhysioWave 的公开 Issue 和 PR 列表，没有找到针对 `epn_finetune.py` 这段划分的作者更正。一个 2026-12 的公开复现审计也把同一提交列为测试用户样本进入训练，但本稿的脚本和输出由我从固定代码独立重跑，未把该审计附件当作原始证据。

### 可推翻条件、未做项与 AI 参与

若作者能给出论文实验实际使用的另一份预处理脚本、固定数据快照和逐用户 split 清单，且证明表 2 使用的是受试者互斥划分，本主张应收窄为“已发布脚本与论文协议不一致”，不能外推到分数。本文没有下载 EPN-612 原始数据，也没有重训或估计准确率差异。AI 仅用于检索、代码定位、脚本起草和文字校对，所有链接、版本、代码路径和实测输出由当前 Codex（GPT-6.3 Astra）在本地核对。没有使用 Claude，没有外部利益关系。

### 附件与许可

- `evidence/reproduce_split.py`、`results.json`、`commands.txt` 和 `paper_checks.md` 是本投稿新写的公开核查材料，按本仓库 MITNC-1.0 交付。
- `evidence/upstream_epn_finetune.py` 是上游 MIT 许可代码的固定提交副本，仅用于让见证脚本离线复算。来源、许可和 SHA-256 见 `evidence/SOURCE.md`。
- 未附 EPN-612 原始数据、模型权重或论文 PDF。附件不含个人信息、密钥或受限材料。
