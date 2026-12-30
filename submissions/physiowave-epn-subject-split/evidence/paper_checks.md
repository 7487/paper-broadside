# 论文与版本核对

- 论文：PhysioWave: A Multi-Scale Wavelet-Transformer for Physiological Signal Representation。
- 当前 arXiv 版本：v4，2025-10-20 更新，PDF SHA-256 `e87b990f4c1ab1ed635512b2670f60cc3fb91b68ffc399a51f5eb45ee2a7a328`。
- v1 PDF SHA-256 `d7528d809c2ae9bf77c1d0fd9b8aad345e52b1fdc30a0fa35051612a67ca99d3`。v1 与 v4 的第 3.1 节都保留了同一句协议描述：`Each benchmark is split by subject into 6:2:2 train/validation/test partitions to prevent subject leakage.` v1 页 8，v4 页 8。
- 公开代码固定在 `3c8711fc422e55cdc8f6ec290f1dcb02aa3974de`。`EMG/epn_finetune.py` 只在 2025-09-29 的提交 `0f8520bbff7bba3831c63b90c7ea2eacd11825b4` 加入，此后未修改。固定文件 SHA-256 为 `48c08b6ea7d10ce5557bf0c072f9b86601e6f4f21b8388556d82c807857f7bb0`。
- 代码路径核对：`main()` 在第 183–185 行同时调用 `process_training_json(source_training, ...)` 和 `process_testing_json(source_testing, ...)`。后者在第 143–159 行读取测试用户的 `trainingSamples`，按每个手势的枚举位置将 `i < 10` 放进 `train_data`，其余放进 `test_data`。
- 反向核查：仓库 2026-11-06 新增的 `EMG/emg_downstream_prep.py` 明确把 `epn612` 写成 user-dependent，并另设 `epn612_xuser` 作为 user-independent 选项。这是论文 v4 发布后的新脚本，不能把它倒推成论文当时的实现，但它说明作者后来意识到两种协议不同。
- 截至 2026-12-30，原仓库的公开 Issue/PR 列表没有针对这段 EPN-612 划分的作者更正。外部复核仓库的 C-05 记录也使用同一固定提交，但本投稿没有使用其附件，见正文调查记录。
