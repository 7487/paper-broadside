# MMLU 公开划分中，32 道测试题连同答案出现在 dev 或 val

按论文给出的三个小模型微调方案，把公开的开发集和验证集合并，能找到 **32/14,042（0.228%）** 道测试题的完整副本。题干、四个选项的内容和顺序、答案字母全部相同。只在同一学科内查重会漏掉其中 19 道。

## 哪个实验会用到这些数据？

Hendrycks 等的 [*Measuring Massive Multitask Language Understanding*](https://arxiv.org/abs/2009.03300v3)（ICLR 2021，核对版本为 2021-01-12 的 arXiv v3）在 [§4.1 和表 1](https://arxiv.org/pdf/2009.03300v3#page=5)及[附录 A.1](https://arxiv.org/pdf/2009.03300v3#page=12)说明，RoBERTa-base、ALBERT-xxlarge 和 GPT-2 的微调数据包括 UnifiedQA 选择题和 MMLU 的 `dev+val`，评估使用 `test`。复核问题是，今天用作者公开文件照此合并，微调样本和测试样本能否按完整题目分开？

| 匹配来源 | 同学科 | 跨学科 | 命中测试题数 |
| --- | ---: | ---: | ---: |
| dev（285 条） | 0 | 5 | 5 |
| val（1,531 条） | 13 | 14 | 27 |
| 合计 | 13 | 19 | 32 |

跨学科的 19 道都在 `clinical_knowledge` 与 `college_medicine` 之间。例如，前者的 dev 第 5 条与后者的 test 第 82 条相同。按测试题所在学科看，两科各命中 12/265、7/173。同学科的 13 道中有 6 道来自 `college_physics`，占该科测试集的 6/102（5.88%），其 val 第 1 条与 test 第 21 条相同。

## 如何复算

1. 从[作者仓库 README](https://github.com/hendrycks/test/blob/4450500f923c49f1fb1dd3d99108a0bd9717b660/README.md#L2-L5)链接下载 [data.tar](https://people.eecs.berkeley.edu/~hendrycks/data.tar)，不解压。在本目录执行 `python3 evidence/reproduce.py data.tar`。脚本只用 Python 标准库，离线校验 SHA-256 为 `bec563ba4bac1d6aaf04141cd7d1605d7a5ca833e38f994051e818489592989b`。下载地址可更新，校验不符时应另报版本。
2. 按 UTF-8、无表头 CSV 读取三个目录，各学科从第 1 条记录开始编号。用 dev 和 val 每条记录的前五个字段建索引，再用每条 test 记录查询，单独核对第六字段的答案字母。保留大小写、标点和空白。脚本列出所有匹配位置，按测试记录计数，同一条只计一次。此版本的 32 对分别对应 32 条测试记录，未发现前五字段相同但答案字母不同的跨集合记录。

## 结论适用范围

- **原实验的版本有差异。** [§3](https://arxiv.org/pdf/2009.03300v3#page=3)记载验证集 1,540 题、测试集 14,079 题。作者在 [issue #7](https://github.com/hendrycks/test/issues/7#issuecomment-1304573090) 确认数据有过更新。缺少原微调清单和去重记录，无法判断当时三个模型实际见过哪些题。若能提供原始清单，可另行核对。
- **少样本提示有不同的边界。** [第 6 页](https://arxiv.org/pdf/2009.03300v3#page=6)和[公开代码](https://github.com/hendrycks/test/blob/4450500f923c49f1fb1dd3d99108a0bd9717b660/evaluate.py#L120-L124)按学科选用 dev 示例。限定同科后 dev 与 test 的精确重合为零，这次核查不支持 GPT-3 提示中直接给出了这些测试题的答案。
- [已有报告 #29](https://github.com/hendrycks/test/issues/29)统计的是 test 内部重复，其中同学科重复也恰好为 27 对。这里的 27 对要求一端在 val，另一端在 test，两种计数不能混用。

没有重训或重算表 1，未检查近重复和完整 UnifiedQA 训练语料。0.228% 是重合记录占比，不能据此估计分数增益。建议复现实验时先跨学科排除微调侧重合项，记录去重前后的结果。

## 材料与披露

唯一附件 [reproduce.py](evidence/reproduce.py) 为本次核查编写，输出记录位置和汇总，未附试题、答案原文或第三方代码。原创文档和脚本按 [MITNC-1.0](../../LICENSE) 提供，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 提供，链接材料保留原许可。

OpenAI Codex（GPT-6）完成选题、查重、文献和代码核对、脚本编写与运行、起草。各项计数共用同一份作者数据，未作独立团队复现。利益关系见 PR 披露。
