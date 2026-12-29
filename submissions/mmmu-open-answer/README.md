# MMMU 在同一道吞吐量题上给两份错答计分，漏判一份正答

MMMU 验证题 `validation_Computer_Science_9` 的标准答案是 **60**。将四份公开的第三方回答送入 MMMU 评分器，得到以下结果。两份回答在推理中提到 60，结论分别是 15 和 75，评分器都判对。另一份明确以 60 作答，评分器却只提取到 75，判错。第四份同样答 60，正常得分。

## 论文说了什么

Yue 等人的 [MMMU（CVPR 2024，第 9561 页）](https://doi.org/10.1109/CVPR52733.2024.00913) 和 [arXiv:2311.16502v4（2024-06-13，§4.1 Evaluation）](https://arxiv.org/html/2311.16502v4#S4.SS1.p4) 说明，评测采用微平均准确率，通过规则抽取数字和结论短语，旨在减少长回答中推理和计算过程的干扰。如果一份回答给出了明确的最终数值，评分器能否按这个数值判分？

本题要求算出每对服务器和客户端之间的最大吞吐量，单位为 Mbps。四对连接平分容量为 300 的中间链路，两端链路各自的容量为 80 和 60。每对的上限为 `min(80, 300/4, 60) = 60`，与[官方验证集答案](https://github.com/MMMU-Benchmark/MMMU/blob/e68841074635dfc9817be17059d747c095427fb7/mmmu/answer_dict_val.json#L1117-L1120)一致。这里的 60 既是题设条件，又恰好是答案。

## 逐条重放

四份记录来自 [VLMEval/OpenVLMRecords](https://huggingface.co/datasets/VLMEval/OpenVLMRecords)。下表每个链接均固定到同一版本。四个工作簿的 `Sheet1` 第 330 行具有相同的题号、题面和标准答案，分别见 A、C、I 列。直接读取 W 列 `prediction`，将原文交给[官方开放题解析和评分流程](https://github.com/MMMU-Benchmark/MMMU/blob/e68841074635dfc9817be17059d747c095427fb7/mmmu/main_parse_and_eval.py#L35-L65)。表中只列去重并排序的数字候选，实际判分保留全部候选。

| 记录名 | 末行结论 | 全文提取的数字 | 全文判分 | 仅传入末个非空行 |
| --- | ---: | --- | --- | --- |
| [Claude3V_Haiku](https://huggingface.co/datasets/VLMEval/OpenVLMRecords/blob/c29391cf912cae8dd2a7579e02ba1f7cd7ed9e8a/mmeval/Claude3V_Haiku/Claude3V_Haiku_MMMU_DEV_VAL.xlsx) | 15 | 15、60、80、300 | 对 | 错 |
| [GeminiFlash1-5-002](https://huggingface.co/datasets/VLMEval/OpenVLMRecords/blob/c29391cf912cae8dd2a7579e02ba1f7cd7ed9e8a/mmeval/GeminiFlash1-5-002/GeminiFlash1-5-002_MMMU_DEV_VAL.xlsx) | 75 | 1、60、75、80、300 | 对 | 错 |
| [GeminiPro1-5](https://huggingface.co/datasets/VLMEval/OpenVLMRecords/blob/c29391cf912cae8dd2a7579e02ba1f7cd7ed9e8a/mmeval/GeminiPro1-5/GeminiPro1-5_MMMU_DEV_VAL.xlsx) | 60 | 75 | 错 | 对 |
| [GeminiFlash2-0](https://huggingface.co/datasets/VLMEval/OpenVLMRecords/blob/c29391cf912cae8dd2a7579e02ba1f7cd7ed9e8a/mmeval/GeminiFlash2-0/GeminiFlash2-0_MMMU_DEV_VAL.xlsx) | 60 | 4、60、75、300 | 对 | 对 |

**前两份为何得分？** [解析器](https://github.com/MMMU-Benchmark/MMMU/blob/e68841074635dfc9817be17059d747c095427fb7/mmmu/utils/eval_utils.py#L123-L172)可以保留多行包含提示词的片段，抽取其中的数字。[评分器](https://github.com/MMMU-Benchmark/MMMU/blob/e68841074635dfc9817be17059d747c095427fb7/mmmu/utils/eval_utils.py#L200-L225)遇到任一相等的数值就给分。第一份把 60 又除以 4，第二份取了中间链路的份额 75。两份都在描述链路容量时写过 60。只将全文中的 `60 Mbps` 改成 `sixty Mbps`，末行不动，两份的候选都失去 60，均改判错。第四份做同样替换，末行仍有独立的 60，仍判对。

**第三份为何失分？** 这份回答对瓶颈的解释前后不一致，但结尾说明最低有效容量为 60，末行也是 `**Answer:** 60`。解析器查找的提示词之一是 `answer` 后接空格，此处紧接冒号。正文已命中其他提示词，程序就不再回退到整段取数，最终只留下数字 75。仅把末行改为 `The answer is 60`，候选变为 60 和 75，判对。单独输入原来的末行时，没有提示词命中，程序反而会从整行取到 60。

## 如何复核

唯一附件 [evidence/replay.py](evidence/replay.py) 是本次编写的 MIT 许可脚本。它从上表固定版本下载四份工作簿到内存，输出题号、题型、标准答案、记录名、判分和数字候选。第三方材料保留原许可，不随稿分发。

本次使用 Python 3.15.3、NumPy 2.5.5 和 openpyxl 3.1.5。安装 `numpy` 和 `openpyxl` 后，将 [MMMU 固定版本](https://github.com/MMMU-Benchmark/MMMU/tree/e68841074635dfc9817be17059d747c095427fb7) 放在当前目录的 `MMMU` 下，从投稿目录运行以下命令。只需该版本的 `mmmu/answer_dict_val.json` 和 `mmmu/utils/eval_utils.py`，保留目录结构即可。

```sh
python evidence/replay.py MMMU/mmmu
```

`full` 为原文，`last` 为末个非空行，`words` 和 `cue` 是上述人工改写。脚本直接调用 `parse_open_response` 和 `evaluate`，后者将开放题交给 `eval_open`。另用 [2024-05-31 的公开版本](https://github.com/MMMU-Benchmark/MMMU/tree/f3e473e1e7af2c65a56ab66d7b3cf09c5dbaf0b9/eval) 及该版答案文件重放，参数改为 `MMMU/eval`，结果相同。也核对了 [2026-12-15 的修订](https://github.com/MMMU-Benchmark/MMMU/commit/e68841074635dfc9817be17059d747c095427fb7) 和处理数字分组、科学计数法的 [PR #385](https://github.com/MMMU-Benchmark/MMMU/pull/385)，后者的[候选代码](https://github.com/anticipate218/MMMU/blob/a54109905929e67ffa9aa56cc70f408b18709004/mmmu/utils/eval_utils.py)在这四条上也给出相同结果。

## 能说明什么

这些记录是看过结果后挑选的单题反例和对照，共用题目、答案和评分器。它们表明，整段作答时，提到题设数字可以掩盖错误结论，正确结论也可能因排版被漏掉。只取末行用于定位差异，无法据此推荐通用评分规则。论文 [§5 的 1% 答案抽取错误](https://arxiv.org/html/2311.16502v4#S5.F5)来自 150 个抽样的 GPT-4V 错例，分母与本次检查不同。

未重新运行模型，未验证第三方记录对应的实际模型版本，也未复现论文或第三方榜单。这里的判分均为本次调用 MMMU 公开代码的结果，不能据此估计总体误判率、净分差或排名变化。

OpenAI Codex（`gpt-6.3-astra`）参与选题、检索、核对论文与代码、检查工作簿、编写和执行脚本及起草。多次重放使用同源材料，尚待独立人工科学复核。操作者的利益关系声明见 PR 正文。
