# Anomaly Transformer 的主表与 ROC 曲线能否来自同一批预测？

核查 [Anomaly Transformer: Time Series Anomaly Detection with Association Discrepancy，arXiv v5，2022-06-29](https://arxiv.org/abs/2110.02642v5)。[第 7 页 Figure 3 与 Table 1](https://arxiv.org/pdf/2110.02642v5#page=7) 分别给出多阈值 ROC 曲线与精确率、召回率等主结果。§4.1 以此报告在五个真实数据集上的 F1 和 AUC 优势。

本次检验的假设是各方法使用同一测试标签，每种方法在图、表中各自复用一组逐点分数，只改全局阈值，使用相同的二分类汇总和异常段调整。论文未明确保证图表共用检查点。**在这个假设下，五个数据集中三个存在不相容的数值。** 请求澄清图表各自的生成流程。

## 不需要知道真实异常比例的检验

设 π 是测试点中真实异常所占比例，P、R 是表中精确率与召回率，均用 0 到 1 表示。由混淆矩阵可得

    q = FP / (TP + FN) = R (1 − P) / P
    FPR = q π / (1 − π)
    π = FPR / (FPR + q)

降低阈值时，预测阳性集合只会扩大。论文 §4 的区间调整将命中的异常段补全，也保持集合嵌套。因此如果主表 R 低于某个 ROC 顶点的 TPR，主表 FPR 就不能高于该点的 FPR。反向同理。无需假设曲线顶点之间线性变化，也不需要主表的点恰好画在图上。

以 SWaT 为例。下列坐标顺序为 (FPR, TPR)。

* Ours 的 P、R 为 0.9155、0.9673。图中有点 (0.087895, 0.975394)，故主表 FPR 至多约 0.087895。
* LSTM-VAE 的 P、R 为 0.7600、0.8950。图中有点 (0.459182, 0.887241)，故主表 FPR 至少约 0.459182。

给每个图坐标放宽 ±0.0005，表中 P、R 各放宽 ±0.00005，同时取最有利于相容的边界，换算出下表。图坐标容差用于敏感性检验，并非统计置信区间。比例界向外取整。

| 数据集 | 约束上界的方法 | π 上界 | 约束下界的方法 | π 下界 |
|---|---|---:|---|---:|
| SWaT | Ours | 49.77% | LSTM-VAE | 61.86% |
| SMAP | Ours | 24.69% | BeatGAN | 30.33% |
| PSM | LSTM-VAE | 38.65% | BeatGAN | 69.33% |

每一行的下界都高于上界。PSM 这对冲突仅涉及基线。SMD 和 MSL 的四种方法均存在共同可行区间，这一检验没有排除它们。

## 用公开标签单独检验 SMAP 的 Ours

[Telemanom 公开标注](https://github.com/khundman/telemanom/blob/master/labeled_anomalies.csv) 按 [OmniAnomaly 的预处理约定](https://github.com/NetManAIOps/OmniAnomaly/blob/master/data_preprocess.py#L40-L48) 排除 P-2、区间两端均计入，共 53 个通道、427617 个点、54696 个异常点。长度与表 13 一致。保留全长或拼接后裁去最后 17 点时，异常占比最多为 54696/427600。即便最后 17 点全是正常点，表 1 的 P=94.13%、R=99.40% 也要求 FPR 低于 0.911%，TPR 至少 99.395%。

图中 Ours 第一个非零顶点为 (1.0075%, 99.2267%)。放宽上述容差后，FPR 仍至少 0.9575%，TPR 至多 99.2767%。主表同时有更低的误报率和更高的召回率。此处只比较同一方法。公开标注与论文实际采用的预处理文件未逐字节比对，标签版本、裁剪方式或评测范围若不同，需重算此项。

## 复核、反例与边界

用 Python 3 和 PyMuPDF 1.26.6，下载上述 PDF 和 CSV 后运行以下命令。

~~~sh
python evidence/audit.py paper.pdf
python evidence/smap.py labeled_anomalies.csv
~~~

[audit.py](evidence/audit.py) 从第 7 页的矢量折线和网格还原坐标，读取同页主表。图例 AUC 由 AI 对照原图录入，20 条曲线的梯形积分与图例差值均小于 0.00006。已实际检查 [v1](https://arxiv.org/pdf/2110.02642v1)、[v2](https://arxiv.org/pdf/2110.02642v2)、[v3](https://arxiv.org/pdf/2110.02642v3)、[v4](https://arxiv.org/pdf/2110.02642v4) 和 v5，前三版主表编号为 2。上述区间冲突在各版均出现，版本之间共享材料，不是五次独立实验。[smap.py](evidence/smap.py) 统计标签并给出误报率界。复核文件 SHA-256 如下。

* v5 PDF 为 ff8d3bb627fce9914eb8a9e78c4139e4852771dbee801da2c766dea028a17053
* CSV 为 057ce2d6c8875982bf4e5404aefea14efdcbce413d80826d2b737c95b59b7539

[公开实现](https://github.com/thuml/Anomaly-Transformer/blob/b0ee470c8012bff857fb600462aec6209c4a18d9/solver.py#L287-L369) 展示单阈值和异常段调整。[上游 #27](https://github.com/thuml/Anomaly-Transformer/issues/27#issuecomment-1246422165) 讨论训练与验证合并，[#14](https://github.com/thuml/Anomaly-Transformer/issues/14) 讨论区间调整。单独更换阈值校准集不能解释固定分数下的交叉。不同训练轮次、跨运行平均、不同测试子集、图表采用不同的调整规则或制图错误都可能解释。特别是若图中用原始逐点召回而表中用区间调整召回，嵌套推理不再适用。

请先核对 SMAP 上 Ours 的主表行和第一个非零顶点，提供各自的检查点标识、评估点数、异常点数、TP、FP、阈值、调整规则和跨运行汇总方式即可，毋须提供受限数据。此检验不能确定哪一侧需要修改，也不能推出排名逆转、数据造假或撤稿结论。

OpenAI Codex（GPT-6）完成读取、脚本编写、执行、比对及起草。未重训模型，未取得原始预测，未核实 OpenReview 独立版本或全部后续回应。附件仅为两个原创复算脚本，可按 MIT 公开。论文、图和标签仅链接，第三方材料保留原许可。
