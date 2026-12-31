# 新主张 · Video-ChatGPT 评分协议与小数截断

## 一句话标题
Video-ChatGPT 评分示例给出 4.8，公开汇总却把它截成 4

## 一分钟读懂
论文用 GPT-3.5 给视频回答的五个能力维度打 1–5 分。公开脚本要求返回 Python 字典，却把示例写成语法错误的 `{''score': 4.8}`；即使返回合法 `{'score': 4.8}`，汇总仍执行 `int(4.8)=4`。我用标准库跑固定上游主流程，两条 4.8 记录输出平均 4.0，按返回值普通平均应为 4.8。这里只证明固定输入下协议不一致，不能据此改写论文表格或排名。

## 原说法
论文 §5.2 说明用 GPT-3.5 评估视频生成能力，按正确性、细节、上下文、时间和一致性给 1–5 的相对分数。Table 1 报告五项分数；本核查只追踪其中的正确性脚本。

## 动手核对
在投稿目录运行 `python3 evidence/verify_score_contract.py --upstream <UPSTREAM_ROOT>`。脚本先验 SHA-256，再用 `ast.literal_eval` 测 `{''score': 4.8}` 与 `{'score': 4.8}`，并直跑原 `main` 汇总两条 `4.8` 记录。

## 核对结果
合法 4.8 能被保存，但汇总的 `int(score_match)` 变成 4。两条记录的原值平均 4.8，上游输出 4.0。提示示例本身触发 `SyntaxError`，整数 4 的正常对照仍输出 4。

## 证据边界
这证明固定输入下的协议与实现不一致。论文没有公开每条 GPT-3.5 原始评分，无法知道表 1 实际输出是否含小数或示例字面串，也不能据此声称五项分数、总分或排名必然变化。需作者提供原始评审 JSON 和实际提示版本。

## 来源定位
论文 PDF https://arxiv.org/pdf/2306.05424v2 v2，§5.2，PDF 第 7–8 页，Table 1。代码 https://github.com/mbzuai-oryx/Video-ChatGPT/blob/8d54ebfcb049cba80fb32875291868cb62ea5dba/quantitative_evaluation/evaluate_benchmark_1_correctness.py#L55-L64 与 #L171-L181，固定提交 8d54ebf。运行脚本和原样输出见 `evidence/verify_score_contract.py`、`evidence/verify-output.txt`。

## 调查记录
### 固定材料
- 论文为 *Video-ChatGPT: Towards Detailed Video Understanding via Large Vision and Language Models*，arXiv:2306.05424v2。PDF SHA-256 为 `832b2bac2d6a0269e38e0812d384ec67728ea799a4bb164097a4b1f3a3fe7061`。访问日期为 2026-12-31 UTC。
- 代码仓库固定提交为 `8d54ebfcb049cba80fb32875291868cb62ea5dba`。见证目标文件 SHA-256 为 `374052c9c375a1fd158ca101491744cbb4622bdd5855b17809e25333f18a6008`。代码页面、论文页面和 PDF 均以 HTTP 200 核对。
- 论文 §5.2（PDF 第 7–8 页）把 GPT-3.5 评分描述为五个维度的 1–5 分，Table 1 列出五项能力分数。本核查只追踪正确性这一列。

### 可复核路径
运行目录可为任意位置，命令参数统一使用占位符：

```text
python3 evidence/verify_score_contract.py --upstream <UPSTREAM_ROOT>
```

脚本先读取 `<UPSTREAM_ROOT>/quantitative_evaluation/evaluate_benchmark_1_correctness.py` 并校验 SHA-256，再用 AST 提取真实的 `int(score_match)` 表达式。随后用 `runpy` 执行同一上游 `main`，以标准库构造离线的 OpenAI 返回值和串行 Pool，不调用网络、不安装依赖、不复制上游源码。

### 最小对照与实测
| 输入 | 上游行为 | 对照含义 |
| --- | --- | --- |
| `{'score': 4}` | 保存并输出 4 | 整数正常路径 |
| `{'score': 4.8}` | 保存后 `int(4.8)` 为 4 | 合法小数被截断 |
| 两条 `4.8` | 上游平均输出 4.0 | 返回值普通平均为 4.8 |
| `{''score': 4.8}` | `ast.literal_eval` 抛 `SyntaxError` | 提示示例不是合法 Python 字典 |

原样输出保存在 `evidence/verify-output.txt`。该输出同时覆盖整数对照、小数反例、两条记录的汇总路径和提示示例的解析失败。没有执行真实 GPT 请求，也没有把合成输入当作论文原始记录。

### 反向核查与替代解释
最强替代解释是评审模型始终遵守“INTEGER”要求，只输出整数，且实际提示版本不是仓库中的这一版。若确实如此，`int()` 不会改变分数，问题只保留为提示示例的语法错误。论文未公开逐条评审结果，当前证据不能区分这两种历史情形，也不能推出 Table 1 的数值已被改变。

### 查重、许可与 AI 参与
四重查重原样命令与输出见 `evidence/dedup-proof.txt`。本地 cases、submissions、在线 registry 和全部 450 个 PR 列表均未命中该论文、代码仓库或 arXiv 编号。原创代码和文档（本 README、见证脚本、文本附件）采用 MITNC-1.0 (No Claude)。原创结构化元数据 `sources.json`、`word-counts.json` 采用 CC BY 4.0，依据 `DATA-LICENSE.md`。第三方论文、代码和数据仅保留固定 HTTPS 链接与 SHA-256，不重新授权。调查、复算和写作由 Codex GPT-6.3 Astra 完成，未使用 Claude，无作者或仓库利益关系。

### 附件清单
- `evidence/verify_score_contract.py`：标准库见证脚本，读取外部固定提交并执行真实评分路径。
- `evidence/verify-output.txt`：上述命令的原样输出。
- `evidence/dedup-proof.txt`：四重查重命令、输出和状态码。
- `evidence/sources.json`：版本、页码、固定链接、哈希和许可分层。
- `evidence/source-http-status.txt`：论文与固定代码链接的 HTTP 200 核对。
- `evidence/word-counts.json`：八段字符数与上限校验。
- `evidence/LICENSE.txt`：原创代码文档、原创数据元数据和第三方材料的双许可声明。
- `evidence/share-card.txt`：遮蔽论文名和方法名后的独立证据卡文案。
- `evidence/interactive-card-record.md`：本地 Astro `/contribute/` 三步互动实测与遮蔽名称可读性复核记录。
