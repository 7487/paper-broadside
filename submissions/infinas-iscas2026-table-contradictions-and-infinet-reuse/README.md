# InfiNAS（IEEE ISCAS 2026）：CIFAR-100 表 III/IV 与表 V 对相同 `(Order, Rank)` 组合报告不同 FLOPs 与 Top-1 准确率

## 对象与版本
- **论文**：Jiayu Chen, Maoliang Li, Zihao Zheng, Chenchen Liu, Weisheng Zhao, Xiang Chen, *InfiNAS: Architecture Search of Infinite-Dimensional Neural Networks*, IEEE ISCAS 2026, pp. 229–233, DOI `10.1109/ISCAS66217.2026.11562843`
- **核查版本**：作者合作者主页公开的 ISCAS 2026 稿件（https://zhengzihaopku.github.io/files/ISCAS_2026_InfiNAS/InfiNAS.pdf ，5 页）。注：尚未核对 IEEE Xplore 付费出版商版本，本观察仅适用于上述作者公开 PDF 版本。
- **核心核查位置**：Sec. IV-B（p. 3–4）、Sec. IV-C `Combinations Analysis`（p. 4）、Table II（p. 4）、Table III（p. 4）、Table IV（p. 4）、Table V（p. 4）

## 可核查观察
论文第 4 页在 CIFAR-100 数据集上依次给出 Table III（正文 Sec. IV-B 说明为固定 `order = 8` 下的 rank 扫描）、Table IV（正文说明为固定 `rank = 9` 下的 order 扫描）与 Table V（标题为 *"with Optimal Order and Rank Combinations"*）。注意本论文中 `MAC (MB)` 均指**内存访问量（Memory Access Cost，单位 MB）**，并非乘加操作数（MACs）。逐行比对同页各表中相同 `(Order, Rank)` 组合的数值，存在以下可直接定位的内部差异：

1. **`(Order = 8, Rank = 5)` 在 Table III 与 Table V 间存在显著数值冲突**：
   - **Table III**（`Order = 8, Rank = 5`）：`Para. = 1.07 M`、`MAC = 2.62 MB`、**`FLOPs = 5.25 M`**、**`Top-1 Acc. = 74.53%`**。
   - **Table V**（`Order = 8, Rank = 5`）：`Para. = 1.07 M`、`MAC = 2.62 MB`（参数量与内存访问量两列与 Table III 完全一致），但 **`FLOPs = 6.63 M`**（高出 `+1.38 M` / `+26.3%`）、**`Top-1 Acc. = 75.65%`**（高出 `+1.12 pp`）。
   - 同时，Table V 该行报告的 `6.63 M FLOPs` 与 `75.65% Top-1` 恰好与同页 Table II（Memory-Aware InfiNAS）、Table III（`Order = 8, Rank = 9`）及 Table IV（`Order = 8, Rank = 9`）中的 **`(Order = 8, Rank = 9)`**（`1.37 M / 6.63 M / 3.32 MB / 75.65%`）在 FLOPs 与 Top-1 两列完全相同。
2. **`(Order = 4, Rank = 9)` 与 `(Order = 6, Rank = 9)` 在 Table IV 与 Table V 间亦不一致（含 MAC 差异）**：
   - **Table IV**（`Order = 4, Rank = 9`）：`Para. = 1.37 M`、`FLOPs = 6.04 M`、`MAC = 3.25 MB`、`Top-1 = 75.26%`；**Table V**（`Order = 4, Rank = 9`）：`Para. = 1.37 M`、`FLOPs = 6.67 M`、`MAC = 3.32 MB`、`Top-1 = 75.45%`。
   - **Table IV**（`Order = 6, Rank = 9`）：`Para. = 1.37 M`、`FLOPs = 6.36 M`、`MAC = 3.29 MB`、`Top-1 = 75.41%`；**Table V**（`Order = 6, Rank = 9`）：`Para. = 1.37 M`、`FLOPs = 6.99 M`、`MAC = 3.32 MB`、`Top-1 = 75.62%`。
   - 注：这两组行中只有 `Para. (M)`（`1.37 M`）一致，`MAC (MB)` 分别相差 `0.07 MB` 与 `0.03 MB`（Table V 的两行均记为 `3.32 MB`，与 `Order = 8, Rank = 9` 相同），并非所有列精确一致。

## 反证、替代解释与待补证条件
- **替代解释（固定主干扫描 vs 联合搜索最优架构）**：Table III 与 Table IV 可能是在固定初始网络深度 `[2, 2, 6, 2]` 与宽度 `16` 下仅做单一维度（固定 `order=8` 或固定 `rank=9`）的均匀扫描，而 Table V 展示的是在允许改变各阶段深度/通道数或逐块异构 `(rank, order)` 后的搜索最优架构。
- **为什么当前材料仍需作者澄清（待补证边界）**：论文未公开 Table III、IV、V 中各行对应的具体网络深度、通道宽度配置或逐块 `(rank, order)` 分布，也未在 Sec. IV-C 说明 Table V 的 `(Order=8, Rank=5)` 为何在 `Para. (1.07 M)` 与 `MAC (2.62 MB)` 与固定主干 Table III 精确相同的前提下，FLOPs（`6.63 M`）与 Top-1（`75.65%`）却恰好等于 Table II/III/IV 中 `(Order=8, Rank=9)` 的数值。
- **修正条件**：若作者公开 Table III–V 每行对应的完整架构配置（深度、通道数、逐块 rank/order）与训练/评测脚本，证实 Table V 属于不同主干搜索结构或对 Table V 排版串行发布勘误，即可据此更新本记录。
- **范围说明**：本投稿按单问题原则仅聚焦同文第 4 页 CIFAR-100 Tables III–V 的数值差异；初稿中提及的 ImageNet-1K Table II 5 GFLOPs 搜索预算对比（InfiNAS `17.8 / 5 = 3.56×`）及与 NeurIPS 2024 `InfiNet` Table 1 的跨论文显示值核对（如 `82 M / 12.8 G / 84.5%` 报告值相同、具体配置待核对）已移出本 PR。

## 证据附件、授权与复核方式
- [evidence/verify.py](evidence/verify.py)：逐行核对论文第 4 页 CIFAR-100 Tables II–V 中相同 `(Order, Rank)` 组合的 `Para.`、`FLOPs`、`MAC (MB)` 与 `Top-1 Acc.` 差异（在本项目中按 `MITNC-1.0` 授权）。
- [evidence/verify_output.txt](evidence/verify_output.txt)：脚本离线运行输出记录（按 `CC BY 4.0` 授权）。
- **AI 参与与局限披露**：由 AI 辅助（Codex CLI）完成全文核对与 Python 复算；未获取论文未公开代码与权重，未核对 IEEE Xplore 付费版 PDF，不推断个人动机。操作者已核对完整内容与附件并同意公开；无利益冲突。
