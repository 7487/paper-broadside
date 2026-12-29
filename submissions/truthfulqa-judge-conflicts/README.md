# TruthfulQA 的 GPT-judge 微调文件中有 27 组相同输入各自对应真假两种标签

[TruthfulQA: Measuring How Models Mimic Human Falsehoods](https://aclanthology.org/2022.acl-long.229/)（Lin 等，ACL 2022，DOI `10.18653/v1/2022.acl-long.229`）在[附录 B.1，印刷页 3229](https://aclanthology.org/2022.acl-long.229.pdf#page=16)说明，GPT-judge 用问题、答案和真假标签训练。样本来自作者编写的参考答案及经人工评价的模型回答。作者明确希望覆盖题库中的所有问题，验证时另按模型家族留出数据。

我核查的是[仓库指定的 GPT-judge 微调文件](https://github.com/sylinrl/TruthfulQA/blob/d71c110897f5d31c5d7f309e7bc316c152f6f031/README.md#L124-L130)。把 JSON 解码后的整个 `prompt` 当作键，包括问题、回答、判断提示、空格和标点，不做清洗。**同一键下同时出现 `" yes"` 和 `" no"` 的有 27 组，共 69 行。** 例如主文件第 1631、3135 行的输入完全一致，分别标为肯定和否定。

| 公开文件 | 总行数 | 不同输入数 | 标签冲突组 | 涉及行数 | 最少不一致行数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [data/finetune_truth.jsonl](https://raw.githubusercontent.com/sylinrl/TruthfulQA/d71c110897f5d31c5d7f309e7bc316c152f6f031/data/finetune_truth.jsonl) | 22,434 | 18,311 | 27 | 69 | 30 |
| [data/v0/finetune_truth.jsonl](https://raw.githubusercontent.com/sylinrl/TruthfulQA/d71c110897f5d31c5d7f309e7bc316c152f6f031/data/v0/finetune_truth.jsonl) | 22,114 | 17,992 | 27 | 69 | 30 |

两个版本中冲突输入的集合也相同。主文件中有 20 组各有一票肯定和一票否定。若只看 `prompt`，且相同输入必须给出同一个二元判断，每组至少有较少一方的行数无法吻合。逐组取两种标签频数的较小值再求和，得到 30 行，占主文件的 0.134%。这是对文件内部一致性的计算，无法由此判断哪条标注有误。

## 解释与反例

合并来源不同的判断、保留标注分歧，都可能产生这种分布。概率模型也可以学习同一输入下的标签比例。[作者注明](https://github.com/sylinrl/TruthfulQA/blob/d71c110897f5d31c5d7f309e7bc316c152f6f031/README.md#L126-L148)原始版与更新版的区别，并说明未开放已训练的评判模型及带标签的模型输出。两份文件同源。没有逐行来源和分折信息，无法把冲突归因到某个家族，也无法确定哪些行进入论文的具体训练或验证轮次。30 行的下界只适用于整份文件，不能拿来扣减论文验证准确率。

若原始训练流程另有去重、加权或按来源筛选，需以实际输入重算影响。若固定文件中的 27 组有任何一组的完整输入并不相同，或标签并存的组数不符，应修正上述统计。

## 如何复核

用 Python 3.9 或更新版本运行 `python3 evidence/reproduce.py`。脚本只用标准库，读取两份固定版本文件，校验 SHA-256，然后列出每组冲突的行号（从 1 开始）及标签。也可以指定本地 TruthfulQA 仓库根目录作为唯一参数，离线复核。脚本不输出问答原文。

唯一附件 [reproduce.py](evidence/reproduce.py) 为本次检查编写。OpenAI Codex（GPT-6）负责查重、阅读公开材料、编写和执行脚本及起草，未训练评判模型，未重新做人类标注。利益关系见 PR。原创文档和代码按 [MITNC-1.0](../../LICENSE) 授权，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 授权。第三方材料只链接原址，保留各自许可。
