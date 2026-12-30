## 一句话标题

PhysioWave 公开代码把测试用户的 10 条样本放进训练集

## 一分钟读懂

PhysioWave 论文称 EPN-612 按受试者 6:2:2 划分以防泄漏。但固定公开代码对 `testingJSON` 每位用户的每个有效手势（跳过 `label == 6` 即 `notProvided`），将前 10 条 `trainingSamples` 加入训练集，其余进测试集。最小实测用 1 名用户的 15 条 `fist` 样本，得 10 条训练、5 条测试；15 条 `notProvided` 全跳过。暂无原始日志与权重，尚不能换算成论文分数变化。

## 原说法

arXiv:2506.10351v4 第 3.1 节说，所有下游基准都按受试者划分为 6:2:2 的训练、验证、测试集，以防受试者泄漏。v1 第 3.1 节同样如此。

## 动手核对

看提交 `3c8711f` 的 `EMG/epn_finetune.py`（`gesture_map` 与 `process_testing_json`）。构造 1 名测试用户的 15 条 `fist`、9 条 `fist` 和 15 条无效 `notProvided`（`label == 6`），运行附件脚本核对 `train_data` 与 `test_data` 计数。

## 核对结果

实测 15 条有效 `fist` 得 `train=10, test=5`，9 条得 `train=9, test=0`；15 条 `notProvided`（`label == 6`）被跳过，得 `train=0, test=0`。仅当测试用户有至少 11 条有效（`label != 6`）同手势样本时，同一用户会同时进入训练和测试。

## 证据边界

这足以证明固定公开脚本对有效手势（`label != 6`）未实现“按受试者隔离”；`notProvided`（`label == 6`）会被跳过，不进训练或测试。它不能单独证明表 2 分数因此上升，因作者未公开完整训练日志、数据快照和权重。2026-11-06 新增的 `epn612_xuser` 属后续方案，不替代论文 v4 原协议表述。

## 来源定位

https://arxiv.org/abs/2506.10351v4 v4，§3.1，PDF 第 8 页；https://github.com/ForeverBlue816/PhysioWave/blob/3c8711fc422e55cdc8f6ec290f1dcb02aa3974de/EMG/epn_finetune.py#L12-L20,L122-L159 固定代码（SHA-256 见 `evidence/SOURCE.md`）；https://github.com/ForeverBlue816/PhysioWave/blob/3c8711fc422e55cdc8f6ec290f1dcb02aa3974de/EMG/emg_downstream_prep.py#L12-L24 后续划分说明。
