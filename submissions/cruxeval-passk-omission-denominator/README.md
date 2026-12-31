# 新主张 · CRUXEval（ICML 2024，arXiv:2401.03065v1）

## 一句话标题

CRUXEval-I 榜(bbca8150)按缺项计错复算：前二降6.9与9.4点，榜首会改变

## 一分钟读懂

CRUXEval-I 用 800 道 Python 短题测输入预测，pass@1 近似平均每次答对率。2024 年 4 月 PR #2 同时改了提取和计分：跳过不含 f( 的生成，却按剩余条数做分母。如 bbca8150 榜 gpt-4o+cot 第 8 题生成 3 次：2 次答对，1 次乱码；跳过后 2/3 变 2/2=100%。按缺项计错复算，前二降 6.90 与 9.35 点，榜首会改变。历史 JSON 仅核对存盘值，不表示官方已改榜或说明异常原因。

## 原说法

CRUXEval（2401.03065v1）用断言 pass@1、pass@5 衡量代码预测。官方榜 bbca8150（2024-12-06 版 data.csv）CRUXEval-I pass@1 前三：gpt-4-turbo-2024-04-09+cot 75.7%、gpt-4o+cot 75.6%、gpt-4-0613+cot 75.5%。

## 动手核对

看 utils_general.py 第 13–24 行及 bbca8150 版 gpt-4o+cot 输入记录 sample_8。3 次生成：f('UppEr', 0)、f('UppEr', 0)、'/directKub sim coloured Seniors'。前两条对，第三条乱码且不含 f(。算缺项计错（分母 3）与跳过（分母 2）各是多少？

## 核对结果

实测断言并复算bbca8150版CRUXEval-I JSON：sample_8为2/3=66.7%对2/2=100%。按缺项计错复算800题：gpt-4o+cot（189题缩短）75.56%→66.21%，gpt-4-turbo+cot（217题缩短）75.69%→68.79%，榜首会改变为gpt-4-0613+cot（75.50%）。

## 证据边界

PR #2 同时改了提取（assert→assert f）和计分，原作者称旨在忽略跑偏 CoT；Turbo 跳过项多为含正确值的长推理。历史 JSON 仅能核对存盘值，无法据此认定官方已改榜、原始 API 输出为何异常或历史评分所用精确脚本版本。2024 年 1 月原归档未缩水；未重跑模型，不推断意图。

## 来源定位

https://github.com/facebookresearch/cruxeval/blob/190faf16d175b5847b0af05d937872b1fb395942/evaluation/utils_general.py 第 10–24 行（PR #2 提交 0a800bd4）；CRUXEval-I 榜 https://github.com/crux-eval/crux-eval.github.io/blob/bbca8150320397859dbb3c359fbb6a885b1d9a3f/data.csv（2024-12-06 版）；原论文 https://arxiv.org/abs/2401.03065v1 §3–§4

## 调查记录

### 一、问题定位与代码差异

固定上游仓库 `facebookresearch/cruxeval`（MIT 许可，Copyright (c) 2023 Meta）的 HEAD 提交 `190faf16d175b5847b0af05d937872b1fb395942`，与初始提交 `10d71b4c`（2024-01-03）及 PR #2 提交 `0a800bd45b3d5d81a7567f829f11b9476b1d0d15`（2024-04-17 合并）对比：

- **PR #2 同时修改了提取与计分两处逻辑**：
  1. 在 `inference/tasks/input_prediction.py` 与 `openai/openai_prompt.py` 中，将输入提取分隔符从 `"assert"` 改为 `"assert f"`（避免 CoT 正文含 `assert` 导致误切）。
  2. 在 `evaluation/utils_general.py` 第 10–24 行中，将两处 `execution_results.append(False)` 改为 `pass`，并在循环后补上 `if True not in execution_results: execution_results = [False] * len(gs)`。

与此同时，`evaluation/evaluate_generations.py` 第 29–33 行仍直接计算 `c, n = execution_result.count(True), len(execution_result)`，并调用：

```python
def pass_at_k(n, c, k):
    if n - c < k: return 1.0
    return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))
```

由此产生三项数学与口径后果：

1. **对 `pass@1` 与 `pass@5` 的影响须分开表述**：只要同题其余生成中至少有 1 条答对（`c ≥ 1`），跳过无效/乱码/防作弊生成就会使 `n` 缩小，从而**严格抬高 `pass@1`**；但对 `pass@5` 则是**不降低，仅在原本未满分（即 `n - c ≥ 5`）时才会提高**。例如归档 `wizard-34b_temp0.8_input.json` 的 `sample_373`，10 次对 8 次，跳过 1 条后变为 9 次对 8 次：`pass@1` 由 `80.00%` 升至 `88.89%`，而两边因 `n - c < 5`，`pass@5` **原本就都是 `100.00%`**。
2. **`n < 5` 时程序返回 `1.0` 不是有效的五次抽样估计**：`pass@5` 无偏估计要求有效样本数 `n ≥ 5`。当原始生成仅 3 条（如 2024 年 7 月新上传结果）或缩水导致 `n < 5`（如归档中 `sample_784` `10→2` 与 `sample_390` `10→3`）时，代码保护分支 `if n - c < k: return 1.0` 直接返回 `1.0`，这只是边界回退值，不能等同于有效的五次抽样估计。
3. **跨期口径不可比与单调性悖论**：以合成 `N=10` 输出模式为例，1 对 9 错（格式合法）得 `pass@1=10%`、`pass@5=50%`；若把 9 个错换成照抄 `f(input)`，因 `n` 缩为 `1`，`pass@1` 变为 `100%`、`pass@5` 触发 `n=1<5` 保护分支返回 `1.0`；10 条全照抄则回落 `0%`。且 `n=1` 的模型（如 `claude-3-opus`）在数学上无法触发分母缩小。

### 二、官方线上排行榜按缺项计错复算（`crux-eval/crux-eval.github.io@bbca8150`，2024-12-06 版）

读取官方排行榜仓库 `crux-eval/crux-eval.github.io`（MIT 许可，Copyright (c) 2023 CRUXEval Team）固定提交 `bbca8150320397859dbb3c359fbb6a885b1d9a3f` 的 `data.csv` 与 `evaluation_results/*.json`（完整逐文件结果见 `./evidence/leaderboard_audit.csv` 与 `./evidence/verify_output.txt`）：

#### 2.1 受影响的 2024 年 7 月上传文件（区分“命中过滤条数”与“结果数组实际少计条数”）

| 官方 JSON 文件 | 缩短题数/800 | `c≥1` 桶 `(3→1,1)/(3→2,2)/(3→2,1)` | `c=0` 缩短 | 全库命中过滤条数 | 缩短题内命中条数 | 结果数组实际少计 | 全未命中仍留 1 个 `False` | 存盘 `pass@1` | 缺项计错复算 `pass@1` | 差值（点） |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `gpt-4o+cot_temp0.2_input.json` | 189 | 54 / 98 / 37 | 0 | 335 | 243 | 243 | 0（另有 3 题兜底留 3 个 `False`） | 75.5625% | 66.2083% | -9.3542 |
| `gpt-4-turbo-2024-04-09+cot_temp0.2_input.json` | 217 | 25 / 99 / 33 | 60 | 274 | 274 | 266 | **8** | 75.6875% | 68.7917% | -6.8958 |
| `gpt-4o+cot_temp0.2_output.json` | 4 | 1 / 1 / 2 | 0 | 6 | 5 | 5 | 0 | 76.0000% | 75.8333% | -0.1667 |

说明：在 `gpt-4-turbo-2024-04-09+cot_temp0.2_input.json` 的 217 个缩短题中，共匹配到 **274** 条不含 `f(` 的字符串，但 `raw_scored_generations` 数组相比原长度总共少计 **266** 项——相差的 8 项源于有 **8 题**的 3 条生成均不含 `f(`，却各自仍保留了 1 个 `[False]`。该现象以及另外 52 道 `c=0` 缩短题说明当时评分脚本可能不同于最终版 `main`（例如是否使用过早期草稿版），但仅凭历史 JSON **无法确认当时实际运行的精确代码版本**，故只列为待证解释。

精确解析恒等式核对（单题从 `n=3` 缩至 `(n', c)` 的增量为 `c/n' - c/3`）：

- `gpt-4o+cot_temp0.2_input.json`：`(54 × 2/3 + 98 × 1/3 + 37 × 1/6) / 800 = 74.8333… / 800 = +9.354167` 个百分点。
- `gpt-4-turbo-2024-04-09+cot_temp0.2_input.json`：`(25 × 2/3 + 99 × 1/3 + 33 × 1/6) / 800 = 55.1666… / 800 = +6.895833` 个百分点。

其余 9 份 2024 年 7 月上传文件（`gpt-4o` 无 CoT 双任务、`gpt-4-turbo-2024-04-09` 无 CoT 双任务、`gpt-4-turbo-2024-04-09+cot` 输出任务、`claude-3-opus-20240229` 四份 `n=1` 文件）经核查缩短题数均为 `0`。

#### 2.2 CRUXEval-I `pass@1` 前 7 名对比（存盘值 vs 按缺项计错复算）

| 模型（`data.csv` 标签） | 采样数 `n` | `bbca8150` `data.csv` | 原排名 | 缺项计错复算 `pass@1` | 复算后排名 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `gpt-4-0613+cot` | 10 | 75.5% | #3 | 75.5000% | **#1** |
| `claude-3-opus+cot (n=1)` | 1 | 73.4% | #4 | 73.3750% | **#2** |
| `gpt-4-0613` | 10 | 69.8% | #5 | 69.8125% | **#3** |
| `gpt-4-turbo-2024-04-09+cot (n=3)` | 3 | 75.7% | #1 | 68.7917% | **#4** |
| `gpt-4-turbo-2024-04-09 (n=3)` | 3 | 68.5% | #6 | 68.5000% | **#5** |
| `gpt-4o+cot (n=3)` | 3 | 75.6% | #2 | 66.2083% | **#6** |
| `gpt-4o (n=3)` | 3 | 65.1% | #7 | 65.1250% | **#7** |

反事实对照：即便把早期按固定分母存盘的 `gpt-4-0613+cot_temp0.2_input.json` 也按当前 PR #2 过滤规则重算，仅 11/800 题缩短，得分为 `75.6191%`，仍高于 `gpt-4o+cot` 的 `75.5625%`。

### 三、代表性样本在线实测与跳过内容分类

运行 `verify_cruxeval_denominator.py --fetch` 直接从固定提交拉取数据并执行 `exec(f"{code}\nassert {output} == {g}", {})`：

1. **`gpt-4o+cot_temp0.2_input` · `sample_8`（异常/乱码）**：3 次生成依次为 `f('UppEr', 0)`、`f('UppEr', 0)`、`'/directKub sim coloured Seniors'`。实测 `[True, True, False]`（`66.67%`）对存盘 `[True, True]`（`100.00%`）。
2. **`gpt-4o+cot_temp0.2_input` · `sample_18`（含特殊标记的乱码）**：第 2 条以 `f(` 开头但后续损坏未跳过（`False`），第 3 条不含 `f(` 被跳过。实测 `[True, False, False]`（`33.33%`）对存盘 `[True, False]`（`50.00%`）。
3. **`gpt-4-turbo-2024-04-09+cot_temp0.2_input` · `sample_0` 与 `sample_14`（反向对照：未格式化但推理正确）**：各有一条长段英文推理未写进 `f(...)`，但正文写出了正确值，另外 2 条 `f(...)` 均答对。
4. **`gpt-4-0613+cot_temp0.2_output` · `sample_784`（输出模式实测悖论）**：原代码调用未绑定方法 `dict.popitem(dict_)` 返回 `('read', 'Is')`。10 次生成 9 错 1 对，其中 8 次错误解释恰好含有 `f('read', 'Is')`。用 PR #2 规则重评只剩 `[False, True]`（`n=2, c=1`），`pass@1` 从 `10.00%` 升至 `50.00%`；`pass@5` 从有效估计 `50.00%`（`n=10`）变成保护分支返回的 `100.00%`（`n=2<5`，非有效五次抽样估计）。

缩短题内命中过滤的字符串分类（与 2.1 表“缩短题内命中条数”一致）：

- `gpt-4o+cot_temp0.2_input.json`（缩短题内命中 243 条 / 实际少计 243 项）：`other_short` 160、`empty` 53、`long_prose_or_cot` 29、`markdown_fence` 1。
- `gpt-4-turbo-2024-04-09+cot_temp0.2_input.json`（缩短题内命中 274 条 / 实际少计 266 项）：`long_prose_or_cot` 221、`other_short` 53。

### 四、124 份早期归档结果（99,200 条）在 PR #2 规则下的重算统计

扫描 `facebookresearch/cruxeval@190faf16` 的 `samples/evaluation_results.zip` 全部 124 份 JSON（共 `99,200` 个「文件 × 题目」条目）：

- 原归档本身 `stored_shrunk_files = 0`（均为固定分母），因此 **2024 年 1 月原论文归档结果未受分母缩小影响**。
- 用存盘布尔值按 PR #2 过滤规则重算，共 **29/124 份文件、571 条**分母缩小：
  - **`pass@1`**：`571/571` 条严格提高。
  - **`pass@5`**：**`202/571` 条原本就满分（`100.00%`，保持不变）**；`369/571` 条严格提高。典型反例：`wizard-34b_temp0.8_input.json` `sample_373`（`n: 10→9, c=8`，`pass@1` `80.00%→88.89%`，两边 `pass@5` 均为 `100.00%`）。
  - **`n < 5` 边界触发**：`2/571` 条（`gpt-4-0613+cot_temp0.2_output.json` `sample_784` `10→2, c=1`；`phi-1_temp0.8_output.json` `sample_390` `10→3, c=1`），其 PR #2 后 `pass@5` 返回的 `1.0` 属于 `n < 5` 保护分支值，非有效五次抽样估计。
- `pass@1` 增幅最大的 3 份归档文件：`gpt-3.5-turbo-0613+cot_temp0.8_input.json`（176 题，`44.30%→45.71%`，`+1.41` 点；`pass@5` `74.91%→75.49%`）、`codellama-7b+cot_temp0.8_input.json`（108 题，`30.05%→30.69%`，`+0.64` 点）、`gpt-3.5-turbo-0613+cot_temp0.2_input.json`（49 题，`50.31%→50.85%`，`+0.53` 点）。

### 五、反证检查、证据边界与未做项

- **PR #2 双重改动与原意**：PR #2 同时改了提取（`assert`→`assert f`）和计分（`append(False)`→`pass`），其说明明确称旨在忽略未按格式输出的跑偏 CoT 而非判错。`gpt-4-turbo+cot` 缩短题内的长文本确有推理正确的情况，因此缺项计错的 `68.79%` 更严格惩罚了未遵守输出格式，不等同于人工抽取答案后的能力上限。
- **历史 JSON 的结论边界**：历史 JSON 文件只能核对已经存盘的生成字符串与布尔数组。仅凭这些文件，**不能认定**官方已修改榜单、**不能确定** `gpt-4o+cot` 原始 API 输出为何出现乱码或特殊标记，也**不能确定**历史每份 JSON 实际运行时的精确评分脚本版本（例如 `gpt-4-turbo+cot` 中 8 题全未命中却各留 1 个 `False`，只作为“可能使用过不同于 HEAD 的脚本版本”的待证线索）。
- **已排除的干扰与未做项**：查重时 `stlin256/paper-broadside` 无重复案件或 PR；`facebookresearch/cruxeval` 公开 Issue/PR 中无分母缩小报告。未重跑模型推理，未核查无 JSON 的 `semcoder` 成绩，未逐条人工抽取 `gpt-4-turbo+cot` 全部 274 条长文本答案；不推断研究者主观意图。
- **结案/更新条件**：若上游恢复固定分母（或改用严格提取+固定分母重算全部榜单）并发布新版本，或公开历史评分环境日志与原始 API 响应记录，应据此更新本条目。

### 六、附件清单、来源与上游许可说明

| 附件（相对路径） | 来源 | 用途 | 许可与公开范围 |
| --- | --- | --- | --- |
| [`./evidence/verify_cruxeval_denominator.py`](./evidence/verify_cruxeval_denominator.py) | 原创 Python 3 脚本（离线模式仅含自写合成样例，无逐字内嵌上游代码或模型输出） | 默认离线演示 `n=3`、10→9 `pass@5` 反例、10→2 `n<5` 保护分支及 CSV 校验；`--fetch` 从固定提交实时复现全部审计；`--fetch --write-csv` 重生成 CSV | 原创代码拟按 `MITNC-1.0（No Claude）` 贡献 |
| [`./evidence/leaderboard_audit.csv`](./evidence/leaderboard_audit.csv) | 由上述脚本 `--fetch --write-csv` 自 `crux-eval/crux-eval.github.io@bbca8150` 导出 | 14 份 JSON（12 份 2024 年 7 月上传 + 2 份 GPT-4-0613 基线）的缩短题数、命中过滤条数、实际少计条数、分桶计数与分数差 | 原创汇总表拟按 `CC BY 4.0` 贡献 |
| [`./evidence/verify_output.txt`](./evidence/verify_output.txt) | 上述脚本 `--fetch` 的完整标准输出 | 固化本次全部实测数字，便于快速人工复核 | 原创日志拟按 `MITNC-1.0（No Claude）` 贡献；无本机路径或隐私信息 |

**上游版权与许可声明**（本稿引用公开链接，`--fetch` 运行时按固定提交获取）：
- `facebookresearch/cruxeval`（`190faf16d175b5847b0af05d937872b1fb395942`）：MIT License，`Copyright (c) 2023 Meta`。
- `crux-eval/crux-eval.github.io`（`bbca8150320397859dbb3c359fbb6a885b1d9a3f`）：MIT License，`Copyright (c) 2023 CRUXEval Team`。

复核命令（标准库即可运行，安装 numpy 时自动校验公式精度）：

```bash
python submissions/cruxeval-passk-omission-denominator/evidence/verify_cruxeval_denominator.py
python submissions/cruxeval-passk-omission-denominator/evidence/verify_cruxeval_denominator.py --fetch
```

### 七、AI 参与披露、利益关系与互动预览记录

- **AI 工具披露**：本调查及本轮按审核意见（PR #292）的修订使用 Google Antigravity（Gemini 模型）辅助完成代码核对、复算脚本编写与运行、稿件修订及在线投稿页预览校验。无第三方人类独立复核；无已知利益冲突。
- **授权声明**：同意按 `MITNC-1.0（No Claude）` 授权原创代码与文档，按 `CC BY 4.0` 授权原创结构化汇总数据。
- **操作者确认**：操作者 `@miaojinQWQ` 已核对修订版正文、全部附件（`verify_cruxeval_denominator.py`、`leaderboard_audit.csv`、`verify_output.txt`）、在线投稿页五步切换实测记录与独立分享卡文案，并明确同意公开推送。
