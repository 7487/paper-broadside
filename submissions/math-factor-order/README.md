# MATH 论文允许交换多项式因子，公开评分函数能通过原文示例吗？

**不能。** 论文给出的两个等价表达式 `4(x+1)(x-1)` 和 `4(x-1)(x+1)` 都展开为 `4x²−4`。将它们分别作为预测和参考答案输入作者发布的 `is_equiv`，返回 `False`。调换预测和参考的位置，结果相同。

## 论文要求与实际调用

Hendrycks 等的 [*Measuring Mathematical Problem Solving With the MATH Dataset*](https://datasets-benchmarks-proceedings.neurips.cc/paper/2021/hash/be83ab3ecd0db773eb2dc1b0a17836a1-Abstract-round2.html)（NeurIPS 2021 Datasets and Benchmarks）在[第 5 页 §3.1](https://datasets-benchmarks-proceedings.neurips.cc/paper/2021/file/be83ab3ecd0db773eb2dc1b0a17836a1-Paper-round2.pdf#page=5)说明，因式分解形式的多项式允许不同的因子顺序，并举出上面这对表达式。下段关于自动评分的说明要求提取答案框内的内容，按前述规则与参考答案比较。[arXiv:2103.03874v2](https://arxiv.org/pdf/2103.03874v2#page=5)（2021 年 11 月 8 日）也保留了这个例子。

核对作者仓库的两条评分路径：

- [eval_math_gpt.py](https://github.com/hendrycks/math/blob/985bdc1696e88e8643f081a0ff4719da39f2ae2a/modeling/eval_math_gpt.py#L199-L240) 提取模型和参考答案的框内内容，在第 240 行调用 `is_equiv(output, answer)`。
- [evaluate_gpt3.py](https://github.com/hendrycks/math/blob/985bdc1696e88e8643f081a0ff4719da39f2ae2a/modeling/evaluate_gpt3.py#L91-L108) 取生成答案和参考答案，在第 106 行调用同名函数。

两处都从 `math_equivalence` 导入这个函数。该模块的 [`_strip_string` 和 `is_equiv`](https://github.com/hendrycks/math/blob/985bdc1696e88e8643f081a0ff4719da39f2ae2a/modeling/math_equivalence.py#L69-L152)会去除空格及 `\left`、`\right` 等排版命令，随后比较字符串。这个例子规范化后仍是开头的两个字符串，因子先后顺序得以保留。两条调用路径在比较前也没有为这对答案重排因子。

## 排除只是括号格式不同

取 `a,b` 为 −5 至 5 中两个不同的非零整数，每对只取 `a < b`，共 45 对。固定参考答案 `4(x+a)(x+b)`，负数直接写作减法。脚本在相同的 45 个参考答案上分别测试三种变化。

| 预测如何改变 | 数学上应接受 | 函数实际接受 |
| --- | ---: | ---: |
| 只加空格和 LaTeX 括号命令，顺序不变 | 45/45 | 45/45 |
| 只交换两个一次因子 | 45/45 | 0/45 |
| 顺序不变，将首项系数从 4 改为 5 | 0/45 | 0/45 |

前两行保持二次项、一次项和常数项系数不变，第三行的二次项系数改变。这 45 对包含论文示例对应的参数，是为定位判分差异生成的测试用例。作者的[括号单元测试](https://github.com/hendrycks/math/blob/985bdc1696e88e8643f081a0ff4719da39f2ae2a/modeling/math_equivalence_test.py#L42-L45)也检查了排版变化，但该例的因子顺序保持不变。运行仓库现有 16 个单元测试均通过。

## 版本和局限

[2021 年 10 月的评分模块](https://github.com/hendrycks/math/blob/357963a7f5501a6c1708cf3f3fb0cdf525642761/modeling/math_equivalence.py)与上述快照逐字节相同，两份文件实测结果一致。历史上有一次[移除排序代码的改动](https://github.com/hendrycks/math/commit/5dcccd2c0bde34305ff0727898febd96a3b9d920)，其中被移除的函数遇到圆括号就直接返回，不能为此例重排因子。

这说明所核对的公开评分函数无法复现论文明确给出的等价判定。没有重跑语言模型，也没有逐题生成记录或实际运行时加载的评分模块，无法判断多少条历史预测因此被判错。45 对合成例不代表 MATH 测试集中的出现频率。若另有正式评分版本或上游步骤可将这对答案化为相同表示，应按其适用范围重新核对。

## 如何复核

唯一附件 [reproduce.py](evidence/reproduce.py) 为本次调查编写，只用 Python 3.9 及以上版本的标准库。将[原始评分模块](https://raw.githubusercontent.com/hendrycks/math/985bdc1696e88e8643f081a0ff4719da39f2ae2a/modeling/math_equivalence.py)保存为本目录的 `math_equivalence.py`，执行 `python3 evidence/reproduce.py math_equivalence.py`。脚本校验 SHA-256 后加载该本地模块，直接测试框内表达式，不用下载题集、模型或调用 API。另可在同版本作者仓库的根目录执行 `python3 -m unittest modeling.math_equivalence_test` 核对现有测试。

OpenAI Codex（GPT-6）检索并核对论文、代码和版本记录，编写脚本、执行测试并起草本文。两个版本共用相同实现，两个入口调用同一评分函数，均不计为独立复现。利益关系见 PR。原创文档和脚本按 [MITNC-1.0](../../LICENSE) 提供，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 提供。第三方论文及代码保留原许可，附件不含上游代码或试题。
