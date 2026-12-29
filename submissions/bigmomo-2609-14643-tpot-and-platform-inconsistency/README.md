# BigMoMo (`arXiv:2609.14643v2`)：摘要与引言报告平均 1.82×，§5.2 与结论报告平均 1.76×

## 对象与版本
- **论文**：Maoliang Li, Hailong Zou, Taohong Han, Haoze Chi, Jiayu Chen, Zihao Zheng, Zimo Guo, Jie Zhang, Guojie Luo, Xiang Chen, *BigMoMo: Efficient Inference of Large-Scale MoE with Speculative Decoding on Mobile Devices*
- **版本与链接**：`arXiv:2609.14643v2`（提交日期 `2026-10-03`，14 页，https://arxiv.org/abs/2609.14643v2 ；同步核对 `v1`，提交日期 `2026-09-13`，https://arxiv.org/abs/2609.14643v1 ）
- **核心核查位置**：Abstract（p. 1）、Introduction（p. 2）、Sec. 5.2（p. 9）、Fig. 12（p. 10，对应实验图示）、Sec. 5.5 / Table 9（p. 12）、Conclusion（p. 12）

## 可核查观察
1. **摘要与引言将相对最强推测式 MoE 基线的平均加速比报告为 `1.82×`**：
   - **Abstract（p. 1）**：*"BigMoMo achieves **mean** decoding speedups of 4.83× over on-demand autoregressive offloading and **1.82×** over the best speculative MoE baseline"*。
   - **Introduction（p. 2）**：*"achieving **mean** decoding speedups of 4.83× over on-demand autoregressive offloading and **1.82×** over the best speculative MoE baseline."*
2. **正文 §5.2 与结论报告的跨模型跨平台平均加速比为 `1.76×`，同时表 9 与结论中三机对比的最大值也是 `1.82×`**：
   - **Sec. 5.2（p. 9，对应实验图示见 Fig. 12 p. 10）**：*"On average, BigMoMo achieves 4.83×, 3.00×, and **1.76×** speedups over OnDemand, SD-OnDemand, and the best baseline, respectively. Across Qwen3-30B-A3B, LFM2-24B-A2B, Gemma-4-26B-A4B, and ERNIE-4.5-21B-A3B, the speedups over the best baseline are **1.73×, 1.47×, 1.80×, and 2.03×**, respectively."* 附件脚本复算 §5.2 列出的这四个数，精确算术均值为 $(1.73 + 1.47 + 1.80 + 2.03)/4 = \mathbf{1.7575\times \approx 1.76\times}$（几何均值为 **`1.746×`**，精确值 `1.7459548...`）。
   - **Table 9 与 Sec. 5.5（p. 12）**：三台手机相对 Best Baseline 的加速比分别为 OnePlus 15 **`1.82×`**（`552.6 / 304.4 = 1.8154×`）、OnePlus 13 `1.73×`（`128.2 / 74.1 = 1.7301×`）、OnePlus Ace 5 `1.78×`（`1030.8 / 579.4 = 1.7791×`），三机均值 `1.775×`，原文写明 *"The **maximum** speedup in this cross-device comparison is **1.82×** on OnePlus 15."*
   - **Conclusion（p. 12）**：*"BigMoMo achieves **mean** speedups of 4.83× over on-demand autoregressive offloading and **1.76×** over the best SD-aware MoE baseline... The cross-device comparison reaches a **maximum** speedup of **1.82×** over the best baseline among the three tested device configurations."*
3. **版本演进线索（`v1` → `v2`）**：在 `v1`（2026-09-13）中，Abstract 已写 `mean ... 1.82×`，而 Introduction（p. 2）原写为 *"a **maximum** 1.82× time per-output token reduction"*；在 `v2`（2026-10-03）中，Introduction 被改写为与 Abstract 一致的 *"mean decoding speedups ... 1.82×"*，而 §5.2 与 Conclusion 始终保持平均 `1.76×`、跨设备最大 `1.82×`。

## 反证、替代解释与修正条件
- **替代解释**：一种可能解释是作者在摘要与 `v2` 引言中误将表 9 的单设备最大值 `1.82×` 写入了平均加速比位置（或未同步更新为 `1.76×`）；另一种可能是摘要与引言统计了未在 §5.2 详述的其他聚合口径（如加入其他设备或 80B 模型）。
- **修正条件**：若论文后续版本将摘要与引言中的平均加速比更正为 `1.76×`（或明确区分 `1.76×` 均值与 `1.82×` 跨设备最大值），或给出 `1.82×` 对应的新聚合口径及原始逐基准表，即可据此更新本记录状态。
- **范围说明**：本投稿仅聚焦上述 `1.82×` vs `1.76×` 均值口径差异这一单一问题。

## 证据附件、授权与复核方式
- [evidence/verify.py](evidence/verify.py)：复算 §5.2 四模型显示值的算术均值（`1.7575×`）与几何均值（`1.7460×`），以及表 9 三机加速比与均值（在本项目中按 `MITNC-1.0` 授权）。
- [evidence/verify_output.txt](evidence/verify_output.txt)：脚本离线运行输出记录（按 `CC BY 4.0` 授权）。
- **AI 参与与局限披露**：由 AI 辅助（Codex CLI）完成全文与 `v1`/`v2` 版本核对及 Python 复算；本核查仅依赖公开 arXiv PDF 文本，未在真机复现实验，不推断个人动机。操作者已核对完整内容与附件并同意公开；无利益冲突。
