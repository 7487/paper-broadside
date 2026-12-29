# InfiNAS（IEEE ISCAS 2026）：Table II ImageNet-1K 复用同组 NeurIPS 2024 InfiNet-B 数值、FLOPs 倒挂及 Table III–V 内部矛盾

## 对象与版本
- **论文**：*InfiNAS: Architecture Search of Infinite-Dimensional Neural Networks*（Jiayu Chen, Maoliang Li, Zihao Zheng, Chenchen Liu, Weisheng Zhao, Xiang Chen；IEEE ISCAS 2026, pp. 229–233）
- **版本与链接**：DOI `10.1109/ISCAS66217.2026.11562843`；作者公开版 PDF：`https://zhengzihaopku.github.io/files/ISCAS_2026_InfiNAS/InfiNAS.pdf`（5 页）
- **对照论文**：同课题组 NeurIPS 2024 正式版 *Infinite-Dimensional Feature Interaction*（InfiNet，`arXiv:2405.13972v4` / NeurIPS 2024 Proceedings Table 1）
- **核心核查位置**：Sec. IV-A（p. 3）、Table II（p. 4）、Tables III–V（p. 4）、References `[16]` & `[19]`（p. 5）

## 可核查观察
1. **Table II（ImageNet-1K, Memory-Aware Search）中 `InfiNAS` 与同组 NeurIPS 2024 `InfiNet-B` 逐数字完全重合，而基线 `InfiNet` 行被改劣**：
   - 在同课题组发表的 **NeurIPS 2024 `InfiNet` 正式版 Table 1** 中，手工设计的 **`InfiNet-B`（Order = ∞）** 报告参数量 **`82 M`**、计算量 **`12.8 GFLOPs`**、ImageNet-1K Top-1 **`84.5%`**。
   - 在 **ISCAS 2026 `InfiNAS` Table II（Memory-Aware Search）**中，搜索得到的 **`InfiNAS`（Order = 8）** 报告的参数量、FLOPs 与 Top-1 准确率竟分别为 **`82 M` / `12.8 GFLOPs` / `84.5%`**（与 NeurIPS 2024 `InfiNet-B` 三个数字完全一致）；与此同时，紧邻其上的 **`InfiNet`（Order = ∞）** 基线行被改写为 **`83 M` / `15.1 GFLOPs` / `84.4%`**（三项指标均劣于 NeurIPS 2024 原值），从而在表中呈现出 `InfiNAS` 全面超越 `InfiNet` 的效果。
2. **Table II（ImageNet-1K, Computation-Aware Search）小模型 FLOPs 倒挂且超出预算 3.5×**：
   - Table II 上半区（Computation-Aware Search）中 48–50 M 参数量的模型与 `ConvNeXt-S`（50M, `83.1%`）、`Swin-S`（`83.0%`）、`HorNet-S`（`84.0%`）、`InfiNet-S`（48M, `84.0%`）一一对应，其官方及 NeurIPS 2024 Table 1 中的 FLOPs 分别为 **`8.7G, 8.7G, 8.8G, 7.2G`**。
   - 但在 `InfiNAS` Table II 中，这五行的 FLOPs 被标为 **`17.0G, 17.0G, 17.7G, 17.6G, 17.8G`**——不仅约为实际 FLOPs 的 **2.0×–2.4×**，且**全部高于**同表下半区参数量近两倍（82–89 M）的 Base 模型组（`12.8G–15.6G`），并超过 Sec. IV-A 声明的 `5 GFLOPs` 搜索预算 **3.5× 以上**。
3. **Table III / IV 与 Table V（CIFAR-100）对相同 `(Order, Rank)` 配置给出矛盾数据**：
   - Table III（声明固定 `Order = 8`）中 `Rank = 5` 为 `Para = 1.07M, FLOPs = 5.25M, MAC = 2.62MB, Top-1 = 74.53%`；而 Table V 中 **`Order = 8, Rank = 5`** 在相同 `Para = 1.07M, MAC = 2.62MB` 下却给出 **`FLOPs = 6.63M, Top-1 = 75.65%`**（恰好与 Table II/III/IV 中 **`Order = 8, Rank = 9`** 的 `6.63M` 和 `75.65%` 完全相同）。
   - Table IV（固定 `Rank = 9`）中 `Order = 4` 与 `Order = 6` 的 FLOPs/MAC/Top-1 分别为 `6.04M / 3.25MB / 75.26%` 与 `6.36M / 3.29MB / 75.41%`，与 Table V 同为 `Rank = 9` 的 `6.67M / 3.32MB / 75.45%` 与 `6.99M / 3.32MB / 75.62%` 直接冲突。
4. **次要错误**：Sec. IV-A 拼写 `CIFAR-1100`；References `[16]` 与 `[19]` 为同一篇 Elsken et al. JMLR 2019 综述的重复条目。

## 反证、替代解释与修正条件
- **替代解释 1**：Table II 上半区 `17.0–17.8G` 可能是将 MACs 误乘 2 转成 FLOPs（`8.7 × 2 ≈ 17.4`），而下半区直接沿用了原始 GFLOPs（未乘 2），导致同一张表上下两半单位口径不一致。但这仍无法解释 `InfiNet-S (7.2G → 17.6G)` 达 `2.44×` 倍率，也无法解释 `InfiNAS` 与 `InfiNet-B` 三个数字完全相同而基线 `InfiNet` 行变差的现象。
- **替代解释 2**：Table V 可能是搜索改变了每层深度/宽度后的独立架构，但表中 `Para.(M)` 和 `MAC(MB)` 与固定主干的 Table III/IV 精确一致（如 `Rank=5 → 1.07M / 2.62MB`），且 `Order=8, Rank=5` 恰巧与 `Order=8, Rank=9` 共享相同的 `6.63M` 和 `75.65%`。
- **修正条件**：若作者公开 `InfiNAS` 搜索得到的 ImageNet-1K 与 CIFAR-100 具体架构配置（深度、通道数、逐块 rank/order）、FLOPs 统计脚本及训练日志，并说明与 `InfiNet-B` 数值重合及 Table III–V 差异的原因，可相应修正判断。

## 证据附件与复核方式
- [evidence/verify.py](evidence/verify.py)：对照 NeurIPS 2024 `InfiNet` Table 1 与 ISCAS 2026 `InfiNAS` Tables II–V 的逐项比对脚本（MIT 许可）。
- [evidence/verify_output.txt](evidence/verify_output.txt)：脚本运行输出（CC BY 4.0）。
- **AI 参与与局限披露**：由 AI 辅助双论文对照与 Python 复核；未获取未公开代码与权重。无利益冲突。
