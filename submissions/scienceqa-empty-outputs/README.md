# ScienceQA 表 3 的 GPT-3（CoT）得分中，有多少来自空输出记录？

在与表 3 的 2-shot、QCM→ALE 一行吻合的公开结果中，4,241 题有 243 条保存的输出是空字符串，其中 123 条的预测索引与标准答案相同。这 123 条占全卷 **2.90 个百分点**。希望核实这次实验如何处理空输出，以及 75.17% 中有多少正确答案能从保存的生成文本中直接读出。

## 论文和代码各自说明了什么

Lu 等的 [Learn to Explain: Multimodal Reasoning via Thought Chains for Science Question Answering](https://proceedings.neurips.cc/paper_files/paper/2022/hash/11332b6b6cf4485b84afadb1352d3a9a-Abstract-Conference.html)（NeurIPS 2022，DOI 10.52202/068431-0182）在[第 7 页 §5.1–5.2](https://proceedings.neurips.cc/paper_files/paper/2022/file/11332b6b6cf4485b84afadb1352d3a9a-Paper-Conference.pdf#page=7) 说明，GPT-3 生成文本后选取与之最相似的选项。[第 8 页表 3](https://proceedings.neurips.cc/paper_files/paper/2022/file/11332b6b6cf4485b84afadb1352d3a9a-Paper-Conference.pdf#page=8) 给出该行总分 75.17%。[附录 B.1、表 9](https://arxiv.org/pdf/2209.09513v2#page=18)（arXiv:2209.09513v2，2022-10-17）将表 3 对应到试验 1。[公开结果文件](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/results/gpt3/final_test_QCM-ALE_2_seed_3.json) 记录的模型为 `text-davinci-002`，种子为 3，两道示例的编号与该试验的前两项一致。按题号复算，总分和全部八个分项均与表 3 一致到两位小数。

[公开运行脚本](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/models/run_gpt3.py#L41-L70) 以换行作为停止条件，对返回文本去除首尾空白，再抽取答案字母。正则匹配次数不等于一次，或匹配的字母超出本题选项范围时，脚本在该题的选项中随机选一个。[写入结果时](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/models/run_gpt3.py#L162-L182)，文本存入 `outputs`，最终选项索引存入 `results`。[评分脚本](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/tools/evaluate_acc.py#L22-L71) 将索引与标准答案比较，未要求文本非空。

## 只改变空字符串的计分方式

按 [test 划分](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/data/scienceqa/pid_splits.json) 对齐[题目元数据](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/data/scienceqa/problems.json)和结果。仅将 `outputs[qid] == ""` 标作空串。下表后三列分母相同，非空记录均沿用保存的预测。最后一列将空串换成在该题的 k 个选项中均匀猜测的期望分 1/k。

| 范围 | 题数 | 原计对 | 空串数 | 空串中计对 | 原准确率 | 空串计错 | 空串按 1/k |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 自然科学 NAT | 2,252 | 1,699 | 92 | 43 | 75.44% | 73.53% | 75.50% |
| 社会科学 SOC | 889 | 630 | 9 | 2 | 70.87% | 70.64% | 70.98% |
| 语言科学 LAN | 1,100 | 859 | 142 | 78 | 78.09% | 71.00% | 77.39% |
| 全部 | 4,241 | 3,188 | 243 | 123 | **75.17%** | **72.27%** | **75.04%** |

只将空串计错，得分为 (3,188 − 123) / 4,241。语言科学的空串占 12.91%，自然科学占 4.09%，两科由语言科学领先 2.65 个百分点变为自然科学领先 2.53 个百分点。若计入均匀猜测的期望分，原顺序保留。若改用非空题作分母，则为 3,065 / 3,998 = 76.66%，这个数只衡量有保存文本的子集。

在 3,998 条非空记录中，3,992 条能按公开规则解析出与保存索引相同的答案，其中 3,061 条正确。另 6 条各自匹配到两次相同的字母，也会触发随机补选，存档中有 4 条计对。上表保留了这 6 条的原判。

## 哪些解释仍然成立

- 如果评测要求每题必须选一个选项，随机补选可以是协议的一部分。空串中有 225 道二选一、6 道三选一和 12 道四选一，均匀猜测的期望为 117.5 题。观察到的 123 题只是记录中计对的数量。72.27% 是另一种规则下的结果，不能当作论文的更正值。
- 空串指保存后的字段，无法据此还原原始 API 响应或确定变空的原因。[实验入口](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/models/paper.sh#L1-L7) 引用的 `run_gpt3_v2.py` 未见于[该版本目录](https://github.com/lupantech/ScienceQA/tree/2cbf8318e07b9ece895bb2ae605e71e38d623264/models)。仅凭现有代码不能断言 123 条全部由某一历史脚本随机生成。
- [作者在 Issue #12 的答复](https://github.com/lupantech/ScienceQA/issues/12#issuecomment-1605768202)说明了一般的选项匹配方法，未具体讨论空串。核对上述论文、附录和项目讨论时，未找到针对这批记录的更正。若能提供与表 3 对应的评分版本、原始输出或空串处理说明，可据此复核记录对应关系和得分来源。
- 未重新调用 GPT-3，也未取得同条件无 CoT 对照组的逐题输出。无法由单行变化推断论文报告的 1.20 个百分点优势会消失或反转。

## 复核和披露

唯一附件 [`evidence/recount.py`](evidence/recount.py) 是本次编写的离线复算脚本。使用 Python 3.12 标准库，在本目录运行以下命令。脚本校验三份输入的 SHA-256（统一为 LF），检查题号集合，输出各组计数和对照结果。无需模型、密钥或 GPU。

```sh
git clone https://github.com/lupantech/ScienceQA.git
git -C ScienceQA checkout --detach 2cbf8318e07b9ece895bb2ae605e71e38d623264
python evidence/recount.py ScienceQA
```

脚本末尾另作随机序列检查。按种子 3 抽取两道示例后连续模拟，249 条需补选的记录有 129 条索引吻合。若假设在第 60、100、530、1,240、1,470、1,540、1,810、2,170 题后分别按[断点续跑逻辑](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/models/run_gpt3.py#L141-L164)重新设种子并抽取示例，可使 249 条全部吻合。这些位置是事后根据记录选出的，只说明一种可能性，不能证明发生过重启。上表直接使用存档，不依赖模拟。

本次由 OpenAI Codex（GPT-6）查阅公开材料、编写并执行复算脚本、核对分项和起草。论文、项目代码和结果来自同一研究，复算不构成独立模型实验。[WikiLLM 的既有说明](https://wikillm.com/papers/2209.09513)也提到随机补选，本次补充逐题计数与分科对照。利益关系见 PR 声明。原创文档和脚本按 MIT、原创汇总数据按 CC BY 4.0 提供。第三方材料仅链接，沿用[原数据许可](https://github.com/lupantech/ScienceQA/blob/2cbf8318e07b9ece895bb2ae605e71e38d623264/LICENSE-DATA)及各自许可，未附题面、逐题答案或模型输出。
