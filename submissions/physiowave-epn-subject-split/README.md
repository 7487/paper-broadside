# 新主张 · PhysioWave EPN-612 划分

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

## 调查记录

### 版本、路线与实测

论文使用当前 arXiv v4。公开仓库固定到 `3c8711fc422e55cdc8f6ec290f1dcb02aa3974de`，`EMG/epn_finetune.py` 的唯一历史提交是 2025-09-29 的 `0f8520bbff7bba3831c63b90c7ea2eacd11825b4`，原始文件 SHA-256 为 `48c08b6ea7d10ce5557bf0c072f9b86601e6f4f21b8388556d82c807857f7bb0`。

静态追踪显示 `main()`（第 183–185 行）把 `source_testing` 交给 `process_testing_json`（第 122–159 行）。该函数遍历测试用户目录，按 `gesture_map`（第 12–20 行：`noGesture=0`、`waveIn=1`、`waveOut=2`、`pinch=3`、`open=4`、`fist=5`、`notProvided=6`）对每个用户的 `trainingSamples` 分桶，随后按手势逐条枚举：

- 当 `label == 6`（即 `gestureName == "notProvided"`、未在映射表内或缺失 `gestureName`）时，执行 `if label == 6: continue` 直接跳过，既不加入训练集也不加入测试集；
- 仅对 `label != 6` 的有效手势（标签 `0..5`）按枚举下标 `i` 划分：`i < 10` 加入 `train_data`，`i >= 10` 加入 `test_data`。

独立脚本 `evidence/reproduce_split.py` 仅使用 Python 标准库重放上述分支，并支持通过 `--upstream <path>` 在本地传入原始 `EMG/epn_finetune.py` 校验 SHA-256 后直接调用上游 `process_testing_json`（用空桩替代 `h5py`/`tqdm`，不改上游函数）。我们同时完成了标准库路径复算与拉取上游固定提交实跑对照，两者输出完全一致：15 条有效 `fist`（`label=5`）得 `train=10, test=5`；9 条边界对照得 `train=9, test=0`；15 条无效 `notProvided`（`label=6`）全部跳过得 `train=0, test=0`。完整命令与结果见 `evidence/commands.txt`、`evidence/results.json`。

### 反向核查与替代解释

已下载并比对 arXiv v1 与 v4 的 PDF，两版第 3.1 节均保留受试者级 6:2:2 表述。仓库当前的 `EMG/emg_downstream_prep.py` 在 2026-11-06 才加入，注释明确区分 `epn612`（user-dependent）与 `epn612_xuser`（user-independent）。该后续脚本说明作者后来区分了两种协议，但没有证据证明它生成了论文表 2 的结果，因此不作为原实验的反证。

检索 PhysioWave 公开 Issue 与 PR 列表，未见针对 `EMG/epn_finetune.py` 该段划分的作者更正。外部 2026-12 的公开复现审计也列出同一固定提交，但本稿脚本与输出均从固定代码独立复算，未引用该审计附件作为原始证据。

### 可推翻条件、未做项与 AI 参与

若作者能公开论文实验实际使用的另一份预处理脚本、固定数据快照和逐用户 split 清单，并证明表 2 使用的是受试者互斥划分，本主张应收窄为“已发布脚本与论文协议不一致”，不能外推到分数。本稿未下载 EPN-612 原始数据，也未重训或估计准确率差异。AI（当前 Codex GPT-6.3 Astra，未使用 Claude）仅用于检索、代码定位、脚本起草和文字校对，全部链接、哈希、代码路径与实测输出均已在本地核对，无外部利益关系。

### 附件与许可

- **原创代码与文档（`MITNC-1.0（No Claude）`）**：`README.md`、`evidence/reproduce_split.py`、`evidence/commands.txt`、`evidence/SOURCE.md`、`evidence/paper_checks.md`、`evidence/interactive_card_record.md`、`evidence/share-card-preview.md`、`evidence/validation.md` 按本仓库 `LICENSE`（MITNC-1.0，No Claude）提供。
- **原创数据（`CC BY 4.0`）**：`evidence/results.json` 及本稿原创整理的结构化核查数据、注释与描述按本仓库 `DATA-LICENSE.md` 的 `CC BY 4.0` 授权。
- **第三方材料**：已移除随稿复制的上游脚本，上游 `EMG/epn_finetune.py` 仅保留固定 commit HTTPS 链接与文件 SHA-256 哈希，不随本稿重新授权。未附 EPN-612 原始数据、模型权重或论文 PDF，不含个人信息、密钥或受限材料。
