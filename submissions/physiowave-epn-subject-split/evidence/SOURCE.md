# 证据附件来源

- `upstream_epn_finetune.py` 是 `ForeverBlue816/PhysioWave` 在提交 `3c8711fc422e55cdc8f6ec290f1dcb02aa3974de` 的 `EMG/epn_finetune.py` 内容副本，统一换成 LF 换行。上游仓库按 MIT License 发布，副本保留原文件内容和许可归属。上游原始文件 SHA-256 为 `48c08b6ea7d10ce5557bf0c072f9b86601e6f4f21b8388556d82c807857f7bb0`，随附 LF 规范化副本 SHA-256 为 `b6716c124fff6fbbc41af271e0e721b7501ca523b7deefa0e058dd83b14114a4`。
- `reproduce_split.py` 是本投稿新写的最小见证脚本。它只用合成的 1 个用户、15 条同一手势样本，执行上游 `process_testing_json`，并附 9 条样本的正常边界对照。没有复制数据集，也不需要访问外部数据。
- 公开范围：两个文件均可公开。合成数据没有个人信息。脚本不会上传数据或调用模型。
