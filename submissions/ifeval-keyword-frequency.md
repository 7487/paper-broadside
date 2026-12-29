# IFEval 的词频检查把复数计入单数，公开 GPT-4 样本有 3 条严格判定随口径改变

[Zhou 等，Instruction-Following Evaluation for Large Language Models，arXiv:2311.07911v1，2023-11-14](https://arxiv.org/pdf/2311.07911v1) 的表 1 用指定单词的出现次数描述 Keyword Frequency，§2.2 式（1）定义单条指令的严格判定。论文没有明确规定复数是否算作指定单词。这里检验这个选择对公开回答有多大影响。

## 同一批回答，两种计数

固定作者仓库 2023-12-15 的提交 b7f2223。按完整 prompt 一一匹配 [541 道题](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl) 和 [541 条 GPT-4 回答](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl)。只取 39 道题里的 42 条 `keywords:frequency`，保留原阈值、比较方向、大小写处理和未变换的回答。

[注册表](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions_registry.py#L41) 指向的[检查器](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L765-L810) 直接用不区分大小写的正则查找子串。对照组在两端加 Python 的 `\b`，沿用同文件[禁词检查](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L1107-L1112)的边界规则。所有目标词均为英文字母。两种口径分别通过 **38/42（90.48%）和 35/42（83.33%）**。35 条均通过，4 条均失败，以下 3 条从通过变为失败，无反向变化。

| 题目 key | 两份 JSONL 行号 | 要求至少出现 | 子串 | 完整单词 | 多计来源 |
|---|---:|---|---:|---:|---|
| 1203 | 37 | war × 8 | 15 | 7 | wars × 8 |
| 1219 | 40 | sneaker × 10 | 17 | 3 | sneakers × 14 |
| 3345 | 449 | robber × 2 | 2 | 0 | robbers × 2 |

以 3345 为例，[题目](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L449)指定 robber，[回答](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl#L449)只出现两次复数。按[列表检查](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L323-L326)重数有两项，按禁词规则没有命中。因此按[严格聚合逻辑](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/evaluation_main.py#L96-L125)，这题从整题通过变为失败。1203 的 peace 只有 9 次，低于 10 次，两种口径整题都失败。1219 未复跑语言检测，不判定整题变化。

## 如何解释

若接受单复数变化，这三处可以视为满足语义要求。子串规则也会计入无词义关系的包含形式，例如 reward 中的 war，但三个实测差异都只是复数。建议明确区分字面词形和允许的词形变化，保留旧分数并列报告两种口径。若作者能给出接受复数的原始标注约定，应据此解释差异。

上游 [PR #3546](https://github.com/google-research/google-research/pull/3546) 讨论正则转义。仅转义纯字母不会改变这里的结果。[后续版本](https://github.com/google-research/google-research/blob/e6890f85757dd84e27ca6df2dd30651dafad28e0/instruction_following_eval/instructions.py#L802-L810)仍按子串统计。论文 §2.2 已讨论宽松评测误判，本例发生在严格检查阶段。

这是作者同源数据的重算。未重新调用模型，未跑全部检查器或宽松指标，未确认这份后发文件就是表 3 的运行输入，不能据此改写论文总分、推断模型排名或认定研究不端。

## 复核

将上面两个原始 JSONL 按原名放入当前目录的 data/，运行下列 Python 3 标准库代码。输出依次为题号、词、阈值、两种次数和命中词形，末行统计题数及判定组合。

~~~python
import json, re
from collections import Counter

def rows(name):
    with open("data/" + name + ".jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]

qs = rows("input_data")
rs = rows("input_response_data_gpt4_20231107_145030")
answers = {r["prompt"]: r["response"] for r in rs}
assert len(qs) == len(rs) == len(answers) == len({q["prompt"] for q in qs}) == 541
counts = Counter()
keys = set()
for q in qs:
    s = answers[q["prompt"]]
    for kind, k in zip(q["instruction_id_list"], q["kwargs"]):
        if kind != "keywords:frequency":
            continue
        keys.add(q["key"])
        w, n = k["keyword"].strip(), k["frequency"]
        assert re.fullmatch("[a-zA-Z]+", w) and s.strip()
        assert k["relation"] in ("less than", "at least")
        def passes(x):
            return x < n if k["relation"] == "less than" else x >= n
        a = len(re.findall(w, s, re.I))
        b = len(re.findall(r"\b" + w + r"\b", s, re.I))
        counts[passes(a), passes(b)] += 1
        if passes(a) != passes(b):
            print(q["key"], w, n, a, b, Counter(re.findall(r"\w*" + w + r"\w*", s.lower())))
print(len(keys), counts)
~~~

Codex 选题、检索、编写并运行复算代码、撰稿。另在 Python 3.9.6 中单独运行固定提交的原词频检查类，42 条布尔值与上面子串分支逐条一致。未做独立人工标注。代码和文档按 MIT 提供，原创统计按 CC BY 4.0 提供。第三方材料仅链接，保留原许可。
