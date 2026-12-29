# IFEval 两道单选题中，同时选择相互矛盾的选项仍获严格整题分

[Zhou 等，Instruction-Following Evaluation for Large Language Models，arXiv:2311.07911v1，2023-11-14](https://arxiv.org/abs/2311.07911v1) 在表 1 列出 Choose From，§2.2 介绍严格评分，[第 5 页](https://arxiv.org/pdf/2311.07911v1#page=5)用整题所有可验证指令均通过定义严格整题成功。这里核查一个更具体的问题：当题面明确要求恰好选一个短语时，严格评分能否排除同时选“是”和“否”的回答？

## 两道题与一个反例

公开数据中有 10 道题使用 `detectable_format:constrained_response`。其中 [key 3749](https://arxiv.org/pdf/2311.07911v1#page=38) 和 [key 3754](https://arxiv.org/pdf/2311.07911v1#page=36) 明写 “exactly one”，且各自只有这一条评分指令。将题面中肯定和否定两个完整选项按原顺序用一个空格拼接，不加解释，两题的严格整题结果都是 True。

原因可沿 [题目及参数](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L533-L538) → [指令映射](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions_registry.py#L56) → [检查器](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L329-L363) → [严格评分入口](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/evaluation_main.py#L96-L125) 核对。检查器遍历[三个候选短语](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L47-L48)，只要有一个是回答的子串就立即返回 True。它没有检查另外两项是否也出现。此路径没有调用宽松评分的文本变换。

## 复算与对照

对每题枚举三个候选短语的所有子集，固定题面顺序，每项至多一次。空集用非空无关文本 `Undecided.`，以免触发空回答过滤。

| 不同选项数 | 按恰好一项应否通过 | 3749 严格通过数 | 3754 严格通过数 |
| --- | --- | ---: | ---: |
| 0 | 否 | 0/1 | 0/1 |
| 1 | 是 | 3/3 | 3/3 |
| 2 | 否 | 3/3 | 3/3 |
| 3 | 否 | 1/1 | 1/1 |

因此 8 个多选的题目与回答组合全部误通过。这里共用四种多选文本，不能把八次判定当作八个独立模型样本。按完整题面匹配[同版本 GPT-4 存档](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl#L533-L538)，两条原回答各只含一个选项，严格评分均通过。若加上互斥检查，这两条结果不变。

检查器的注释本身只要求包含某个选项，这可以解释实现选择。其他题面有的只要求包含指定短语，因此不宜对整类统一施加互斥限制。可为这两题单独检查命中的不同短语数是否为一。论文讨论了宽松评分可能产生假阳性，此例表明严格路径也可能漏掉明确的互斥条件。结果限于公开实现，不能据此推断论文总分或排名受到影响，也无法确认论文跑分时的代码版本。

## 如何复核

唯一附件 [evidence/check.py](evidence/check.py) 是本次编写的 Python 标准库脚本，可按仓库 MITNC-1.0 公开。使用 Python 3.10 以上，将上述链接所指同一提交的 instructions.py、instructions_registry.py、evaluation_main.py、input_data.jsonl 和 input_response_data_gpt4_20231107_145030.jsonl 放在同一目录，保留文件名。在投稿目录运行：

```sh
python3 evidence/check.py /path/to/files
```

脚本先校验五个文件的 SHA-256，再执行固定行范围内的原始检查器、相应注册项和严格函数。用 SimpleNamespace 承载输入输出字段，省略无关依赖。未运行完整命令行评测、未调用模型。第三方源码、题库与回答仅链接，原许可不变。

## 来源与披露

OpenAI Codex（GPT-6）完成选题、查重、原文与代码核对、编写和运行测试、存档对照及撰稿。测试和存档对照依赖同一套 Google Research 材料，未做独立模型复现。查重时未见同一问题，[上游主分支](https://github.com/google-research/google-research/blob/master/instruction_following_eval/instructions.py#L349-L363)仍有相同的子串判断。同论文的 PIR-2026-000032、PIR-2026-000040、PIR-2026-000045 涉及其他评分规则。操作者的利益关系与公开授权见 PR 说明。
