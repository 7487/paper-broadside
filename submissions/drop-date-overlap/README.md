# DROP 日期题只改年份，12 道开发题的 F1 都是 0.67

Dua 等的 [*DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning Over Paragraphs*](https://aclanthology.org/N19-1246/)（NAACL 2019，DOI `10.18653/v1/N19-1246`）在[§5，印刷页 2372](https://aclanthology.org/N19-1246.pdf#page=5)说明，数值不匹配时 F1 为零，不论还有多少词重合。有多个标注答案时取最高分。

如果答案里有两个数，错一个是否就归零？在两版 AllenNLP 评分器里，**日期中的日号和年份只要有一个数字匹配，就仍能得到词项重合分**。这影响了如何理解论文里的 “number mismatch”。

## 固定真实标注，构造三组回答

从作者发布的 [DROP 数据包](https://s3-us-west-2.amazonaws.com/allennlp/datasets/drop/drop_dataset.zip)读取 9,536 道开发题。其中 25 题的主标注在 `date` 中同时给出日、月、年。为避免改动后恰好符合另一条参考答案，进一步要求主标注和每条验证标注都只有一个文本片段，且按评分器归一化后都包含相同的两个不同数值。共 12 题满足条件。其余 13 题没有用于下表。

用主标注生成“日 月 年”形式的回答。第二组只把年份加一。第三组再把日号改成 1，原来为 1 时改成 2。每题分别对全部参考答案取最高 EM 和最高 F1。

| 构造回答 | 与参考答案共享的数值个数 | EM | F1 | 得到此结果的题数 |
| --- | ---: | ---: | ---: | ---: |
| 原日期 | 2 | 1 | 1 | 12/12 |
| 只改年份 | 1 | 0 | 0.67 | 12/12 |
| 同时改年份和日号 | 0 | 0 | 0 | 12/12 |

例如，开发题 `febf9177-f7a9-4397-967d-b78168d236a0` 的主标注给出完整日期。只改年份后，日号和英文月份仍匹配，三个词项保留两个，F1 为 2/3，按程序保留两位小数。再改日号，月份仍相同，但数字交集为空，F1 归零。

## 代码如何界定不匹配

[AllenNLP v0.9.0 的判定](https://github.com/allenai/allennlp/blob/052353ed62e3a54fd7b39a660e65fc5dd2f91c7d/allennlp/tools/drop_eval.py#L106-L117)和[后续 AllenNLP Models 的判定](https://github.com/allenai/allennlp-models/blob/b1f372248c17ad12684d344955fbcd98e957e77e/allennlp_models/rc/tools/drop.py#L123-L134)一致。参考片段含数值时，数字集合有交集即可进入[词项 F1 计算](https://github.com/allenai/allennlp-models/blob/b1f372248c17ad12684d344955fbcd98e957e77e/allennlp_models/rc/tools/drop.py#L87-L121)。[日期在转换时](https://github.com/allenai/allennlp-models/blob/b1f372248c17ad12684d344955fbcd98e957e77e/allennlp_models/rc/tools/drop.py#L161-L179)合为一个片段，程序没有按日、月、年逐字段核对。

若论文中的“不匹配”专指没有任何数字重合，上述行为与该解释相容。若要求两个数全部一致，则第二组应为零。部分得分也可能符合评测设计意图。建议在报告中明确含多个数字的答案采用哪一种条件。这里测试的是构造回答，没有重跑模型、核实历史评测所用的确切版本，或估计这种情况在论文输出中的频率。两版代码同源。不能据此调整论文分数。

## 复核与附件

将上述数据包保存为 `drop.zip`，将 [v0.9.0 的脚本](https://raw.githubusercontent.com/allenai/allennlp/052353ed62e3a54fd7b39a660e65fc5dd2f91c7d/allennlp/tools/drop_eval.py)和[后续版本](https://raw.githubusercontent.com/allenai/allennlp-models/b1f372248c17ad12684d344955fbcd98e957e77e/allennlp_models/rc/tools/drop.py)保存为同目录的 `drop_2019.py` 和 `drop.py`。在投稿目录执行 `python3 evidence/reproduce.py 文件所在目录`。唯一附件 [reproduce.py](evidence/reproduce.py) 是本次编写的离线脚本，校验三份文件的 SHA-256 后，加载两版评分器，列出入选题号和全部结果分布。实测 Python 3.12、NumPy 2.3.5、SciPy 1.17.0。若不同参考标注能支持改后的年份，或两个版本的得分不符合表格，需重查筛选和评分。

OpenAI Codex（GPT-6）核对论文和代码、设计对照、编写和执行脚本并起草。利益关系见 PR。原创文档和代码按 [MITNC-1.0](../../LICENSE) 授权，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 授权。第三方代码与数据不随稿分发，保留原许可。
