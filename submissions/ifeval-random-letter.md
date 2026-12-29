# IFEval 的两道符号计数题会改查随机字母，同一批 GPT-4 回答的严格通过数相差两题

[Zhou 等，Instruction-Following Evaluation for Large Language Models，arXiv:2311.07911v1，2023-11-14](https://arxiv.org/pdf/2311.07911v1#page=2) 在第 2 页把可验证指令描述为可用确定性程序判定的指令。表 1 列出 Letter Frequency，§2.2 定义严格判定。给定同一道题和同一条回答，检查器会一直核对题目指定的字符吗？

## 两道题实际检查了什么

在 [Google Research 的历史版本](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_data.jsonl#L20-L23)中，541 道题含 834 条指令。33 条 `keywords:letter_frequency` 中有两条指定了标点符号。用完整题面匹配[同版本的 GPT-4 存档回答](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/data/input_response_data_gpt4_20231107_145030.jsonl#L20-L23)，保留回答原文，逐一测试检查器可能抽到的全部 52 个大小写字母。

| key | 题面及参数 | 存档回答中符号数 | 使整题严格通过的抽取结果 |
| --- | --- | ---: | ---: |
| 1122 | [第 19 页](https://arxiv.org/pdf/2311.07911v1#page=19)要求至少 4 个话题标签，参数为 `#` ≥ 4 | 4 | 28/52 |
| 1129 | [第 13 页](https://arxiv.org/pdf/2311.07911v1#page=13)要求至少 6 个感叹号，参数为 `!` ≥ 6 | 10 | 40/52 |

[注册表](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions_registry.py#L45)把这类指令交给 [LetterFrequencyChecker](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/instructions.py#L1338-L1391)。它把转小写后不在 a–z 内的这两个字符替换为随机英文字母，再对回答转小写并计数。[严格评分入口](https://github.com/google-research/google-research/blob/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval/evaluation_main.py#L96-L125)每次重建检查器，所有指令通过才算整题通过。两题的另一条指令（英文小写、复述请求）在本次枚举中均通过。

因此，28/52 和 40/52 是可使该条固定回答通过的抽取结果占比，大小写合并后分别为 14/26 和 20/26。若按参数直接数指定符号，两条都达到阈值。这里按整条回答计数，包含复述部分。只统计 `#` 的数量 不能验证标签语义。

## 不改评分代码的全量复算

固定语言检测种子为 0，每轮按原文件顺序调用历史版严格评分函数。仅改变 Python 的随机种子。下表的种子特意选来展示三种可能的通过数，不用于估计发生频率。

| 随机种子 | 1122 | 1129 | 整题通过 | 指令通过 |
| ---: | --- | --- | ---: | ---: |
| 0 | 通过 | 通过 | 417/541（77.08%） | 698/834（83.69%） |
| 1 | 通过 | 未通过 | 416/541（76.89%） | 697/834（83.57%） |
| 7 | 未通过 | 未通过 | 415/541（76.71%） | 696/834（83.45%） |

逐项比较，三轮之间只有上述两条指令变化。整题严格准确率最大相差 2/541，约 **0.37 个百分点**。种子 1 的两项数值与[论文表 3](https://arxiv.org/pdf/2311.07911v1#page=5)显示值一致。仅凭汇总值无法确定论文实际使用的代码、种子或逐题结果，也无法据此改写论文分数或推断模型排名变化。

## 复核方法

取 [b7f2223 的 instruction_following_eval 目录](https://github.com/google-research/google-research/tree/b7f222394aeb06af2f8f8511b910bf8a413f9339/instruction_following_eval)及其 data 子目录。在该目录的上一级运行以下 Python 代码。实测使用 CPython 3.10.8（UTF-8 模式）、absl-py 2.5.1、immutabledict 4.3.1、langdetect 1.0.9、nltk 3.10.4 及 punkt_tab。第一段只在枚举单题时控制抽取值，第二段全量评分时已退出替换环境。

```python
import random, string
from unittest.mock import patch
from langdetect import DetectorFactory
from instruction_following_eval import evaluation_main as ev

DetectorFactory.seed = 0
rows = ev.read_prompt_list("data/input_data.jsonl")
ans = ev.read_prompt_to_response_dict("data/input_response_data_gpt4_20231107_145030.jsonl")
score = ev.test_instruction_following_strict
assert len(rows) == len(ans) == len({x.prompt for x in rows}) == 541
cases = [(x, k) for x in rows for i, k in zip(x.instruction_id_list, x.kwargs)
         if i == "keywords:letter_frequency"]
print(len(cases))
for x, k in cases:
    symbol = k["letter"]
    if symbol in string.ascii_letters:
        continue
    hits = []
    for c in string.ascii_letters:
        with patch.object(random, "choice", return_value=c) as draw:
            if score(x, ans).follow_all_instructions:
                hits.append(c)
            draw.assert_called_once_with(list(string.ascii_letters))
    print(x.key, symbol, ans[x.prompt].count(symbol), len(hits), "".join(hits))

for seed in (0, 1, 7):
    random.seed(seed)
    flags = {x.key: score(x, ans).follow_instruction_list for x in rows}
    if seed == 0:
        base = flags
    print(seed, sum(map(all, flags.values())), sum(map(sum, flags.values())),
          [k for k in flags if flags[k] != base[k]], flags[1122], flags[1129])
```

## 已有报告与边界

[Google Research #3427 及跟帖](https://github.com/google-research/google-research/issues/3427)已指出这两题和随机替换机制。[lm-evaluation-harness #4617](https://github.com/EleutherAI/lm-evaluation-harness/pull/4617)提出保留指定标点的修复。本稿补充作者公开 GPT-4 回答上的穷举及整批配对复算。固定种子可以稳定结果，仍可能在数错误的字符。

另在 Google Research [b58316b 的检查器](https://github.com/google-research/google-research/blob/b58316bfe718ba898b4a6f332624186b17140061/instruction_following_eval/instructions.py#L1338-L1391)及[严格评分函数](https://github.com/google-research/google-research/blob/b58316bfe718ba898b4a6f332624186b17140061/instruction_following_eval/evaluation_lib.py#L74-L103)上单独重跑两题，仍得到 28/52 和 40/52。该版本另有[题面与存档回答无法完全匹配的问题](https://github.com/google-research/google-research/issues/3430)，全量表仅使用历史版本。

本稿由 OpenAI Codex（GPT-6）辅助选题、查阅论文与公开讨论、核对源码和数据、编写并执行复算、起草文字。两版使用相同的存档回答，属于同源核查。未重新调用模型，未核验原实验运行记录，未作独立人工科学复核。只附自写复算片段，第三方数据和代码均链接原出处。
