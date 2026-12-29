# BigMoMo (`arXiv:2609.14643v2`)：Qwen3-30B-A3B 延迟 5.3× 内部与物理带宽矛盾及跨设备指标异常

## 对象与版本
- **论文**：*BigMoMo: Efficient Inference of Large-Scale MoE with Speculative Decoding on Mobile Devices*（Maoliang Li 等）
- **版本与链接**：`arXiv:2609.14643v2`（2026-09-13，14 页，https://arxiv.org/abs/2609.14643v2 ；亦核对 `v1`）
- **核心核查位置**：Sec. 5.1（p. 9）、Sec. 5.2 / Fig. 12–13（p. 9–10）、Sec. 5.3 / Fig. 14（p. 9–10）、Sec. 5.4.2 / Fig. 15（p. 10–11）、Table 5（p. 11）、Tables 8–9（p. 12）

## 可核查观察
1. **同一模型与同一手机上的 5.3× 延迟与物理 Flash 带宽矛盾**：
   - 在 `Qwen3-30B-A3B @ OnePlus 15 (Snapdragon 8 Elite Gen 5)` 上，**Tables 8–9（p. 12）**报告 `SD-OnDemand = 979.7 ms/tok`、`Best Baseline = 552.6 ms/tok`、**`BigMoMo = 304.4 ms/tok`**（相对 Best Baseline 为 `1.82×`，相对 SD-OnDemand 为 `3.22×`）；同页 **Figs. 12(a)/13** 的加速比亦为 `1.72×` / `2.94×`。
   - 但在同文 **Sec. 5.3 与 Fig. 14（p. 9–10）**中，同一模型与平台下 `BigMoMo` 的 TPOT 拆解为 `draft 12.03 + compute 31.51 + stall ~13.62 = 57.16 ms/tok`（相对 Best Baseline `3.37×`、相对 SD-OnDemand `5.12×–6.38×`），比 Tables 8–9 快 **5.33×**。
   - **物理带宽下界校验**：同文 **Sec. 5.4.2** 报告该模型单 token 需从 Flash 读取 `332.2 MiB/tok`，**Fig. 15** 报告其 UFS 4.1 有效读取带宽约 `~1,060 MB/s`；即使零计算与零调度开销，仅物理 I/O 下界即需 `332.2 × 1.048576 / 1.060 ≈ 328.6 ms/tok`（与 Tables 8–9 的 `304.4 ms/tok` 处于同量级，却与 Sec. 5.3 / Fig. 14 的 `57.16 ms/tok` 相差 **5.75×**）。
2. **摘要均值与正文冲突**：Abstract / Intro 声称相对 Best Baseline 的**平均（mean）**加速比为 `1.82×`，而 Sec. 5.2 / Fig. 12 / Conclusion 实际为 `1.76×`（`1.82×` 仅为 Table 9 中 OnePlus 15 单机值）。
3. **待补证但高度可核查的数据集与跨手机异常**：
   - **Fig. 12(a)（Snapdragon 8 Elite Gen 5）与 Fig. 12(b)（Snapdragon 8 Gen 3）**：两部 DRAM 容量差 2×、常驻专家数差 3× 的手机，在 4 模型 × 5 数据集共 100 根柱状图上的归一化高度呈近乎完全一致（对 PDF 矢量坐标复算得 Pearson `r = 0.999011`，中位绝对差 `0.0037`）。
   - **Sec. 5.1 与 Table 5**：Sec. 5.1 声称对每个 workload 抽取 `1,024` 条与评测集**互不相交**的离线剖析样本，但 HumanEval 总计仅 `164` 题、MT-Bench 仅 `80` 题；且 Table 5 报告 HumanEval Pass@1 下降 `0.05` 个百分点（164 题最小离散步长为 `1/164 = 0.61` 个百分点）。

## 反证、替代解释与修正条件
- **替代解释 1**：Sec. 5.3 / Fig. 14 可能误用了另一高常驻专家配置或 OnePlus 13（24 GB DRAM，Table 9 中为 `74.1 ms/tok`）数据并错标为 8 Elite Gen 5；但即便 OnePlus 13 为 `74.1 ms/tok`（`1.73×` vs Best Baseline），也仍与 Fig. 14 的 `57.16 ms/tok`（`3.37×` / `5.12×–6.38×`）不符。
- **替代解释 2**：HumanEval 的 `0.05 pp` 可能是多次采样 Pass@1 平均的结果，或 `1,024` 指外部通用语料切片；但 Sec. 5.1 明确写为 *"For each workload, we use 1,024 samples disjoint from the evaluation set"*，且未公开评测脚本或采样次数。
- **修正条件**：若作者公布 Fig. 14、Table 8/9 及 Fig. 12(a)(b) 的原始延迟日志与硬件配置说明，并合理解释 `57.16 ms/tok` 在 `332.2 MiB/tok` 下的带宽来源与 Fig. 12 跨机重合原因，可据此修正判断。

## 证据附件与复核方式
- [evidence/verify.py](evidence/verify.py)：复算物理带宽下界、Tables 8–9 与 Fig. 14 倍率差及 HumanEval 离散步长（MIT 许可，原创脚本）。
- [evidence/verify_output.txt](evidence/verify_output.txt)：脚本在本地执行输出记录（CC BY 4.0）。
- **AI 参与与局限披露**：由 AI 辅助完成全文阅读、PDF 矢量坐标提取与 Python 复算，未在真机复现实验，未获取未公开代码仓。无利益冲突。
