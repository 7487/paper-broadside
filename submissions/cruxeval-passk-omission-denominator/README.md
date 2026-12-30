# 新主张 · CRUXEval（ICML 2024，arXiv:2401.03065v1）

## 一句话标题

CRUXEval 跳过乱码与无效生成缩水分母，官方榜前二虚高 6.9 与 9.4 百分点且榜首易主

## 一分钟读懂

CRUXEval 用 800 道 Python 短题测模型推理代码的能力，pass@1 近似平均每次答对率。2024 年 4 月 PR #2 后，评分代码跳过不含 f( 的输入预测或含 f(输入) 的输出预测，却按剩余条数做分母。例如官方记录中 gpt-4o+cot 第 8 题生成 3 次：2 次答对，1 次乱码；跳过乱码后 2/3 变成 2/2=100%。复算官方榜 JSON 后，前二名虚高 6.90 与 9.35 百分点，榜首易主。2024 年 1 月论文归档未受影响。

## 原说法

CRUXEval 论文（2401.03065v1）用可执行断言的 pass@1、pass@5 衡量代码预测。官方榜 data.csv 的 CRUXEval-I pass@1 前三为：gpt-4-turbo-2024-04-09+cot 75.7%、gpt-4o+cot 75.6%、gpt-4-0613+cot 75.5%。

## 动手核对

看官方 utils_general.py 第 13–24 行及 gpt-4o+cot 输入记录 sample_8。该题 3 次生成为：f('UppEr', 0)、f('UppEr', 0)、'/directKub sim coloured Seniors'。前两条答对，第三条是乱码且不含 f(。请算分母取 3 与跳过取 2 各自是多少？

## 核对结果

实测执行并复算官方JSON：sample_8固定分母2/3=66.7%，缩水后2/2=100%。gpt-4o+cot 189题缩水，pass@1虚高9.35点（66.21%→75.56%）；gpt-4-turbo+cot 217题缩水，虚高6.90点（68.79%→75.69%）。固定分母gpt-4-0613+cot 75.50%居首。

## 证据边界

PR #2 原作者明确说明旨在忽略未按格式输出的跑偏思维链（CoT），而非判错；gpt-4-turbo+cot 被跳过的条目多为长文本推理，其中部分在正文里写出了正确值。但同一机制在 gpt-4o+cot 中也跳过了大量乱码和空串，并与早期固定分母结果及 n=1（无法缩水）的 claude-3-opus 同榜比较。未重跑模型推理，亦不推断作者主观意图。

## 来源定位

https://github.com/facebookresearch/cruxeval/blob/190faf16d175b5847b0af05d937872b1fb395942/evaluation/utils_general.py 第 10–24 行（PR #2 提交 0a800bd4）；官方榜 https://github.com/crux-eval/crux-eval.github.io/blob/bbca8150320397859dbb3c359fbb6a885b1d9a3f/data.csv 及 evaluation_results/；原论文 https://arxiv.org/abs/2401.03065v1 §3–§4

## 调查记录

### 一、问题定位与代码差异

固定上游代码仓库 `facebookresearch/cruxeval`（MIT 许可）的当前 HEAD 提交 `190faf16d175b5847b0af05d937872b1fb395942`，与初始提交 `10d71b4c`（2024-01-03）及 PR #2 提交 `0a800bd45b3d5d81a7567f829f11b9476b1d0d15`（2024-04-17 合并）对比 `evaluation/utils_general.py` 第 10–24 行：

- **合并前（`10d71b4c`）**：遇到输入模式缺少 `f(` 或输出模式包含 `f({i})` 时执行 `execution_results.append(False)`，保持每题结果长度 `n = len(gs)` 不变。
- **合并后（`0a800bd4` 至今）**：两处均改为 `pass`，并在循环后补上 `if True not in execution_results: execution_results = [False] * len(gs)`。

与此同时，`evaluation/evaluate_generations.py` 第 29–33 行仍直接计算 `c, n = execution_result.count(True), len(execution_result)`，并调用：

```python
def pass_at_k(n, c, k):
    if n - c < k: return 1.0
    return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))
```

由此产生三项直接后果：

1. **分母随“被跳过条数”单调收缩**：只要同题其余生成里至少有 1 条答对，跳过任何 1 条无效/乱码/防作弊生成都会把 `n` 变小，严格抬高 `pass@1` 与 `pass@5`。
2. **单调性悖论与 `pass@5` 断崖**：若 10 次生成里有 1 次答对、9 次为错误但格式合法的答案，`pass@1=10%`、`pass@5=50%`；若把这 9 次错误换成空串或直接照抄 `f(input)`，因 `n` 缩到 `1` 且 `n - c = 0 < 5`，`pass@1` 与 `pass@5` 均变为 `100%`；若 10 次全被跳过，则触发兜底回落为 `0%`。
3. **跨期口径不可比**：PR #2 前归档的结果固定 `n=10`，PR #2 后上传的部分结果按缩水分母计分，而 `n=1` 的模型在数学上不可能触发缩水。

### 二、官方线上排行榜实测复算（`crux-eval/crux-eval.github.io@bbca8150`）

读取官方排行榜仓库 `crux-eval/crux-eval.github.io` 固定提交 `bbca8150320397859dbb3c359fbb6a885b1d9a3f` 下的 `data.csv` 与 `evaluation_results/*.json`（详见 `./evidence/leaderboard_audit.csv` 与 `./evidence/verify_output.txt`）：

#### 2.1 受影响最显著的 2024 年 7 月新上榜文件（`n_gen=3`）

| 官方 JSON 文件 | 缩水题数/800 | `c≥1` 桶 `(3→1,1) / (3→2,2) / (3→2,1)` | `c=0` 缩水 | 榜上 `pass@1` | 固定分母 `pass@1` | 虚高幅度（百分点） |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| `gpt-4o+cot_temp0.2_input.json` | 189 | 54 / 98 / 37 | 0 | 75.5625% | 66.2083% | +9.3542 |
| `gpt-4-turbo-2024-04-09+cot_temp0.2_input.json` | 217 | 25 / 99 / 33 | 60 | 75.6875% | 68.7917% | +6.8958 |
| `gpt-4o+cot_temp0.2_output.json` | 4 | 1 / 1 / 2 | 0 | 76.0000% | 75.8333% | +0.1667 |

注：`gpt-4-turbo-2024-04-09+cot_temp0.2_input.json` 含 60 道 `c=0` 却被缩短的记录，说明生成该文件时使用的脚本可能处于 PR #2 最终兜底逻辑之前的草稿状态（因 `c=0` 时 `pass@1` 仍为 0，这 60 题不贡献涨分）。

精确解析恒等式核对（每次从 `n=3` 缩至目标 `(n', c)` 的单题虚高为 `c/n' - c/3`）：

- `gpt-4o+cot_temp0.2_input.json`：`(54 × 2/3 + 98 × 1/3 + 37 × 1/6) / 800 = 74.8333… / 800 = +9.354167` 个百分点。
- `gpt-4-turbo-2024-04-09+cot_temp0.2_input.json`：`(25 × 2/3 + 99 × 1/3 + 33 × 1/6) / 800 = 55.1666… / 800 = +6.895833` 个百分点。

其余 9 份 2024 年 7 月上传的文件（`gpt-4o` 无 CoT 双任务、`gpt-4-turbo-2024-04-09` 无 CoT 双任务、`gpt-4-turbo-2024-04-09+cot` 输出任务、`claude-3-opus-20240229` 四份 `n=1` 文件）经核查缩水题数均为 `0`。

#### 2.2 CRUXEval-I `pass@1` 官方榜前 7 名重排对比

| 模型（`data.csv` 标签） | 采样数 `n` | 原榜 `data.csv` | 原排名 | 固定分母 `pass@1` | 固定分母排名 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `gpt-4-0613+cot` | 10 | 75.5% | #3 | 75.5000% | **#1** |
| `claude-3-opus+cot (n=1)` | 1 | 73.4% | #4 | 73.3750% | **#2** |
| `gpt-4-0613` | 10 | 69.8% | #5 | 69.8125% | **#3** |
| `gpt-4-turbo-2024-04-09+cot (n=3)` | 3 | 75.7% | #1 | 68.7917% | **#4** |
| `gpt-4-turbo-2024-04-09 (n=3)` | 3 | 68.5% | #6 | 68.5000% | **#5** |
| `gpt-4o+cot (n=3)` | 3 | 75.6% | #2 | 66.2083% | **#6** |
| `gpt-4o (n=3)` | 3 | 65.1% | #7 | 65.1250% | **#7** |

反事实对照：即便把早期按固定分母归档的 `gpt-4-0613+cot_temp0.2_input.json` 也统一按 PR #2 规则重评，仅 11/800 题缩水，得分为 `75.6191%`，仍高于 `gpt-4o+cot` 的 `75.5625%`。

### 三、代表性真实样本实测与跳过内容分类

在本地 Python 3 环境下直接执行 `exec(f"{code}\nassert {output} == {g}", {})`（完整逐字样例见 `./evidence/verify_cruxeval_denominator.py`），结果如下：

1. **`gpt-4o+cot_temp0.2_input` · `sample_8`（明显乱码）**：3 次生成为 `f('UppEr', 0)`、`f('UppEr', 0)`、`'/directKub sim coloured Seniors'`。实测全部 3 条为 `[True, True, False]`，固定分母 `pass@1 = 66.67%`；PR #2 存盘结果 `[True, True]`，分母缩为 2，`pass@1 = 100.00%`。
2. **`gpt-4o+cot_temp0.2_input` · `sample_18`（乱码含特殊标记）**：第 2 条以 `f(` 开头但后续损坏未跳过（`False`），第 3 条为 `'<|image_sentinel|>…) shark MASK…'` 被跳过。实测 `[True, False, False]`（`33.33%`）对比存盘 `[True, False]`（`50.00%`）。
3. **`gpt-4-turbo-2024-04-09+cot_temp0.2_input` · `sample_0` 与 `sample_14`（反向对照：未格式化但推理正确）**：两题各有一条未写 `f(...)` 的长段英文推理，但正文里确实给出了合法答案 `[1, 1, 1, 1, 3, 3]` 与 `'OOP'`，而另外 2 条 `f(...)` 均答对。
4. **`gpt-4-0613+cot_temp0.2_output` · `sample_784`（输出模式实测悖论）**：原代码调用未绑定方法 `dict.popitem(dict_)` 返回 `('read', 'Is')`。10 次生成中有 9 次实质答错（误判会抛 `TypeError`），仅 1 次输出 `('read', 'Is')`。但其中 8 次错误解释里恰好出现了 `f('read', 'Is')`。若用当前 `main` 分支重评，会跳过这 8 次实质错误，仅剩 `[False, True]`（`n=2, c=1`），`pass@1` 从 `10.00%` 升至 `50.00%`，`pass@5` 因 `n - c = 1 < 5` 直接升至 `100.00%`。

对两份受影响最大的官方输入预测文件统计被跳过字符串类型：

- `gpt-4o+cot_temp0.2_input.json`（共跳过 243 条生成）：`other_short` 160、`empty` 53、`long_prose_or_cot` 29、`markdown_fence` 1（其中包含大量乱码片段与空串）。
- `gpt-4-turbo-2024-04-09+cot_temp0.2_input.json`（共跳过 274 条生成）：`long_prose_or_cot` 221、`other_short` 53（以未按模板输出 `f(...)` 的长段推理为主）。

### 四、124 份早期归档结果在当前 `main` 下的潜在影响

扫描 `facebookresearch/cruxeval@190faf16` 的 `samples/evaluation_results.zip` 全部 124 份 JSON：

- 原归档本身 `stored_shrunk_files = 0`（全部按 PR #2 合并前的固定分母计分），因此 **2024 年 1 月 arXiv 原论文中的表格未受本问题影响**。
- 若使用当前 `main` 分支（含 PR #2）重新评测这 124 份官方原始生成，则有 **29/124 份文件、571 个（文件 × 题目）对**出现分母缩水；其中 **70 对**的 `pass@1` 被直接抬到 `100%`，**2 对**（`sample_784` 与 `phi-1_temp0.8_output` 的 `sample_390`）因 `n` 缩水至 `< 5` 导致 `pass@5` 直接跳到 `100%`。
- 涨幅最大的归档文件为：`gpt-3.5-turbo-0613+cot_temp0.8_input.json`（176/800 题缩水，`pass@1` `44.30% → 45.71%`，`+1.41` pp；`pass@5` `74.91% → 75.49%`，`+0.58` pp）、`codellama-7b+cot_temp0.8_input.json`（108 题，`pass@1` `+0.64` pp）、`gpt-3.5-turbo-0613+cot_temp0.2_input.json`（49 题，`pass@1` `+0.53` pp）。

### 五、反证检查、证据边界与未做项

- **最强替代解释与反证**：PR #2 说明明确写道「若模型未输出正确格式（如跑偏的 CoT 没有答案），忽略该条而非判错」。如第三节第 3 点所示，`gpt-4-turbo-2024-04-09+cot` 被跳过的不少长文本确实包含了正确推理结果，因此固定分母 `68.79%` 更严格地惩罚了“未遵守输出格式”，并不必然等于在人工提取答案后的“真实推理能力上限”。同时，对 `gpt-4o+cot` 而言，其被跳过项中夹杂大量乱码与空串，而目前没有证据表明这些乱码是评测提取脚本误切导致的（例如 `sample_8` 原始输出即为 `'/directKub sim coloured Seniors'`，但仍需检查当时 API 调用日志才能最终分辨乱码来源是模型采样还是后端异常）。
- **已排除的干扰**：查重显示 `stlin256/paper-broadside` 登记库与开放 PR 中无 `cruxeval` 或 `2401.03065` 记录；`facebookresearch/cruxeval` 的全部 8 条 Issue/PR 中亦无关于 PR #2 分母缩水的报告。
- **未做项**：未重新调用任何 LLM API 复跑推理；未核查 `crux-eval.github.io` 仓库中未提供原始 JSON 的 `semcoder` 成绩；未对 `gpt-4-turbo+cot` 全部 274 条被跳过长文本逐一人工抽取答案重判；本报告不推断任何研究者的主观意图或学术不端。
- **什么条件会更新本结论**：若维护者将 `evaluation/utils_general.py` 恢复固定分母（或改用严格提取+固定分母重算全部榜单），并重新发布统一口径的 `evaluation_results` 与 `data.csv`，或提供当时 API 故障重跑数据，应据此更新本记录（历史提交 `190faf16` 与 `bbca8150` 的行为仍保留为版本差异）。

### 六、附件清单、来源与许可说明

| 附件（相对路径） | 来源 | 用途 | 许可与公开范围 |
| --- | --- | --- | --- |
| [`./evidence/verify_cruxeval_denominator.py`](./evidence/verify_cruxeval_denominator.py) | 原创 Python 3 脚本（内嵌 5 条摘自上游公开数据集与 JSON 的最小逐字样例） | 默认离线执行真实 Python 断言与 CSV 算术校验；`--fetch` 从固定提交复现全量审计；`--fetch --write-csv` 重生成 CSV | 原创代码拟按 `MITNC-1.0（No Claude）` 贡献；上游引用数据归属 `MIT License` |
| [`./evidence/leaderboard_audit.csv`](./evidence/leaderboard_audit.csv) | 由上述脚本 `--fetch --write-csv` 自 `crux-eval/crux-eval.github.io@bbca8150` 导出 | 记录 12 份 2024 年 7 月新结果与 2 份 GPT-4-0613 基线的缩水题数、分桶计数与分数差 | 原创汇总表拟按 `CC BY 4.0` 贡献；上游来源 `crux-eval.github.io` |
| [`./evidence/verify_output.txt`](./evidence/verify_output.txt) | 上述脚本 `--fetch --write-csv` 的标准输出 | 固化本次核查的全部实测数字与归档扫描结果，便于快速人工复核 | 原创日志拟按 `MITNC-1.0（No Claude）` 贡献；无本机路径或隐私信息 |

复核命令（无需额外依赖，安装 numpy 时会自动比对数值精度）：

```bash
python submissions/cruxeval-passk-omission-denominator/evidence/verify_cruxeval_denominator.py
python submissions/cruxeval-passk-omission-denominator/evidence/verify_cruxeval_denominator.py --fetch
```

### 七、AI 参与披露、查重记录与利益关系声明

- **AI 工具披露**：本调查使用 Google Antigravity（Gemini 模型）辅助完成仓库筛选、查重、上游代码对比、`verify_cruxeval_denominator.py` 编写与运行、线上 JSON 批量复算及八段式初稿撰写。提交前操作者 @miaojinQWQ 已审阅正文、附件与按 Evidence.jsx 生成的证据卡文案并明确同意公开；本次核查不含第三方人类独立复核。
- **利益关系声明**：无已知利益冲突。
- **授权声明**：同意按 `MITNC-1.0（No Claude）` 授权原创代码与文档，按 `CC BY 4.0` 授权原创结构化汇总数据。
