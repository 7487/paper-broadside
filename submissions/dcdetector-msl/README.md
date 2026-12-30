# DCdetector 的 MSL 主结果需要多少个异常点？

核查 [DCdetector: Dual Attention Contrastive Representation Learning for Time Series Anomaly Detection](https://doi.org/10.1145/3580305.3599295)，KDD 2023。本文针对 [arXiv v2，2023-10-11，第 7 页表 1、2](https://arxiv.org/pdf/2306.10347v2#page=7)，涉及 §4.4.1 对五个多变量数据集的比较。未取得 ACM 排版版全文，不能保证两版完全相同。

## 可复核的冲突

MSL 上 DCdetector 的精确率 P、召回率 R、F1 分别为 93.69%、99.69%、96.60%，表 2 报告相同 F1 和准确率 Acc=99.06%。[表 11](https://arxiv.org/pdf/2306.10347v2#page=16) 的窗口 105 行直接将这四个数列在一起。窗口 90 行则是另一组数。以下单独检查这两个窗口，不将表 1 和表 2 必定同一次运行当作已知事实。

在同一组二分类预测上，实际正例占比 π=(1−Acc)/(1−2R+R/P)。用小数代入并允许每个百分数上下浮动 0.005 个百分点，得到 π 在 13.2917% 到 13.4736% 之间。异常段调整后的二值预测仍须满足该式。

表 8 报告测试长度 73729，AR 为 10.5%，窗口 90。若 AR 指测试集异常点比例，按一位小数舍入，最多 7778 个异常点。[公开加载器](https://github.com/DAMO-DI-ML/KDD2023-DCdetector/blob/9d107cae518ef24ee2eb2ad1b92107cdcd09ea10/data_factory/data_loader.py#L63-L101) 在 thre 模式用不重叠完整窗口，[丢弃最后不足一批的窗口](https://github.com/DAMO-DI-ML/KDD2023-DCdetector/blob/9d107cae518ef24ee2eb2ad1b92107cdcd09ea10/data_factory/data_loader.py#L525-L536)。§4.3 的批量为 128，[MSL 脚本](https://github.com/DAMO-DI-ML/KDD2023-DCdetector/blob/9d107cae518ef24ee2eb2ad1b92107cdcd09ea10/scripts/MSL.sh) 为 64，两者保留点数相同。

|窗口|保留测试点|四项指标同时成立所需最少正例|相对 7778 的缺口|
|---|---:|---:|---:|
|90|69120|9207|1429|
|105|67200|8950|1172|

即使丢弃的点全是正常点也填不平缺口。另按 [Telemanom 标注](https://github.com/khundman/telemanom/blob/master/labeled_anomalies.csv) 和 [OmniAnomaly 的预处理](https://github.com/NetManAIOps/OmniAnomaly/blob/master/data_preprocess.py#L40-L48) 计算 MSL 全长为 73729，含 7766 个正例。这支持上述 AR 解释，但没有确认作者本地标签与此完全相同。表 8 写的是整个数据集的比例，如其分母含训练集，需要作者另报实际测试正例数。

## 多次运行平均能否解释

以下给出更宽松的条件检验。假设最多 250 次等权运行，固定同一批标签且 0 < π ≤ 0.116，每次按[代码](https://github.com/DAMO-DI-ML/KDD2023-DCdetector/blob/9d107cae518ef24ee2eb2ad1b92107cdcd09ea10/solver.py#L300-L343) 对同一组调整后预测计算四项指标。250 是敏感性检验范围，并非论文公布的次数。

用 E 表示运行间平均，t 为每次预测正例数除以实际正例数，k=E[R]/E[P]。由 E[R]≥0.99685，单次 R≥1−250×0.00315>0。于是 R=Pt，F1=2Pt/(1+t)。展开并用 E[P(t−k)]=0 可得

    B = E[P(t−k)²/(1+t)]
      = (2E[P]E[R]/(E[P]+E[R]) − E[F1]) × (1+k)²/2 ≤ 0.000148。

若某次 t≥3.5，该次对求和的贡献 R(t−k)²/[t(1+t)] 至少 0.08005，已超过 250B 的上限 0.037。故每次 t<3.5。进一步有

    E[t]−k = E[(t−k)(1−R)] + E[P(t−k)²]
           ≤ (3.5−k)(1−E[R]) + 4.5B < 0.00834。
    E[t]−k = (1−E[Acc])/π − 1 + 2E[R] − k > 0.01015。

两界冲突。若按不同切片宏平均、不同指标来自不同轮次、使用不同权重或非标准指标，不能套用该证明。

## 反例、回应与请求

[上游 #14](https://github.com/DAMO-DI-ML/KDD2023-DCdetector/issues/14#issuecomment-1712547888) 提到快速复跑得到 F1 95.5，可能使用了不同参数。[#23](https://github.com/DAMO-DI-ML/KDD2023-DCdetector/issues/23#issuecomment-1786828631) 讨论代码和论文修订。核对 [v1](https://arxiv.org/pdf/2306.10347v1) 也见相同的 MSL 主结果。以上回应没有给出对应的混淆矩阵。

请核对表 11 窗口 105 行和表 1、2 的实际评估长度、正例数、TP、FP、FN、批量和汇总方式。准确率抄录错误、另一个测试子集或不同标签版本都值得先查。比如只有 Acc 录错时，P、R 与 F1 仍可能相容。本检查不能单独否定 F1 排名，更不能证明造假或撤稿必要性。

## 复核与披露

唯一附件为[原创 Python 3 脚本](evidence/check.py)，运行 `python3 evidence/check.py`。仅使用论文表格数字和上述窗口、批量设定，穷举相容整数计数并以有理数核验平均界，无需下载数据。Telemanom 对照另算，不是脚本输入。OpenAI Codex（GPT-6）选题、查阅论文和代码、检查回应、复算并起草。未重训或获取原始预测。文档与脚本拟按仓库 MITNC-1.0 许可公开，不转载第三方数据。
