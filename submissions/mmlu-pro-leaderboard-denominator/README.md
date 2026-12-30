# MMLU-Pro 官方排行榜：部分条目的总分与单科分按“已答题目数”计分，与全测试集分母相差最高 8.89 个百分点

核查对象：[MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark](https://arxiv.org/abs/2406.01574)（Wang et al.，NeurIPS 2024 Datasets and Benchmarks；本文核对 [arXiv:2406.01574v6](https://arxiv.org/pdf/2406.01574v6)，2024-11-06，[LaTeX 源码](https://arxiv.org/e-print/2406.01574v6)）的**官方评测代码与官方排行榜**（[HuggingFace Space: TIGER-Lab/MMLU-Pro](https://huggingface.co/spaces/TIGER-Lab/MMLU-Pro)）。

**可证伪的核心主张**：官方排行榜数据表 `results.csv` 中，至少有 4 个条目的 `Overall` 和全部 14 个学科分数，严格等于官方 GitHub 仓库公开结果归档里**实际出现的题目**的 `corr / n_answered`（60/60 个数值在四位小数精度上全部精确吻合），而不是对应测试集全量题目数的 `corr / N_benchmark`。排行榜页面与 CSV 均未披露这些条目的分母不是全量题数，并将它们与其他在完整测试集上计分的条目放在同一列排序比较。其中最突出的 `DeepSeek-Coder-V2-Instruct`（`Model Size(B)=236`，`Data Source=TIGER-Lab`）归档仅包含 **10,351 / 12,032** 道测试题（化学 **344 / 1,132**，工程 **143 / 969**）；按全量分母（未计入题目计为错误）复算，其总分是 **54.74%（`0.5474`）** 而非排行榜上的 **63.63%（`0.6363`）**，按排行榜 `Overall` 列排序的名次从 **第 128 位降至第 160 位**（共 262 行）。若作者公布这些条目基于完整 12,032 题日志算出的官方分数及对应完整归档，或者说明排行榜某处已明确披露各行有效题数分母，我将据此修正判断。

---

## 1. 涉及材料与精确位置

| 材料 | 固定版本 / 永久链接 | 本文核对的精确位置 |
| --- | --- | --- |
| 论文（v6） | [arXiv:2406.01574v6 PDF](https://arxiv.org/pdf/2406.01574v6) | p.5 §4.1（5-shot CoT 与 Answer Extraction：抽取失败时“a random option from the answer choices is selected”，即未抽取出答案也保留在测试集中给随机猜测机会，而不是从分母剔除）；p.6 Table 1（`Overall` 列为各模型准确率）；p.14 学科来源分布表（`\label{subjects_src_distribution_table}`，给出 14 个学科的精确题目数，总计 **12,032**） |
| 排行榜 Space 前端读取逻辑 | Space commit [`1e6c0f07d4abba78d3c413c834bc7af1bd415772`](https://huggingface.co/spaces/TIGER-Lab/MMLU-Pro/tree/1e6c0f07d4abba78d3c413c834bc7af1bd415772) | [`app.py` L1, L37, L107-L113](https://huggingface.co/spaces/TIGER-Lab/MMLU-Pro/blob/1e6c0f07d4abba78d3c413c834bc7af1bd415772/app.py#L1-L113)（`from utils import *` 并调用 `get_df()`；共 3 个标签页）；[`utils.py` L27](https://huggingface.co/spaces/TIGER-Lab/MMLU-Pro/blob/1e6c0f07d4abba78d3c413c834bc7af1bd415772/utils.py#L27)（`CSV_DIR` 指向 `mmlu_pro_leaderboard_submission/results.csv`），[`L101-L107` `get_df`](https://huggingface.co/spaces/TIGER-Lab/MMLU-Pro/blob/1e6c0f07d4abba78d3c413c834bc7af1bd415772/utils.py#L101-L107)（直接读 CSV 并按 `Overall` 降序排序），[`L79` `SUBMIT_INTRODUCTION`](https://huggingface.co/spaces/TIGER-Lab/MMLU-Pro/blob/1e6c0f07d4abba78d3c413c834bc7af1bd415772/utils.py#L79-L98)（说明提交文件由 GitHub 官方评测脚本生成后邮件提交）。`TABLE_INTRODUCTION`（L56–57）为空字符串，`LEADERBOARD_INTRODUCTION`（L31–55）与 `LEADERBOARD_INFO`（L59–77）均未说明部分条目按已答题数计分 |
| 排行榜数据 `results.csv` | HF 数据集 `TIGER-Lab/mmlu_pro_leaderboard_submission`，commit [`4623b7c68d2276218d487464b0608dc978f4b301`](https://huggingface.co/datasets/TIGER-Lab/mmlu_pro_leaderboard_submission/blob/4623b7c68d2276218d487464b0608dc978f4b301/results.csv)（`#L` 为文件内行号） | 共 **262** 条数据行（18 列，无题数/缺失数/备注列）。主核查行：[`DeepSeek-Coder-V2-Instruct`（第 59 行）](https://huggingface.co/datasets/TIGER-Lab/mmlu_pro_leaderboard_submission/blob/4623b7c68d2276218d487464b0608dc978f4b301/results.csv#L59)；对照行见第 2.2 节 |
| 官方评测脚本与公开结果归档 | GitHub `TIGER-AI-Lab/MMLU-Pro`，当前 HEAD [`f418b116db00b065c2aea046518d8fcf74d39872`](https://github.com/TIGER-AI-Lab/MMLU-Pro/tree/f418b116db00b065c2aea046518d8fcf74d39872)；及归档同期提交 [`964a136e98ff17f81b0cd11c15c70784f6ee4378`](https://github.com/TIGER-AI-Lab/MMLU-Pro/tree/964a136e98ff17f81b0cd11c15c70784f6ee4378)（2024-10-17） | `evaluate_from_api.py`（行号见第 2.3 节）、`evaluate_from_apiX.py`、`eval_results/` 下公开 zip 归档 |
| HF 测试集 | `TIGER-Lab/MMLU-Pro` `data/test-00000-of-00001.parquet`，commit [`b189ec765aa7ed75c8acfea42df31fdae71f97be`](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/blob/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/test-00000-of-00001.parquet) | 12,032 行，`question_id` 范围 70–12,256（有历史删题造成的空洞）；14 个学科题数与论文 v6 p.14 表 **14/14 完全一致** |

**范围说明**：`DeepSeek-Coder-V2-Instruct` 不是论文 Table 1 的印刷行，而是上述**官方排行榜**上的模型条目（`Data Source = TIGER-Lab`，`Model Size(B) = 236`，即官方评测而非 `Self-Reported`）。排行榜上与它同名的相邻行是 `DeepSeek-Coder-V2-Lite-Instruct`（`0.4157`）与 `DeepSeek-Coder-V2-Lite-Base`（`0.3437`），它们与本投稿核查的归档不匹配，请勿混淆（关于 16B 与 236B 命名的讨论见上游 [Issue #39](https://github.com/TIGER-AI-Lab/MMLU-Pro/issues/39)；本投稿通过全部 14 个学科分数的精确数值匹配锁定到 `236` 参数规模这一行，而非仅凭文件名猜测）。

---

## 2. 直接观察（与推测严格区分）

### 2.1 排行榜 15 个分数精确等于归档中的 `corr / n_answered`

官方归档 [`eval_results/model_outputs_DeepSeek-Coder-V2_5shots.zip`](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/f418b116db00b065c2aea046518d8fcf74d39872/eval_results/model_outputs_DeepSeek-Coder-V2_5shots.zip)（zip 的 SHA-256 见第 5 节）内的 `model_outputs_DeepSeek-Coder-V2_5shots.json` 是一个混合数组：

- 含 **10,351** 个带 `question_id / question / options / answer / category / pred / model_outputs` 字段的对象（对应 **10,351 个互不相同的 `question_id`**），另外混入 **43 个字符串元素**（如 `'chemistry'`、`'total'`、`'engineering'` 等类别名和 `'total'` 字样，分布在数组 9 处位置）。
- 用 `hf_test_index.csv`（从上述固定版本 `test.parquet` 提取的 `question_id / category / answer / 题干 SHA-256 前 16 位`）交叉核对：这 **10,351 个 `question_id` 全部属于当前测试集（10,351/10,351）**，且**每一个归档行的 `category` 都与同 `question_id` 的 HF 学科标签一致（10,351/10,351）**；题干文本 SHA-256 原样匹配的有 **10,189 / 10,351**，其余差异来自后续版本对题干首尾空白及个别笔误的修订（见 HF 数据集 README 更新日志）。
- 按归档自身的 `pred == answer` 统计正确数：总计 **6,586** 对。把 `round(corr_c / n_ans_c, 4)` 与 `results.csv` 该行的 14 个学科列和 `Overall` 列（`Overall` 取 `round(sum(corr)/sum(n_ans), 4)`）逐一比较：**15 / 15 个数值均等于 `round(精确比值, 4)`**（未舍入精确比值与 CSV 值之差最大为 **4.86e-05**，严格小于四位小数舍入半宽 `5e-5`）。

下表给出该行全部数值与两种分母的对照（`N_benchmark` 取自论文 v6 p.14 表，且与当前 HF 测试集各科题数完全一致）：

| 学科列（CSV 列名） | 全量题数 N | 归档题数 n | 正确数 corr | 归档缺失率 | 排行榜 CSV 值 | `corr / n`（已答分母） | `corr / N`（全量分母） | 全量分母 `round4` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Biology | 717 | 717 | 549 | 0.00% | 0.7657 | 76.5690% | 76.5690% | 0.7657 |
| Business | 789 | 789 | 578 | 0.00% | 0.7326 | 73.2573% | 73.2573% | 0.7326 |
| **Chemistry** | **1,132** | **344** | 230 | **69.61%** | **0.6686** | **66.8605%** | **20.3180%** | **0.2032** |
| Computer Science | 410 | 410 | 282 | 0.00% | 0.6878 | 68.7805% | 68.7805% | 0.6878 |
| Economics | 844 | 844 | 630 | 0.00% | 0.7464 | 74.6445% | 74.6445% | 0.7464 |
| **Engineering** | **969** | **143** | 74 | **85.24%** | **0.5175** | **51.7483%** | **7.6367%** | **0.0764** |
| Health | 818 | 818 | 500 | 0.00% | 0.6112 | 61.1247% | 61.1247% | 0.6112 |
| History | 381 | 380 | 197 | 0.26% | 0.5184 | 51.8421% | 51.7060% | 0.5171 |
| Law | 1,101 | 1,101 | 386 | 0.00% | 0.3506 | 35.0590% | 35.0590% | 0.3506 |
| Math | 1,351 | 1,293 | 820 | 4.29% | 0.6342 | 63.4184% | 60.6958% | 0.6070 |
| Philosophy | 499 | 491 | 276 | 1.60% | 0.5621 | 56.2118% | 55.3106% | 0.5531 |
| Physics | 1,299 | 1,299 | 885 | 0.00% | 0.6813 | 68.1293% | 68.1293% | 0.6813 |
| Psychology | 798 | 798 | 575 | 0.00% | 0.7206 | 72.0551% | 72.0551% | 0.7206 |
| Other | 924 | 924 | 604 | 0.00% | 0.6537 | 65.3680% | 65.3680% | 0.6537 |
| **Overall（微平均）** | **12,032** | **10,351** | **6,586** | **13.97%** | **0.6363** | **63.6267%** | **54.7374%** | **0.5474** |

可以直接看到两处公开可比的失真：

1. **总分差异 8.89 个百分点，排行榜名次相差 32 位**：
   - 排行榜公布值 `0.6363` 对应已答微平均 `6586 / 10351 = 63.6267%`。
   - 按全测试集 12,032 题分母（未答/缺失题计为错误）为 `6586 / 12032 = 54.7374%`（取 4 位小数网格为 `0.5474`）。未舍入比值之差为 **−8.8893 个百分点**，4 位小数 CSV 网格之差为 **`0.5474 − 0.6363 = −0.0889`**。
   - 按排行榜 Space 自身的排序规则（[`utils.py` L106](https://huggingface.co/spaces/TIGER-Lab/MMLU-Pro/blob/1e6c0f07d4abba78d3c413c834bc7af1bd415772/utils.py#L106) `sort_values(by=['Overall'], ascending=False)`，采用标准竞争排名 `1 + 严格大于该值的其它行数`），该行在 262 条记录中的名次由 **`0.6363` 时的第 128 位变为 `0.5474` 时的第 160 位**；`Overall` 严格介于 `0.5474` 与 `0.6363` 之间的模型共有 **32 个**。即便改用未舍入的 `6586/12032` 比较，名次同样是第 160 位（附脚本断言：4 位小数舍入前后名次不变）。
   - 顺便指出：这 1,681 道缺失题在 `question_id` 上呈 **23 个连续区间**，最大的两段纯工程区间是 `11471–11875`（405 题）与 `11877–12256`（380 题），化学最大缺失段包括 `4479–4668`（190 题）与 `4223–4392`（170 题）；工程缺失高度集中在 `11429–12256` 区间。这更像是部分运行片段未并入/未完成，而不是均匀随机丢弃（具体成因未获作者确认，本文不作定论）。
2. **单科列与其他模型的全量单科列不可比**：
   - 排行榜 `Chemistry` 列印的 **`0.6686`** 是 **344 道题**上的准确率（`230/344`），而榜单其他正常行的 Chemistry 是 **1,132 道题**上的准确率；若按 1,132 分母，该归档对应 **`0.2032`**（相差 **46.54 个百分点**）。
   - `Engineering` 列印的 **`0.5175`** 是 **143 道题**上的准确率（`74/143`，仅占工程题数的 **14.76%**），全量分母下是 **`0.0764`**（相差 **44.11 个百分点**）。排行榜页面没有任何列或注释告诉读者这一点。

### 2.2 这并非孤例：另外 3 个排行榜条目呈同一规律，完整归档对照无此偏差

在同一固定 commit 的 `eval_results/` 中还有多份公开 zip。以下 4 份归档也全部满足 **15/15 列精确等于 `round(corr/n_ans, 4)`**（连同上面的 DeepSeek 共 **5 × 15 = 75/75** 个排行榜数值吻合）；其中前 3 份归档少于 12,032 题，第 4 份（Haiku）恰好是 **12,032 题完整对照**：

| 排行榜行（`results.csv` 行号） | 归档 zip（均位于 `f418b116` 的 `eval_results/`） | 归档题数 / 12,032 | 15/15 列按 `corr/n_ans` 吻合 | LB `Overall` | 全量分母 `corr/12032`（`round4`） | 最大单科偏差（按已答 vs 按全量） |
| --- | --- | ---: | --- | ---: | ---: | --- |
| `Gemini-1.5-Pro-002`（[第 97 行](https://huggingface.co/datasets/TIGER-Lab/mmlu_pro_leaderboard_submission/blob/4623b7c68d2276218d487464b0608dc978f4b301/results.csv#L97)） | `model_outputs_gemini-1.5-pro-002_5shots.zip` | 12,020 | 是 | 0.7025 | 0.7018（70.1795%，差 −0.0701 pp） | Business：`0.8094`（787/789）vs `80.7351%`（差 0.2052 pp） |
| `Gemini-1.5-Flash-002`（[第 95 行](https://huggingface.co/datasets/TIGER-Lab/mmlu_pro_leaderboard_submission/blob/4623b7c68d2276218d487464b0608dc978f4b301/results.csv#L95)） | `model_outputs_gemini-1.5-flash-002_5shots.zip` | 12,012 | 是 | 0.6409 | 0.6399（63.9877%，差 −0.1065 pp） | Chemistry：`0.6708`（1127/1132）vs `66.7845%`（差 0.2963 pp） |
| `Claude-3.5-Sonnet (2024-06-20)`（[第 58 行](https://huggingface.co/datasets/TIGER-Lab/mmlu_pro_leaderboard_submission/blob/4623b7c68d2276218d487464b0608dc978f4b301/results.csv#L58)） | `model_outputs_claude-3.5-sonnet_5shots.zip` | 12,030 | 是 | 0.7612 | 0.7611（76.1054%，差 −0.0127 pp） | Engineering：`0.6153`（967/969）vs `61.4035%`（差 0.1270 pp） |
| **对照（完整归档）**：`Claude-3-5-Haiku-20241022`（[第 116 行](https://huggingface.co/datasets/TIGER-Lab/mmlu_pro_leaderboard_submission/blob/4623b7c68d2276218d487464b0608dc978f4b301/results.csv#L116)） | `model_outputs_claude-3-5-haiku-20241022_5shots.json.zip` | **12,032** | 是 | 0.6212 | **0.6212**（62.1177%，差 0.0000 pp） | **0.0000 pp**（所有学科均无缺题） |

规律很干净：**归档里少了多少题，排行榜对应行就在多小的分母上计分；归档完整（12,032 题）时，排行榜数值就是全测试集分母上的准确率。** 这排除了“排行榜统一采用某种合法的固定口径，只是碰巧等于 `corr/n_ans`”的解释。

### 2.3 代码机制：执行未修改的官方脚本可稳定复现丢题与缩分母

`evaluate_from_api.py` 是仓库 `scripts/examples/` 中 GPT-4、GPT-4o、DeepSeek、Gemini 系列 bash 脚本调用的 API 评测脚本：

1. `single_request` 捕获 `call_api` 的所有异常并返回 `(None, None, exist)`：
   - 当前 HEAD `f418b116`：[L234–241](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/f418b116db00b065c2aea046518d8fcf74d39872/evaluate_from_api.py#L234-L241)；
   - 归档同期提交 `964a136`（2024-10-17）：[L222–223](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/964a136e98ff17f81b0cd11c15c70784f6ee4378/evaluate_from_api.py#L222-L223)（同一写法）。
2. `evaluate()` 只有在 `response is not None` 时才把该题 `merge_result` 写入 `res`、更新 `corr/wrong` 并保存结果与汇总：
   - 当前 HEAD `f418b116`：[L300–317](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/f418b116db00b065c2aea046518d8fcf74d39872/evaluate_from_api.py#L300-L317)；
   - `964a136`：[L285–301](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/964a136e98ff17f81b0cd11c15c70784f6ee4378/evaluate_from_api.py#L285-L301)。
   - 因此一旦某次调用抛异常（限流、超时、安全拦截、上下文超限等），该题既不进入 `*_result.json`，也不计入 `wrong`，而且从 `res` 中缺席意味着它不在 `exist_result` 里，但只有当外部再次运行同一脚本时才会重试；若运行中断或部分结果直接打包提交，缺席就固化在文件里。
3. `save_summary` 只用记录下来的 `corr` 与 `wrong` 计算 `cat_acc = corr / (corr + wrong)` 和 `acc = total_corr / (total_corr + total_wrong)`，**从不核对 `corr + wrong` 是否等于该学科真实题数 `len(test_data)`**，输出的 summary 字典也只有 `corr / wrong / acc` 三个字段，没有总题数或缺失题数：
   - 当前 HEAD `f418b116`：[L336–349](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/f418b116db00b065c2aea046518d8fcf74d39872/evaluate_from_api.py#L336-L349)；`964a136`：[L321–333](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/964a136e98ff17f81b0cd11c15c70784f6ee4378/evaluate_from_api.py#L321-L333)。
4. **同一文件内部对两种“未答对/未作答”情况的分母处理自相矛盾**：若模型有文本返回但正则没抽出字母（`pred is None`），脚本把它保留在分母里（循环内 L313–314 计入 `wrong`；从文件重读时 [`update_result` L257–262](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/f418b116db00b065c2aea046518d8fcf74d39872/evaluate_from_api.py#L253-L267) 给一次随机选项猜测机会），这也与论文 v6 p.5 §4.1 所述“随机选一个选项”一致；唯独 API 抛异常的路径把整题从分母里抹掉。另外，仓库较新的 `evaluate_from_apiX.py` 在相同 commit 下已改为把失败请求记为 `pred = None` 并 `merge_result` 进 `res`（[L1149–1166](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/f418b116db00b065c2aea046518d8fcf74d39872/evaluate_from_apiX.py#L1149-L1166)、[L1474–1508](https://github.com/TIGER-AI-Lab/MMLU-Pro/blob/f418b116db00b065c2aea046518d8fcf74d39872/evaluate_from_apiX.py#L1474-L1508)），不再把报错题排除出分母。

我们的脚本用 Python 标准库给第三方 SDK 模块做最小桩（`sys.modules` stub），**直接执行上述固定 SHA 的未经修改的 `evaluate_from_api.py` 源码中的 `evaluate()`**（仅替换 `call_api` 网络请求与 `load_mmlu_pro` 数据源），用 10 道合成题（前 5 题模型答对 `A`、后 5 题答错 `B`，真实准确率固定为 `5/10 = 0.5`）测试，实测输出（完整记录见 [evidence/verify_output.txt](evidence/verify_output.txt)）：

| 场景 | 结果 JSON 行数 | `summary.json` 中 `total` | 解读 |
| --- | ---: | --- | --- |
| 对照：0 个 API 报错 | 10 | `corr=5.0, wrong=5.0, acc=0.5000` | 正常 |
| q6–q9（4 道本来答错的题）API 报错 | 6 | `corr=5.0, wrong=1.0, acc=0.8333` | 真实 50% 被报成 83.33%，summary 外表与满分母运行无法区分 |
| q0–q3（4 道本来答对的题）API 报错 | 6 | `corr=1.0, wrong=5.0, acc=0.1667` | 真实 50% 变成 16.67%，偏差方向取决于哪些题报错 |
| 10 题全部 API 报错 | 0 | 在 `save_summary` 抛出 `ZeroDivisionError` | 只有全灭才报错；部分报错静默产出貌似正常的分数 |

> 注：上述 10 题测试仅用于证明代码机制真实存在；本投稿对**实际排行榜分数**的影响证据全部来自第 2.1–2.2 节的真实公开归档与 `results.csv`，不依赖任何合成测试。

---

## 3. 查重与上游已有报告的关系（重要披露）

1. **Paper Broadside 内无重复**：已核对 [`registry.json`](https://stlin256.github.io/paper-broadside/registry.json)、仓库 `data/cases`、`submissions/` 以及 `stlin256/paper-broadside` 的全部 PR（含已合入、已关闭和开放中的 #1–#93 投稿标题与文件路径）。库中 `PIR-2026-000057` 是原始 MMLU 的 dev/val 与 test 重合问题，与 MMLU-Pro 无关；没有任何案件、投稿文件或 PR 涉及 MMLU-Pro 的排行榜或分母问题。
2. **上游仓库已有人报告代码层面的丢题 bug（本文不把它冒充首次发现）**：
   - [Issue #82](https://github.com/TIGER-AI-Lab/MMLU-Pro/issues/82)（创建于 2026-09-23，核查时状态 `OPEN`、0 条评论）指出 `evaluate_from_api.py` 在 API 报错时丢弃题目导致分母缩小，并用 **10 题合成桩测试**演示了 `acc` 从 0.5 变成 0.833。
   - 关联修复 [PR #83](https://github.com/TIGER-AI-Lab/MMLU-Pro/pull/83)（标题 *Keep questions that error out in the result and denominator*，创建于 2026-09-25，核查时 `state: OPEN`、`mergedTime: null`，尚未合并）提议修改未来运行的 `evaluate_from_api.py`。
   - **#82 与 PR #83 均未检查任何真实模型输出归档，也未提到 `results.csv` 或官方排行榜上任何一个条目受影响。**
3. **本投稿相对 #82 / PR #83 的新增可核查材料**：
   - 证明该分母问题**已经体现在当前线上官方排行榜的已发布数值中**，而不只是代码里的假设风险：5 个模型条目（4 个非满分母 + 1 个满分母对照）共 **75/75 个 CSV 数值**与归档 `corr / n_answered` 在四位小数上精确吻合。
   - 给出可复算的真实数值与排序影响：`DeepSeek-Coder-V2-Instruct` 总分 `63.63% → 54.74%`（−8.89 个百分点，名次 128 → 160），化学与工程单科列分别只有全科的 30.39% 与 14.76% 题目入分母。
   - 指出**仅合并 PR #83 修复后续运行并不会自动更正排行榜已发布的 `results.csv` 数值**：历史错误行需要用完整 12,032 题分母重新核算（或补齐缺失题评测），并在补核前对不完整的行作标注或下架。

---

## 4. 证据边界、替代解释与修正条件

### 4.1 替代解释及其检验

- **替代解释 A：“作者本来就想报告‘已答题目上的条件准确率’，把未答题算作错并不公平。”**
  本记录接受这是一个可讨论的定义选择，但指出三点独立事实：
  1. 排行榜没有任何标注告诉读者这一行的分母只有 10,351（化学 344、工程 143），却把它与按 12,032（及各科全题数）计分的 260 行放在同一列按 `Overall` 排序比较。比较口径不对等本身是可检验的展示缺陷。
  2. **即便接受“只评估已答题目”的前提，排行榜的 `Overall` 也不是按测试集学科构成加权的估计**：它是按各科学题存活数加权的微平均（`sum corr / sum n_ans`）。由于缺失高度集中在低分学科 Engineering（51.75%）与中等分学科 Chemistry（66.86%），若采用更宽容的假设——“缺失题在本科内与已答同类题表现相同”，按各科真实题数重新加权，估计值是 **63.0161%（`round4 = 0.6302`）**，仍比已答微平均 `63.6267%` 低 **0.6106 个百分点**，对应排行榜名次为 **第 131 位**（仍低于第 128 位）。
  3. 单科列（如 `Chemistry = 0.6686`、`Engineering = 0.5175`）直接放进与其他模型全量单科成绩相同的列中，读者会把它当作化学/工程学科能力指标解读，而不是“化学 30.39% 题、工程 14.76% 题子集上的命中率”。如果作者认为子集命中率才是本意，也应披露各科有效题数或改用可比的共同子集排名。

- **替代解释 B：“排行榜作者手里另有完整的 12,032 题结果，`0.6363` 只是碰巧与这个不完整 zip 的 `corr/n_ans` 相同。”**
  对 DeepSeek 一行而言，14 个学科列的题数/缺失模式高度不均（化学只答 30.39%、工程只答 14.76%，其余 9 个学科 100% 齐全），14 个学科各自的 `corr_c / n_ans_c` 与 1 个总体的 `sum(corr)/sum(n_ans)` **共 15 个独立比值全部恰好舍入到 CSV 的 4 位小数**（且其余 3 个非满分母条目也各自 15/15 吻合，完整归档对照 Haiku 则精确等于全量分母）——这在巧合下概率极低。但我们承认这是基于公开数值同一性的推断：**若作者公开该行对应的完整 12,032 题逐题结果文件并复算出不同于 `6586/12032` 的权威总分，即可直接反驳本记录对该行来源的判断**（这也是本投稿的明确修正条件之一）。

- **替代解释 C：“缺失是因为模型超时、拒绝回答或上下文超限，本来就不该给分母，也不该把结果文件当官方结果。”**
  注意两点：(i) 官方脚本自己在 `pred is None`（模型没给出可解析答案，例如达到 token 上限或输出乱码）时是把该题保留在分母里计 `wrong`（或按论文规则给随机猜测），说明官方规则并不把“未产出有效答案”当作可以从测试集剔除的理由；HTTP/API 层异常与“模型主动不作答”在自动评测中往往难以截然区分（例如模型输出触发内容过滤导致 SDK 抛异常）。(ii) 归档文件就存放在**官方 GitHub 仓库**的 `eval_results/` 目录中，且排行榜 CSV 的 `Data Source` 标为 `TIGER-Lab`；若作者说明该 zip 只是非正式残留文件、正式分数另有出处，按上一条提供完整日志即可核验。

### 4.2 敏感性检验（标签版本与答案重提取）

脚本同时输出以下敏感性数字（均不改变方向）：

- **标签版本差异**：当前 HF `test.parquet`（2026 年版本）相较 2024 年归档内的 `answer`，在这 10,351 个对齐 `question_id` 上有 **205** 题答案标签不同（HF 数据集 README 记录了 2024-07 至 2025-10 多次答案勘误与 Health 类调整）。正文主复算统一用**归档自带 `answer`**（因为只有它能精确复现排行榜当时的发布值）。若改用当前 HF 标签统计这 10,351 题中的正确数，正确数为 **6,553**：已答微平均为 **63.3079%**，全 12,032 分母下为 **54.4631%（`round4 = 0.5446`）**；在同一套当前 HF 标签内部比较，已答分母与全量分母仍相差 **−8.8448 个百分点**。也就是说，后续标签勘误只解释约 **0.27–0.32 个百分点**的变化（`63.6267% − 63.3079% = 0.3188` pp；`54.7374% − 54.4631% = 0.2743` pp），无法解释同一标签集内部约 **8.85–8.89 个百分点**的分母差。
- **用当前 `extract_answer` 重跑 `model_outputs`**：在固定 `f418b116` 的 `evaluate_from_api.py` 上重新抽取 `model_outputs` 的 `pred`，正确数为 **6,622**（部分模型把答案写成 `\boxed{X}` 或文字描述，正则抽取与当年生成归档时的版本存在差异；正则抽取本身另有上游讨论如 [Issue #84](https://github.com/TIGER-AI-Lab/MMLU-Pro/issues/84)，不在本投稿主张范围内）。按全量分母计为 `6622/12032 = 55.0366%`，仍比排行榜的 `63.63%` 低约 **8.59 个百分点**。这说明结论对“是否重提取答案”不敏感。

### 4.3 本投稿不主张什么、未做什么

- **不推翻论文 Table 1 的主体结论**：`DeepSeek-Coder-V2-Instruct` 不在论文 v6 p.6 Table 1 中；上表另外 3 个受小比例影响的是排行榜后续加入的 `Gemini-1.5-Pro-002`、`Gemini-1.5-Flash-002` 和 `Claude-3.5-Sonnet (2024-06-20)`，不要与论文 Table 1 中的 `Gemini-1.5-Pro`（69.0%）或 `Gemini-1.5-Flash`（59.1%）混为一谈（`Gemini-1.5-Flash` 的公开归档 `flash_0shots_00_35_03.zip` 有 12,032 行，`59.126%`，与论文 59.1% 相符）。受影响的主要是**排行榜**的可比性与名次，不构成对论文主实验、训练污染或主观不当行为的指控。
- **未做的实验**：未运行任何模型推理或 API 调用，未重新运行作者的完整评测流程，未运行 Space 的 Gradio 服务（直接核对 Space 源码与 `results.csv` 数据），无法仅凭公开文件确定当年 1,681 道题未进入归档的具体操作过程（API 连续报错、人为中止还是多段文件拼接遗漏均有可能；数组中混入 43 个类别名字符串提示经历过手工/脚本拼接）。

### 4.4 修正 / 结案条件

满足以下任一情况，本主张可被修正或视为解决：

1. 作者提供 `DeepSeek-Coder-V2-Instruct` 在完整 12,032 题（及化学 1,132、工程 969）上的逐题原始结果与官方计分，且证明排行榜数值来自该完整结果而非 `corr/n_answered`；或
2. 排行榜在该行明确标注有效题数分母（或改为共同子集排名 / 全量分母重算后更新 `results.csv` 的 `Overall` 与学科列）；对另外 3 个非满分母条目同理。

---

## 5. 如何复核与输入文件指纹

复核脚本**只使用 Python 3 标准库**（已在 Python **3.9.6** 和 **3.11** 上分别运行，输出逐字节一致），不需要 GPU、模型 API key 或第三方库。在 `submissions/mmlu-pro-leaderboard-denominator/` 目录下运行：

```bash
python3 evidence/verify_denominator.py
# 若已缓存好 7 个输入文件且不想联网：
# python3 evidence/verify_denominator.py --cache-dir /path/to/cache --offline
# 本机直连慢、需要走 SOCKS5 代理下载时（自动改用 curl 下载）：
# python3 evidence/verify_denominator.py --proxy socks5h://127.0.0.1:13659
```

默认缓存目录是系统临时目录下的 `mmlupro-denominator-cache`（不会向仓库目录写入未跟踪文件）。脚本对全部 7 个远端输入逐一校验 SHA-256（首次运行已实测从空缓存目录直接下载全部 7 个文件并通过全部断言）；运行末尾打印 `ALL ASSERTIONS PASSED.`。完整标准输出保存在 [evidence/verify_output.txt](evidence/verify_output.txt)。

| 输入文件（缓存内文件名） | 固定来源 URL | SHA-256 |
| --- | --- | --- |
| `results.csv` | `https://huggingface.co/datasets/TIGER-Lab/mmlu_pro_leaderboard_submission/resolve/4623b7c68d2276218d487464b0608dc978f4b301/results.csv` | `3ba62dcde6605128d0bef50042c23bec8bf420943b678c362ef74e0904cf6db8` |
| `evaluate_from_api.py` | `https://raw.githubusercontent.com/TIGER-AI-Lab/MMLU-Pro/f418b116db00b065c2aea046518d8fcf74d39872/evaluate_from_api.py` | `6e00c0d57ed307b9e707b712ea796fbd2286c6d21889cd63bb58090fa72c5a99` |
| `model_outputs_DeepSeek-Coder-V2_5shots.zip` | `https://raw.githubusercontent.com/TIGER-AI-Lab/MMLU-Pro/f418b116db00b065c2aea046518d8fcf74d39872/eval_results/model_outputs_DeepSeek-Coder-V2_5shots.zip` | `7a1cb6f4f2dbb89c98d42c339f1b4008e8c33c5d48370822beef6826016a13d0` |
| `model_outputs_gemini-1.5-pro-002_5shots.zip` | `https://raw.githubusercontent.com/TIGER-AI-Lab/MMLU-Pro/f418b116db00b065c2aea046518d8fcf74d39872/eval_results/model_outputs_gemini-1.5-pro-002_5shots.zip` | `7d95c116e999dc15012d753e871bbbc8fd4e74b9feb49b992ea55247576af370` |
| `model_outputs_gemini-1.5-flash-002_5shots.zip` | `https://raw.githubusercontent.com/TIGER-AI-Lab/MMLU-Pro/f418b116db00b065c2aea046518d8fcf74d39872/eval_results/model_outputs_gemini-1.5-flash-002_5shots.zip` | `fed3caed9a9c1bfc7da74e5116f70ffdb9023794d1677eb2f7d48a2a4adec2e7` |
| `model_outputs_claude-3.5-sonnet_5shots.zip` | `https://raw.githubusercontent.com/TIGER-AI-Lab/MMLU-Pro/f418b116db00b065c2aea046518d8fcf74d39872/eval_results/model_outputs_claude-3.5-sonnet_5shots.zip` | `75694e83610ffa500531a34d28a82fa93062eaa284b134427ea69055e816ca60` |
| `model_outputs_claude-3-5-haiku-20241022_5shots.json.zip` | `https://raw.githubusercontent.com/TIGER-AI-Lab/MMLU-Pro/f418b116db00b065c2aea046518d8fcf74d39872/eval_results/model_outputs_claude-3-5-haiku-20241022_5shots.json.zip` | `35691b87e241a159894feb754a6ff6102d9c21c6dc99d2fbd3b34a371daf0e29` |
| （不随脚本下载，来源）`test.parquet` | `https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/test-00000-of-00001.parquet` | `0e24a191921c2f453518a537a8b2117bd137e7714d4ef1565e9ba06c1ecb9ad8`（用于生成 `evidence/hf_test_index.csv`） |

另外核对了 `evaluate_from_apiX.py`（同 commit `f418b116`，SHA-256 `5096db110db0bc2a52a0e1cf5415b7ed0a5f8a330d4576c50442d93121aff65b`）以及 `964a136e98ff17f81b0cd11c15c70784f6ee4378` 上的 `evaluate_from_api.py`（SHA-256 `15a1f1fd75377e022d8a3b1cb0a320bb74c1709771e066b23f9cda4f34e77071`）用于行号与历史版本核对；论文 v6 PDF SHA-256 为 `e8f695db151fc8820f20c2864e6f6e27769fd94a307b7e60e211912cc9a3ef59`。

---

## 6. 附件清单（来源、用途、许可与公开范围）

| 文件 | 用途 | 来源 | 可公开范围与许可 |
| --- | --- | --- | --- |
| [evidence/verify_denominator.py](evidence/verify_denominator.py) | 自动下载/校验固定版本公开输入；核对 75 个 CSV 数值与归档 `corr/n_ans`；复算全量分母、学科重加权估计与排行榜名次；执行未修改的 `evaluate_from_api.py` 验证丢题机制 | 本次原创编写 | 完全公开，无第三方代码粘贴、无密钥或隐私；按仓库 [MITNC-1.0（No Claude）](https://github.com/stlin256/paper-broadside/blob/main/LICENSE) 授权 |
| [evidence/hf_test_index.csv](evidence/hf_test_index.csv) | 12,032 行事实性索引（`question_id,category,answer,q_sha256_16`），让纯标准库复核者无需安装 `pyarrow` 即可核对学科全量题数、缺失题目所属学科、题干哈希对齐及标签版本敏感性 | 由固定 commit `b189ec7` 的公开 MIT 许可 `test.parquet` 提取事实字段生成；**不含题干原文、选项文本或模型输出**（`q_sha256_16` 仅为题干 UTF-8 SHA-256 的前 16 个十六进制字符） | 完全公开；事实索引及注释按 [CC BY 4.0](https://github.com/stlin256/paper-broadside/blob/main/DATA-LICENSE.md) 授权（上游数据本身保留原 MIT 许可，署名 Paper Broadside contributors / 本次核查） |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 上述脚本在本地完整运行的标准输出（Python 3.9.6 与 3.11 逐字节一致），作为复核对照 | 本地运行脚本产生；不含个人路径（缓存路径未打印到输出）或隐私信息 | 完全公开；原创输出与统计汇总按 CC BY 4.0 提供 |

第三方材料（论文、官方仓库代码与 zip 归档、`results.csv`、HF 测试集）均未整份转载进投稿目录，只通过固定 commit URL 链接，第三方材料权利归原权利人并遵循各自许可。

---

## 7. 公开前确认与 AI 参与披露

- **查重与核对范围**：已查重 Paper Broadside 登记库、已有投稿文件及全部 PR；已检索 MMLU-Pro 的 GitHub Issues（含开放与已关闭列表关键词检索）、关联 PR #83、HF 数据集 Discussions（共 56 条讨论的标题与全文评论，未检索到关于分母、`DeepSeek-Coder-V2` 缺题或 `10351` 的既有讨论）以及 HF 排行榜提交仓库 Discussions。已核对论文 v6 原文与 LaTeX、固定 commit 官方脚本源码与历史版本、5 份公开结果 zip 和线上 `results.csv`，并在本地实跑全部复算脚本。
- **利益关系**：提交人与 MMLU-Pro 论文作者及 TIGER-Lab 无已知利益冲突，无资助或雇佣关系。
- **AI 参与披露**：本次选题、文献与代码检索、数据统计脚本编写与运行、交叉核验、文稿起草均由 AI 助手（Kimi，Moonshot AI，经 omp 运行时运行，模型路由标识 `tokenswitch/kimi-k3.2-flash`）在本地执行完成。调查过程中有两处初步直觉被实际数据检验后主动放弃、未写入本记录：(1) 早期猜测 `preprocess` 删除 `"N/A"` 选项会导致正确选项字母错位，实测当前测试集无精确 `"N/A"` 选项、验证集 `"N/A"` 均在最后不影响正确项字母，已放弃该线索；(2) 尝试用归档 `question_id` 直接与当前 HF 题目匹配时发现 `question_id` 存在历史空洞，已改用完整事实索引核对学科一致性并显式列出标签版本差异。文稿与全部数据均由上述确定性脚本复核；操作者的人工核对确认范围记录于对应 Draft PR。
- **许可证确认**：同意本次原创代码与文稿按 [MITNC-1.0（No Claude）](https://github.com/stlin256/paper-broadside/blob/main/LICENSE) 授权，原创事实索引与数据注释按 [CC BY 4.0](https://github.com/stlin256/paper-broadside/blob/main/DATA-LICENSE.md) 授权。不含个人隐私、密钥、未公开受限材料、整篇论文或未授权原图，也不含对作者主观意图的指控。
