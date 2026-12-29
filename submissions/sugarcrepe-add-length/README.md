# SugarCrepe 的 ADD 题只选字符较少的一句，能答对 2,726/2,754 题

SugarCrepe 要求模型在两条描述中选出与图像相符的一条。在添加物体或属性的两组题上，**不看图，只选字符较少的一句，按题合计准确率为 98.98%**，等长的 8 题全部计错。换成按空白分词、选词数少的一句，仍能答对 2,694 题（97.82%）。

## 原文和已有线索

Hsieh 等的 [*SugarCrepe: Fixing Hackable Benchmarks for Vision-Language Compositionality*](https://proceedings.neurips.cc/paper_files/paper/2023/hash/63461de0b4cb760fc498e85b18a7fe81-Abstract-Datasets_and_Benchmarks.html)（NeurIPS 2023）在 [§4.2](https://proceedings.neurips.cc/paper_files/paper/2023/file/63461de0b4cb760fc498e85b18a7fe81-Paper-Datasets_and_Benchmarks.pdf#page=5)说明，ADD 的负例通过在正确描述中添加与图像不符的物体或属性得到。两选一随机猜测的期望准确率为 50%。

[§5.1](https://proceedings.neurips.cc/paper_files/paper/2023/file/63461de0b4cb760fc498e85b18a7fe81-Paper-Datasets_and_Benchmarks.pdf#page=6) 重点检验常识和语言流畅性两类偏差。作者在 [§6.1](https://proceedings.neurips.cc/paper_files/paper/2023/file/63461de0b4cb760fc498e85b18a7fe81-Paper-Datasets_and_Benchmarks.pdf#page=10)也说明，仍可能存在其他偏差。Udandarao 等在 [*A Good CREPE needs more than just Sugar*](https://arxiv.org/pdf/2506.08227v1#page=3)（arXiv:2506.08227v1，2025-06-09，第 3 页）已根据未经长度归一化的语言模型分数指出 ADD 可能有严重长度偏差。本次直接计数字符，并用模型存档检查长度规则失效的题。

## 按公开数据复算

把任一候选句的得分定义为其 Python 字符串长度的相反数。直接读取 JSON 解码后的 Unicode 字符串，保留空格和标点。沿用[官方检索程序](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/main_eval.py#L45-L68)的严格大于判据，只有 `len(caption) < len(negative_caption)` 时计对。换序不会影响结果。

| 官方文件 | 题数 | 正例较短（计对） | 等长 | 正例较长 | 准确率 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [ADD-OBJ](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/data/add_obj.json) | 2,062 | 2,037 | 7 | 18 | 98.79% |
| [ADD-ATT](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/data/add_att.json) | 692 | 689 | 1 | 2 | 99.57% |
| [REPLACE-OBJ](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/data/replace_obj.json) | 1,652 | 746 | 177 | 729 | 45.16% |
| [REPLACE-ATT](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/data/replace_att.json) | 788 | 349 | 144 | 295 | 44.29% |

后两行是对照。把新增概念换成替换概念，规则的优势消失。这里的 98.98% 只覆盖前两行，不能外推到整套评测。

## 模型是否依赖长度？

[表 6](https://proceedings.neurips.cc/paper_files/paper/2023/file/63461de0b4cb760fc498e85b18a7fe81-Paper-Datasets_and_Benchmarks.pdf#page=9)报告 GPT-4V 在 ADD-OBJ、ADD-ATT 上分别为 91.59%、91.76%。按[作者的两种选项顺序](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/gpt-4v-results/readme.md#L5-L22)，逐题核对[正例在前](https://github.com/RAIVNLab/sugar-crepe/tree/0047054b243992f0fad63d6f64f7544862daf846/gpt-4v-results/positive-first)和[负例在前](https://github.com/RAIVNLab/sugar-crepe/tree/0047054b243992f0fad63d6f64f7544862daf846/gpt-4v-results/negative-first)的记录。题号、图像文件名和两句文本均与题集相符。按存档中的 `multiple_choice_answer` 是否等于正例判分，与 `correct` 一致。两种顺序分别答对 1,859 和 1,918 道物体题、604 和 666 道属性题，取平均可复得表 6 的两项分数。

**在正例更长的 20 题中，GPT-4V 有 17 题在两种顺序下都答对。** 例如物体题 [JSON 键 63](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/data/add_obj.json#L317-L321) 的正例长 65 个字符，负例长 63 个字符，[正例在前](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/gpt-4v-results/positive-first/gpt4v-add_obj.json#L632-L641)和[负例在前](https://github.com/RAIVNLab/sugar-crepe/blob/0047054b243992f0fad63d6f64f7544862daf846/gpt-4v-results/negative-first/gpt4v-add_obj.json#L632-L641)均选了正例。这些反例排除了用“总选短句”完整解释该模型存档的可能。

这项复算表明，ADD 高分本身不足以证明答题者对照了图像和新增概念。规则是看过公开数据后选的。没有重跑模型、重新解释原始自由文本输出或核实图片内容，也不能根据这 20 题估计长度信号对模型的因果影响。可在正例较长、等长、较短三类样本上做平衡评测，分别报告准确率。

## 复核和许可

唯一附件 [reproduce.py](evidence/reproduce.py) 为本次核查编写。在本目录运行 `python3 evidence/reproduce.py`，使用 Python 3.9 以上版本的标准库，读取固定版本的四份题集和四份作答存档并校验 SHA-256。离线时可追加作者仓库根目录路径。脚本仅输出汇总。

OpenAI Codex（GPT-6）参与选题、查重、文献核对、编写和运行脚本、起草。题集和模型存档来自同一仓库，与前述跟进研究共用基准，不能视作独立数据验证。利益关系见 PR 披露。原创文档和脚本按 [MITNC-1.0](../../LICENSE) 提供，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 提供。第三方资料仅链接，保留原许可。
