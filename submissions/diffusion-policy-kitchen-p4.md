# Diffusion Policy 在 Franka Kitchen p4 上的 213% 提升如何计算？

## 论文与原文位置

Chi et al., *Diffusion Policy: Visuomotor Policy Learning via Action Diffusion*。

- [arXiv:2303.04137v5](https://arxiv.org/pdf/2303.04137v5#page=8)，2024 年 3 月 14 日，第 8 页 Table 4、§5.3。
- [RSS 2023 会议版](https://roboticsproceedings.org/rss19/p026.pdf#page=7)，第 7 页 Table IV、§V-C。
- [IJRR 期刊版](https://doi.org/10.1177/02783649241273668)，§5.3.2。

论文在讨论长时程多模态行为时，报告 Block Push p2 提升 32%，Kitchen p4 提升 213%。

## 可核查的观察

根据 arXiv v5 的 Table 4，Kitchen p4 表示与至少四个物体完成交互的频率。

取每项指标中表现最好的 Diffusion Policy 变体和表现最好的既有基线，按 `(新方法得分 / 基线得分 − 1) × 100%` 计算相对提升。

| 指标 | 最佳基线 BeT | 最佳 Diffusion Policy | 复算提升 | 正文报告 |
|---|---:|---:|---:|---:|
| Block Push p2 | 0.71 | 0.94 | 32.39% | 32% |
| Kitchen p4 | 0.44 | 0.99 | 125.00% | 213% |

第一项与正文一致，第二项存在差异。Kitchen p4 的绝对提升为 55 个百分点。

进一步枚举 Table 4 中全部三种基线与两种 Diffusion Policy 变体，结果如下。

| 比较基线 | Diffusion Policy-C（0.99） | Diffusion Policy-T（0.96） |
|---|---:|---:|
| LSTM-GMM（0.34） | 191.18% | 182.35% |
| IBC（0.24） | 312.50% | 300.00% |
| BeT（0.44） | 125.00% | 118.18% |

以上六种直接比较均未得到 213%。

## 基线与实验日志核查

[Behavior Transformers 原论文](https://arxiv.org/pdf/2206.11251v2#page=7)的 Table 1 同样报告 BeT 在 Kitchen 第四项任务上的数值为 0.44，Block Push P2 为 0.71，与 Diffusion Policy 表中引用值一致。

另核对了作者项目网站提供的 [Kitchen CNN 实验汇总日志](https://diffusion-policy.cs.columbia.edu/data/experiments/low_dim/kitchen/diffusion_policy_cnn/metrics/logs.json.txt)。

复核步骤如下。

1. 按行解析 JSON，读取 `epoch` 和 `last/test_p_4`。
2. 参考 §5.2 中状态输入任务训练 4500 epochs、每 50 epochs 保存检查点、取最后 10 个检查点平均的描述，选取 epoch 4000 至 4450 的十条记录。
3. 对指标计算算术平均，再用 0.44 作为分母计算相对提升。

同时改变窗口终点，检查结果对选取方式的敏感性。

| 检查点范围 | 数量 | 平均 p4 | 相对 0.44 的提升 |
|---|---:|---:|---:|
| 4000–4450 | 10 | 0.989333 | 124.85% |
| 4050–4500 | 10 | 0.990667 | 125.15% |
| 4450–4900（日志末尾） | 10 | 0.988000 | 124.55% |

三个窗口的平均值保留两位小数均为 0.99。公开日志支持表中的数值，未能解释正文的 213%。

日志核查日期为 2026 年 12 月 29 日，所读取文件的 SHA-256 为 `d60ddb7a6dad7f3846b7e350cf27602b8963bb671e7b944f2eac1ed5651a85c0`。

## 四舍五入能否解释差异？

假设 0.99 和 0.44 均由原始数值四舍五入至两位小数得到，则对应的相对提升约在 121.35% 至 128.74% 之间。

即使考虑舍入误差，仍无法得到 213%。

若以 0.99 为分子，213% 的相对提升需要约 0.3163 的基线得分。Table 4 未列出这一数值。

## 可能解释与证据边界

仍可能存在以下解释。

- 正文使用了另一组未列出的基线或早期实验结果。
- 使用了逐种子、逐检查点计算相对提升后再平均的统计方式。
- 论文修订过程中，正文和表格未同步更新。

现有材料无法区分这些解释。若有原始计算表、明确的聚合公式或作者公开说明，应据此重新评估。

本次核查仅涉及 Kitchen p4 的提升幅度。Table 4 仍然支持 Diffusion Policy 在该指标上优于所列基线。本次没有验证论文整体平均提升 46.9% 的计算，也未重新训练模型或运行机器人仿真。

## 既有讨论与独立性

[ImChong 的公开论文笔记](https://github.com/ImChong/Robot_Learning_Paper_Notebooks/blob/9683b117f87aaf9bb826430d7f003a03ced7dd0b/papers/01_Foundational_RL/Diffusion_Policy/Diffusion_Policy.md)已指出相同的 125% 与 213% 差异。本次另行核对了会议版、预印本、期刊正文、基线原文及作者公开汇总日志，并补充了基线枚举和舍入范围分析。

上述论文版本和实验日志具有共同来源，不作为多组独立实验复现。

## 希望澄清的问题

Kitchen p4 的 213% 使用了哪一个基线、哪些实验结果及怎样的聚合公式？若采用 Table 4 最佳变体与最佳基线的直接相对提升，正文是否应修订为约 125%？

## AI 参与及材料说明

使用 OpenAI Codex（GPT-6）辅助检索公开文献、核对原文、提取公开日志、执行数值复算及撰写投稿。未进行独立训练或环境重建。

本次仅提供原创分析和公开来源链接，不附带第三方论文、图片、原始日志或受限数据。第三方材料保留原有许可。
