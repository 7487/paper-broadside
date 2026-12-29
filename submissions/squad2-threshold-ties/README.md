# SQuAD 2.0 拒答概率并列时，官方脚本可报出任何阈值都达不到的最佳 F1

固定官网提供的 11,873 条开发集示例预测，**人为把每道题的拒答概率都设成 0.5**。当概率文件按题号升序保存时，官方脚本报告最佳 F1 为 **82.41**，对应阈值为 **0.5**。用同一脚本实际应用这个阈值，F1 只有 **67.61**。将概率文件改成降序保存，最佳 F1 就回到 67.61。两种文件里每道题的概率完全相同。

## 论文和脚本各自规定了什么

Rajpurkar 等的 [*Know What You Don’t Know: Unanswerable Questions for SQuAD*](https://aclanthology.org/P18-2124/)（ACL 2018，DOI `10.18653/v1/P18-2124`）在[§5.1，印刷页 787](https://aclanthology.org/P18-2124.pdf#page=4)说明，当无答案概率超过阈值时模型拒答，在开发集上选 F1 最高的阈值用于测试。

[实际应用阈值的函数](https://github.com/rajpurkar/SQuAD-explorer/blob/eee5fdbf62f8613a7812b03419e6b29617b74fd1/evaluate-v2.0.py#L102-L110)采用严格大于号。因此在这个压力测试中，任何阈值都只会产生以下两种结果。用 0 和 0.5 各跑一次即可穷尽。

| 阈值 | 处理方式 | EM | F1 |
| --- | --- | ---: | ---: |
| 小于 0.5 | 全部拒答 | 50.0716 | 50.0716 |
| 大于或等于 0.5 | 保留示例预测，含原有空答 | 64.8109 | 67.6097 |

## 只改变概率文件里的键顺序

下表是同次运行输出的 `best_exact` 和 `best_f1`。三种顺序报出的两个最佳阈值均为 0.5，实际应用阈值时的分数均为上表对应行。

| 概率文件的键顺序 | 最佳 EM | 最佳 F1 |
| --- | ---: | ---: |
| 示例预测原顺序 | 64.8109 | 67.6097 |
| 题号字符串升序 | 79.6092 | 82.4080 |
| 题号字符串降序 | 64.8109 | 67.6097 |

[搜索最佳阈值的函数](https://github.com/rajpurkar/SQuAD-explorer/blob/eee5fdbf62f8613a7812b03419e6b29617b74fd1/evaluate-v2.0.py#L202-L229)从全部拒答开始，按概率稳定排序，每处理**一道**题就可能更新最佳值。相同概率保留了 JSON 读入顺序。开发集题号升序时，前 5,928 题恰好全是有答案题，后 5,945 题全是无答案题。于是扫描到两组之间时，程序已计入前组的预测得分，又保留了后组全部拒答的得分。无答案题中有 1,757 条原预测非空。这个中间状态恰好多得 1,757 ÷ 11,873 × 100 ≈ 14.80 分。单一阈值无法把同为 0.5 的两组分开。

可按概率值整组更新，在并列组边界才比较分数，并用报告的阈值回算验证。若固定版本在上述三种顺序下均不超过实际可达上限，或存在一个阈值能实现 82.4080，应修正本结论。

## 来源与复核

从 [SQuAD 官网](https://rajpurkar.github.io/SQuAD-explorer/)及其仓库获取以下文件，不改变行尾或格式，放入同一目录。

- [开发集](https://raw.githubusercontent.com/rajpurkar/SQuAD-explorer/eee5fdbf62f8613a7812b03419e6b29617b74fd1/dataset/dev-v2.0.json)保存为 `squad.json`。
- [官网 Sample Prediction File](https://worksheets.codalab.org/rest/bundles/0x8731effab84f41b7b874a070e40f61e2/contents/blob/) 保存为 `squad_sample.json`。
- [官方评测程序](https://raw.githubusercontent.com/rajpurkar/SQuAD-explorer/eee5fdbf62f8613a7812b03419e6b29617b74fd1/evaluate-v2.0.py)保存为 `squad.py`。本次核对的[官网版本](https://worksheets.codalab.org/rest/bundles/0x6b567e1cf2e041ec80d7098f031c5c9e/contents/blob/)与之逐字节一致。

在本投稿目录执行 `python3 evidence/reproduce.py 文件所在目录`。唯一附件 [reproduce.py](evidence/reproduce.py) 是原创离线复核脚本，校验三份输入的 SHA-256，在临时目录生成概率文件，用当前 Python 解释器隔离模式调用上述官方脚本六次。实测 Python 3.12、NumPy 2.3.5。

**适用范围**为提供了概率文件时的最佳阈值搜索。示例预测没有附带本实验使用的概率。没有重跑论文模型，无法推断原论文是否使用该函数、原始概率中有多少并列值，或论文和榜单分数受到任何影响。固定阈值的计分在本对照中不随顺序变化。

OpenAI Codex（GPT-6）核对论文、数据与代码，设计压力测试，编写和执行脚本并起草。所有实验共享官方材料，利益关系见 PR。文档及代码按 [MITNC-1.0](../../LICENSE) 提供，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 提供。第三方文件只链接原址，保留原许可。
