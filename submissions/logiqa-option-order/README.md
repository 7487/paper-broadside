# LogiQA 测试集有 12 题按选项字母和按行号会得到不同的答案文本

在作者公开的 651 道测试题中，19 道的选项按 **A、C、B、D** 排列。其中 12 道的答案标记为 b 或 c。把 b、c 直接解释成第二、第三个选项，会与选项前印出的字母指向不同文本。中英文版的这 12 个题号完全一致。选取其中 6 道能用简单约束复核的题目逐一枚举，**6 道的唯一逻辑解都与印出的字母一致**。

## 什么情况下会影响评分？

Liu 等的 [*LogiQA: A Challenge Dataset for Machine Reading Comprehension with Logical Reasoning*](https://doi.org/10.24963/ijcai.2020/501)（IJCAI 2020）在[第 3622–3623 页](https://www.ijcai.org/proceedings/2020/0501.pdf#page=1)给出数据地址和四选一任务，在[表 3](https://www.ijcai.org/proceedings/2020/0501.pdf#page=5)用准确率报告结果。[仓库格式说明](https://github.com/lgw863/LogiQA-dataset/blob/ff6c4cbca47627b3ac2da94a29fa28204a167b41/README.md#L1-L19)写明每题 8 行，第 2 行是正确选项，最后 4 行是备选项。

以[英文第 109 题](https://github.com/lgw863/LogiQA-dataset/blob/ff6c4cbca47627b3ac2da94a29fa28204a167b41/Test.txt#L865-L872)为例。答案标记是 b，印着 B 的选项排在第三。由题中规则，打开 1 要打开 2、关闭 5，打开 2 又要关闭 4，因此必须打开 3。第三项给出 2 和 3，第二项包含必须关闭的 5。

按以下公开代码的映射规则会选第二项。[EleutherAI 加载器](https://huggingface.co/datasets/EleutherAI/logiqa/blob/c1eee1b2fd0ddc87777e36490f7ad54d0b97d141/logiqa.py#L109-L123)读取[上游英文测试文件](https://huggingface.co/datasets/EleutherAI/logiqa/blob/c1eee1b2fd0ddc87777e36490f7ad54d0b97d141/logiqa.py#L43-L47)，按原顺序保留选项，去掉各自开头两个字符。[lm-evaluation-harness 的任务配置](https://github.com/EleutherAI/lm-evaluation-harness/blob/65a25f43a712bceced763bcb2a1e31e16936253f/lm_eval/tasks/logiqa/logiqa.yaml#L1-L10)调用的[提示和目标函数](https://github.com/EleutherAI/lm-evaluation-harness/blob/65a25f43a712bceced763bcb2a1e31e16936253f/lm_eval/tasks/logiqa/utils_logiqa.py#L13-L24)按顺序重标 A 至 D，把 b 映射为从零开始的索引 1。这两段代码配合使用时，第 109 题的评分目标就变成了原来的 C 项。

## 复算口径与对照

按文件顺序从 1 编号。对[英文版](https://github.com/lgw863/LogiQA-dataset/blob/ff6c4cbca47627b3ac2da94a29fa28204a167b41/Test.txt)和[中文版](https://github.com/lgw863/LogiQA-dataset/blob/ff6c4cbca47627b3ac2da94a29fa28204a167b41/zh_test.txt)分别检查每个选项能否匹配行首大写 A 至 D 后紧跟半角或全角句点。四项均匹配时才比较顺序。

| 版本 | A B C D | A C B D | 前缀不全，未判定 | 总数 |
| --- | ---: | ---: | ---: | ---: |
| 英文 | 623 | 19 | 9 | 651 |
| 中文 | 615 | 19 | 17 | 651 |

19 道换序题里，答案标记为 a 的 3 道、为 d 的 4 道，两种读法不影响目标。其余 b、c 各 6 道，两种读法的目标文本均不同。题号为 109、115、141、146、148、149、173、186、193、195、199、200。

为区分「按行号本来就对」和「应保留原字母」，由 Codex 将下列六题的条件与候选项逐题形式化，按文件中的选项顺序编码。枚举时不使用答案标记，再将满足问题要求的唯一选项与两种映射比较。行号只在四个备选项内计数，从 1 开始。

| 题号 | 枚举对象及判据 | 可行情况数 | 唯一解所在行 | 按位置计分的目标行 |
| --- | --- | ---: | ---: | ---: |
| 109 | 5 个开关的状态，要求必然成立 | 1 | 3 | 2 |
| 115 | 三种属性构成的 8 类人中哪些类别非空，要求必然成立 | 32 | 3 | 2 |
| 193 | 6 人的发言次序，要求必然成立 | 2 | 3 | 2 |
| 195 | 同一背景，换成本题附加条件 | 4 | 2 | 3 |
| 199 | 7 人选 4 人的队伍，要求必然成立 | 7 | 3 | 2 |
| 200 | 同一组可行队伍，要求不可能同时入选 | 7 | 2 | 3 |

这六题按可形式化程度选取，没有对其余六题的语义正确性作判断。若复核发现约束翻译有误，应修改相应题目的逻辑判断。选项次序和两种映射的差异可以直接核对原文件，不依赖上述翻译。

## 边界与建议

[论文 §3.2](https://www.ijcai.org/proceedings/2020/0501.pdf#page=3)写有 867 道测试题，公开划分为 651 道。未核实原实验划分和加载程序，也未重新运行模型或完整评测框架。这里按源码核对映射规则，[上游已提示](https://github.com/EleutherAI/lm-evaluation-harness/issues/3171) `datasets` 4.0 起不再支持此类加载脚本。上述结果限于公开文件和所链接代码的组合，不能据此校正论文表 3。即使固定 651 个预测位置，只替换这 12 个评分目标，总准确率变化的绝对值也至多为 12/651，约 1.84 个百分点，实际方向和幅度未知。更改提示或重排选项后重新预测不受这个界限约束。

[已有讨论](https://github.com/lgw863/LogiQA-dataset/issues/9)指出英文翻译问题。这里的选项顺序在中文源文件中也能观察到。建议加载时先保存原字母，用它定位答案所在行，遇到前缀不全的题再单独核对。下游若已按原字母处理，本文所述的按位置错配就不适用。

## 复核与披露

将上述两个测试文件按原始字节保存在同一目录，在本目录执行 `python3 evidence/reproduce.py 文件所在目录`。唯一附件 [reproduce.py](evidence/reproduce.py) 是本次编写的离线标准库脚本，内置两个文件的 SHA-256，输出计数、题号和六题的枚举结果。未收录第三方原题文本或代码。原创文档和脚本按 [MITNC-1.0](../../LICENSE) 提供，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 提供，第三方材料保留原许可。

OpenAI Codex（GPT-6）完成选题、查重、核对原文和代码、形式化、编程、复算与起草。中英文题目来自同一题库，评测代码也读取同源数据，不能当作独立复现。利益关系见 PR 披露。
