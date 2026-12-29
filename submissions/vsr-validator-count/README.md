# VSR 的每条样本都有至少三位额外验证者吗？

《[Visual Spatial Reasoning](https://aclanthology.org/2023.tacl-1.37/)》（Liu 等，TACL 2023，DOI `10.1162/tacl_a_00566`）用图像和空间关系描述评测视觉语言模型。模型需要判断一句话是否符合图像。论文称每条样本至少由三位额外标注者复核。**按公开编号去重并排除该条描述的撰写者，最终 10,972 条中有 1,576 条（14.36%）只剩不到三个验证者编号。** 即便允许撰写者参加验证，仍有 213 条的不同编号不足三个。

## 论文对人数和票数的说明

[§3.2，印刷页 639](https://aclanthology.org/2023.tacl-1.37.pdf#page=5) 写明每条样本交给 “at least 3 additional human annotators”，原标签对验证者隐藏，同意原标签的验证者少于两人就排除。[§3.3 和 §4.1，页 640](https://aclanthology.org/2023.tacl-1.37.pdf#page=6) 已说明有四人参加了两个阶段，也写明按至少三分之二的同意比例保留样本。这里核对的是同一条样本上的验证者人数。参加过两个阶段的人也可能只复核别人写的描述。

作者在[版本说明](https://github.com/cambridgeltl/visual-spatial-reasoning/blob/b27a0af0ee1462d2b6b92c8c83e869d9254a241a/README.md#L17)中注明数据已更新以配合录用版。[字段说明](https://github.com/cambridgeltl/visual-spatial-reasoning/blob/b27a0af0ee1462d2b6b92c8c83e869d9254a241a/data/README.md#L56-L57)将 `annotator_id` 定义为原撰写者编号，`vote_true_validator_id` 和 `vote_false_validator_id` 记录在第二轮投真、投假的验证者。

[同一份数据说明](https://github.com/cambridgeltl/visual-spatial-reasoning/blob/b27a0af0ee1462d2b6b92c8c83e869d9254a241a/data/README.md#L60)写的是 10,119 条通过验证。下面采用实际文件的 10,972 行，与论文 §4.1 一致。

## 逐条计数

读取[原始记录](https://github.com/cambridgeltl/visual-spatial-reasoning/blob/b27a0af0ee1462d2b6b92c8c83e869d9254a241a/data/data_files/all_vsr_raw_data.jsonl)的 12,809 行，把每个投票列表元素算作一票。按同意原标签的票数至少为反对票数的两倍筛选，得到与[最终文件](https://github.com/cambridgeltl/visual-spatial-reasoning/blob/b27a0af0ee1462d2b6b92c8c83e869d9254a241a/data/data_files/all_vsr_validated_data.jsonl)一致的 10,972 行。比较时保留行的重复次数，匹配图像文件名、描述、原标签、撰写者编号及排序后的两组投票编号。再单独核对[随机划分测试集](https://github.com/cambridgeltl/visual-spatial-reasoning/blob/b27a0af0ee1462d2b6b92c8c83e869d9254a241a/data/splits/random/test.jsonl)，它是最终文件的子集。下表给出每种口径下未达到人数或票数要求的样本数。

| 计数方式 | 总数 < 3（最终集） | 总数 < 3（随机测试） | 同意数 < 2（最终集） | 同意数 < 2（随机测试） |
| --- | ---: | ---: | ---: | ---: |
| 逐票计数 | 0 | 0 | 0 | 0 |
| 按验证者编号去重 | 213 | 41 | 10 | 4 |
| 去重后再去掉本条撰写者编号 | 1,576 | 324 | 261 | 38 |

最终集有 321 条在合并两组票后出现重复编号，1,490 条出现了本条撰写者的编号。两类会重叠，部分样本原有三票以上，不能直接相加。15 条有编号在真、假两组同时出现，计算同意者人数时，凡投过同意票的编号都予以计入。随机测试集共 2,195 条，其中 324 条占 14.76%。

## 解释边界和复核

原始数据中两阶段各有 24 和 45 个不同编号，交集为 4，与 §3.3 的人数相符。跨阶段去重仍依赖编号在两阶段指向同一人的假设。若两阶段分别编码，可只看表中第二行。若同一阶段内也有匿名编号碰撞、导出时漏记验证者或重复写入投票，公开记录就不能还原实际人数。能澄清这些情况的材料包括编号映射规则以及每条记录去重后的验证人数汇总，无需公开个人身份。

这项核对没有重标图像、核查原始平台日志或重跑模型。人数口径差异不能推出具体标签有误，也不能直接修正论文另行抽样测得的人类准确率。

唯一附件 [reproduce.py](evidence/reproduce.py) 为本次核查编写。在本目录运行 `python3 evidence/reproduce.py`，用 Python 3.9 以上版本的标准库读取上述三份文件并校验 SHA-256。离线时可在命令末尾追加作者仓库的 `data/` 目录路径。脚本仅打印汇总，不输出人员编号或题目。

OpenAI Codex（GPT-6）参与选题、查重、核对文献、编写和运行脚本、起草。三份数据同源，不计作独立复现。利益关系见 PR 披露。原创文档和脚本按 [MITNC-1.0](../../LICENSE) 提供，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 提供。第三方资料仅链接，保留原许可。
