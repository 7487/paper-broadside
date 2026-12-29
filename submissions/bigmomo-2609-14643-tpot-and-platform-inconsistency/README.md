# BigMoMo (`arXiv:2609.14643v2`)：摘要与引言将单设备最高加速 1.82× 写作跨模型跨平台平均加速（§5.2、图 12 与结论均为 1.76×）

## 对象与版本
- **论文**：Maoliang Li, Hailong Zou, Taohong Han, Haoze Chi, Jiayu Chen, Zihao Zheng, Zimo Guo, Jie Zhang, Guojie Luo, Xiang Chen, *BigMoMo: Efficient Inference of Large-Scale MoE with Speculative Decoding on Mobile Devices*
- **版本与链接**：`arXiv:2609.14643v2`（提交日期 `2026-10-03`，14 页，https://arxiv.org/abs/2609.14643v2 ；同步核对 `v1`，提交日期 `2026-09-13`，https://arxiv.org/abs/2609.14643v1 ）
- **核心核查位置**：Abstract（p. 1）、Introduction（p. 2）、Sec. 5.2（p. 9）、Fig. 12（p. 10）、Sec. 5.5 / Table 9（p. 12）、Conclusion（p. 12）

## 可核查观察
1. **摘要与引言将相对最强推测式 MoE 基线的平均加速比报告为 `1.82×`**：
   - **Abstract（p. 1）**：*"BigMoMo achieves **mean** decoding speedups of 4.83× over on-demand autoregressive offloading and **1.82×** over the best speculative MoE baseline"*。
   - **Introduction（p. 2）**：*"achieving **mean** decoding speedups of 4.83× over on-demand autoregressive offloading and **1.82×** over the best speculative MoE baseline."*
2. **正文主实验（§5.2、图 12）与结论明确报告该跨模型跨平台平均加速比为 `1.76×`，且 `1.82×` 为表 9 三台设备对比中的单机最大值**：
   - **Sec. 5.2（p. 9）**：*"On average, BigMoMo achieves 4.83×, 3.00×, and **1.76×** speedups over OnDemand, SD-OnDemand, and the best baseline, respectively. Across Qwen3-30B-A3B, LFM2-24B-A2B, Gemma-4-26B-A4B, and ERNIE-4.5-21B-A3B, the speedups over the best baseline are **1.73×, 1.47×, 1.80×, and 2.03×**, respectively."* 四模型分项的精确算术均值为 $(1.73 + 1.47 + 1.80 + 2.03)/4 = \mathbf{1.7575\times \approx 1.76\times}$（几何均值为 `1.745×`）。
   - **Table 9 与 Sec. 5.5（p. 12）**：三台手机相对 Best Baseline 的加速比分别为 OnePlus 15 **`1.82×`**（`552.6 / 304.4 = 1.8154×`）、OnePlus 13 `1.73×`（`128.2 / 74.1 = 1.7301×`）、OnePlus Ace 5 `1.78×`（`1030.8 / 579.4 = 1.7791×`），三机均值仅 `1.775×`，原文写明 *"The **maximum** speedup in this cross-device comparison is **1.82×** on OnePlus 15."*
   - **Conclusion（p. 12）**：*"BigMoMo achieves **mean** speedups of 4.83× over on-demand autoregressive offloading and **1.76×** over the best SD-aware MoE baseline... The cross-device comparison reaches a **maximum** speedup of **1.82×** over the best baseline among the three tested device configurations."*
3. **版本演进线索（`v1` → `v2`）**：在 `v1`（2026-09-13）中，Abstract 已写 `mean ... 1.82×`，但 Introduction（p. 2）原写为 *"a **maximum** 1.82× time per-output token reduction"*；在 `v2`（2026-10-03）中，Introduction 被改写为与 Abstract 一致的 *"mean decoding speedups ... 1.82×"*，而 §5.2 与 Conclusion 始终保持平均 `1.76×`、跨设备最大 `1.82×`。

## 反证、替代解释与修正条件
- **替代解释**：最直接的解释是作者在摘要与 v2 引言撰写时将表 9 的单机最高值 `1.82×` 误写为跨模型跨平台均值（或未将摘要/引言同步更新为 `1.76×`）。
- **修正条件**：若论文后续版本（`v3` 或正式发表版）将摘要与引言中的平均加速比更正为 `1.76×`（或明确区分 `1.76×` 均值与 `1.82×` 跨设备最高值），或给出 `1.82×` 对应的新模型/聚合口径及原始逐基准表，即可据此更新本记录状态。
- **范围说明**：本投稿仅聚焦上述 `1.82×` vs `1.76×` 均值口径不一致这一单一问题；初稿中提及的 §5.3/Fig. 14 与表 8–9 对比、Fig. 12 跨平台归一化相关性及表 5 采样口径已按单问题原则移出本 PR。

## 证据附件、授权与复核方式
- [evidence/verify.py](evidence/verify.py)：复算 §5.2 四模型均值、几何均值及表 9 三台设备加速比与均值（在本项目中按 `MITNC-1.0` 授权）。
- [evidence/verify_output.txt](evidence/verify_output.txt)：脚本离线运行输出记录（按 `CC BY 4.0` 授权）。
- **AI 参与与局限披露**：由 AI 辅助（Codex CLI）完成全文与 `v1`/`v2` 版本核对及 Python 复算；本核查仅依赖公开 arXiv PDF 文本，未在真机复现实验，不推断个人动机。操作者已核对完整内容与附件并同意公开；无利益冲突。
