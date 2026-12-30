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
