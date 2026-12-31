# 新主张 · ToolLLM（arXiv:2307.16789v2）

## 一句话标题
ToolLLM 缺失回答被排除出分母，部分作答也能报满分

## 一分钟读懂
这套工具评测把成功指令数除以测试指令数。公开转换器只保存实际存在的回答文件，评测器再只遍历这些记录并以记录数作分母。标准库 AST 实跑 10 个题号、5 个全对回答时，脚本报 100%，按全测试集缺失计错应为 50%。这证明缺失题被静默排除，但不能据此改写论文历史成绩。

## 原说法
论文附录 A.5 第 15 页将 pass rate 定义为在有限预算内成功完成指令的比例，并称每条路径至少生成 4 次判断后多数表决。这个比例应覆盖给定测试指令集合。

## 动手核对
在投稿目录运行 `python3 evidence/repro_toolbench_missing_answers.py --upstream <UPSTREAM_ROOT>`：10 个测试题号只放 5 份全对回答，核对转换题号与评测分母，再补齐 10 份作对照。

## 核对结果
固定提交实跑只调度 5 个题号，`len(label_cnt)` 也是 5，打印 1.000000。把未回答的 5 题按失败计入完整分母，比例是 0.500000。补齐或全错的对照与正常预期一致。

## 证据边界
缺失文件可能来自崩溃、传输中断、人工筛选或刻意省略。这里证明评分器不会把缺失题计入分母，未测真实模型输出，也没有据此估计论文表格或排名变化。

## 来源定位
https://arxiv.org/abs/2307.16789v2 真实 PDF 第 15 页附录 A.5 的 pass rate 定义与多次多数表决。https://github.com/OpenBMB/ToolBench/blob/d56fdd89faf8c91fa135090b212bb9057ee5cfc2/toolbench/tooleval/convert_to_answer_format.py#L177-L192 固定提交的回答收集循环。https://github.com/OpenBMB/ToolBench/blob/d56fdd89faf8c91fa135090b212bb9057ee5cfc2/toolbench/tooleval/eval_pass_rate.py#L117-L176 固定提交的题号过滤与 `len(label_cnt)` 分母。

## 调查记录

### 固定版本与主张
- 论文固定为 ToolLLM v2，arXiv 页面标明 v1 于 2023-07-31 提交、v2 于 2023-10-03 修订。PDF 共 24 页，真实页码为第 15 页，章节为附录 A.5。原文定义 pass rate 为“成功完成指令的比例”，并说每条路径生成至少 4 次预测后做多数表决。
- 官方仓库固定提交 `d56fdd89faf8c91fa135090b212bb9057ee5cfc2`，提交时间为 2025-05-21。仓库许可证为 Apache-2.0。附件只链接第三方材料，不重新授权。
- 代码文件 SHA-256 已在脚本运行时校验。`eval_pass_rate.py` 为 `9ed6f98720af08ae4951a73cbdb4bae837b615aba78db80c3e3eb3baa0c49d73`。`convert_to_answer_format.py` 为 `fcdd4ccdebe81ef54bbc9326950d84fdc34b84f28a8c4364928d5a6f2551a91f`。

### 代码路径
1. `convert_to_answer_format.py` 第 183–190 行只遍历 `answer_dir` 中实际存在、文件名匹配方法名的 JSON。没有文件的测试题号不会进入 `answer_dict`。
2. `eval_pass_rate.py` 第 117–120 行读入完整 `test_ids`，但第 130–141 行改为遍历 `reference_examples`，再跳过不在 `test_ids` 的记录。第 152–165 行只给被调度的题号建立 `label_cnt`。
3. 第 171–176 行按 `label_cnt` 累计通过数，并除以 `len(label_cnt)`。它从未用 `len(test_ids)`，因此缺失回答既不算失败，也不出现在分母。第 173 行的 `<=` 还会把多数表决的平票计为通过，这不是本稿主张，保留为同文件的另一个边界观察。

### 见证脚本与实跑
见证脚本只使用 Python 标准库。它不复制上游源码，而是从外部固定提交文件读取字节、校验 SHA-256，再用 AST 提取并执行三段真实逻辑。`convert_to_answer_format.py` 的收集循环在临时目录中看到 5 个文件。`eval_pass_rate.py` 的过滤循环只调度这 5 个题号。最后执行原分母循环。

```text
git clone https://github.com/OpenBMB/ToolBench.git <UPSTREAM_ROOT>
git -C <UPSTREAM_ROOT> checkout d56fdd89faf8c91fa135090b212bb9057ee5cfc2
cd <STAGING_ROOT>/toolbench-missing-answer-denominator
PYTHONDONTWRITEBYTECODE=1 python3 evidence/repro_toolbench_missing_answers.py --upstream <UPSTREAM_ROOT>
```

实跑输出保存在 `evidence/repro-output.txt`。10 个测试题号、5 个回答且全部通过时，脚本打印 `1.000000`，完整分母并把缺失题算失败时为 `0.500000`。脚本还覆盖无匹配文件、无回答、恢复时已存在题号和空标签四个边界，空标签按原代码抛出 `ZeroDivisionError`。三个控制组分别为 1/1、0/1、10/10，原脚本输出与预期一致。运行没有写入 `__pycache__`。

### 反例、替代解释与未做项
- 最小反例是 10 个题号只提供 5 份有效 JSON，且 5 份均判通过。它只改变回答文件是否存在，未改变判定器或工具调用。
- 最强替代解释是官方实验可能始终保证每个测试题都有回答。仓库 README 只要求准备六个子集的预测文件，没有校验每个题号齐全。固定脚本在缺失时的行为仍然确定，但缺失频率和历史成绩影响未知。
- 未调用真实 OpenAI 评判器，未下载受限 reproduction data，未重跑论文表 3 或表 4，也未把局部缺陷外推成模型排名变化。上游 ToolBench Issue #384 已公开描述同一缺失分母风险。本稿不主张首次发现，独立执行固定提交并补充全量、部分量和全错控制。

### 查重、许可与 AI 参与
- 四重查重命令与原样筛选输出见 `evidence/dedup-proof.txt`。本地 cases、submissions、在线 registry 和全部 PR 标题均为零命中。
- 原创代码与文档，包括本 README、Python、TXT、MD 文件，采用 `MITNC-1.0 (No Claude)`。原创数据与结构化元数据 JSON 采用 `CC BY 4.0`，依据 `DATA-LICENSE.md`。第三方论文、仓库代码和数据仅保留固定 HTTPS 链接及 SHA-256，不重新授权。拆分声明见 `evidence/LICENSE.txt` 与 `evidence/sources.json`。
- 选题、PDF 页码和代码核对、AST 脚本、查重和撰稿由 Codex GPT-6.3 Astra 完成，未使用 Claude。没有与 ToolBench 作者的利益关系。

### 读者卡与附件
- `evidence/share-card.txt` 是遮蔽论文名和方法名后的独立分享文案，含对象、条件、发现、影响、替代解释、局限和来源。
- `evidence/interactive-card-record.md` 记录本地 Astro `/contribute/` 三步互动实测与遮蔽名称可读性复核。
- `evidence/repro_toolbench_missing_answers.py` 是标准库见证脚本。
- `evidence/repro-output.txt` 是固定提交实跑输出。
- `evidence/dedup-proof.txt` 是四重查重命令与筛选输出。
- `evidence/http-check.txt` 是论文与固定提交 URL 的 HTTP 200 核验。
- `evidence/LICENSE.txt` 是原创代码文档与原创 JSON 数据的双许可声明。
- `evidence/sources.json` 是来源、位置、版本、哈希和许可元数据。
- `evidence/word-counts.json` 是按 Python `len(body)` 逐段统计的八个 H2 字数记录。
