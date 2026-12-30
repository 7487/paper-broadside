# AMO-Bench 当前 Problem 35 标准答案错误：修订为非负整数后应为 3906，而非收录的 7657

> 投稿类型：**新主张／评分答案纠错**。结论来自已发布题面、标准答案与两种独立动态规划及直接展开的一致性；只纠正答案键与官方解答，不推断实际榜单被抬高或降低多少。

## 1. 对象、版本与公开材料

- **论文**：Shengnan An 等，*AMO-Bench: Large Language Models Still Struggle in High School Math Competitions*，[arXiv:2510.26768v1](https://arxiv.org/abs/2510.26768)（2025-10-30）；50 道需填最终答案的题，39 道 parser-based、11 道 LLM-based 评分。
- **官方仓库固定版本**：[`meituan-longcat/AMO-Bench@52e1f378`](https://github.com/meituan-longcat/AMO-Bench/tree/52e1f378e4bcb0c593e860be38f9251b1a192571)（2026-02-06）。其 [README](https://github.com/meituan-longcat/AMO-Bench/blob/52e1f378e4bcb0c593e860be38f9251b1a192571/README.md) 的 Updates 明写 2025-11-05 修订了 Problem 35：五个整数改为 **non-negative**、并规定 1 不能被替换；同时说明原严格正数版本的正确值应为 7656。
- **官方数据集固定版本**：[`meituan-longcat/AMO-Bench`](https://huggingface.co/datasets/meituan-longcat/AMO-Bench/tree/2f422616c25d862984408fbbfaed63a961e8e025)，Hugging Face 仓库提交 `2f422616c25d862984408fbbfaed63a961e8e025`；`data/test-00000-of-00001.parquet` 用镜像 resolve 时的 `X-Repo-Commit` 核对，实际 100,150 字节，SHA-256 `eb08f5239c0cc092e13552c31e505a7fdb8e8140aa8e227beedd62fc442cde58`，50 行。数据集卡标注许可 MIT。
- **原题位置**：该 parquet 的 `question_id=35`，字段 `prompt`、`solution`、`answer`、`answer_type`。完整原始行另存于 [`evidence/problem35_record.json`](evidence/problem35_record.json)，与重新下载的官方 parquet 该行逐字段相等；仅附这一行证据，不转载整套题。
- **复算附件**：[`evidence/verify_amo_problem35.py`](evidence/verify_amo_problem35.py)、实际输出 [`evidence/verify_output.txt`](evidence/verify_output.txt)、区间分解 [`evidence/interval_breakdown.csv`](evidence/interval_breakdown.csv)、第三方许可原文 [`evidence/AMO-Bench-LICENSE.txt`](evidence/AMO-Bench-LICENSE.txt)。
- **查重**：2026-12-30 核对最新登记库与当时可见的 PR，未见 AMO-Bench 或 arXiv:2510.26768 的案件／投稿；本会话前两轮 EvaLearn、RoboLab 是不同论文。

## 2. 当前发布记录实际写了什么

`prompt`（字段原文，节录）：

> In a game, a positive integer $n$ not exceeding 10000 is initially written on a blackboard. Two players, Player 1 and Player 2, take turns ... Player 1 going first. A move consists of erasing a positive integer $k$ greater than 1 ... and replacing it with **five non-negative integers** that sum to $k$ and whose pairwise differences are at most 1. ... We also stipulate that 1 couldn't be replaced with five integers.

当前 `answer_type` 是 `number`，当前 `answer` 是 **`\boxed{7657}`**；当前 `solution` 最后也写：

> The number of integers up to 10000 that satisfy the condition is \( {5707} + {1950} = {7657} \).

也就是说，题面已经改成允许 0 子项，官方收录的解答和标准答案却仍给出 7657。README 的修订公告提醒了改动，却没有声明已修正数值；截至固定数据版本答案键仍是 7657。

## 3. 独立推导：胜者只由总操作次数的奇偶决定

对任意可操作的 $k>1$，写 $k=5q+r$，$0\le r<5$。五个整数总和为 $k$ 且两两之差≤1。若它们只取 $q$ 或 $q+1$，恰有 $r$ 个 $q+1$、$5-r$ 个 $q$ 才使总和为 $5q+r$；其他任何取值只要同时出现 $q+1$ 与至少 $q-1$，或全部≥$q+2$，都会超出总和或差值限制。因此**一次操作得到的五个子数作为多重集是唯一的**（对 $k=2,3,4$ 即 $q=0$，分别得到若干个 1 与 0，允许 0 正是关键）。

令 $F(n)$ 为从单个 $n$ 开始，把棋局完全展开到只剩 0、1 时总共实际执行的操作次数。每一步只依赖被选中的那个数，故总次数等于各分支之和，与玩家选择先展开哪个可操作数的顺序无关：

$$
F(0)=F(1)=0,\qquad
F(5q+r)=1+(5-r)F(q)+rF(q+1)\quad(n\ge2).
$$

最后一个操作者获胜，不能动者输；玩家 1 先手，因此 **玩家 1 获胜当且仅当 $F(n)$ 为奇数**。这不是策略猜测：每个 $n$ 的完整展开树（多重集意义下）唯一，所以所有合法对局的长度都相同、胜负早已由奇偶决定。

附件脚本同时用三个方法核验：

1. `moves(n)` 计算完整 $F(n)$ 并取奇偶；
2. `win_parity(n)` 只递推奇偶、不保存完整操作数，两种递推对 **1..10000 全部一致**；
3. `moves_by_explicit_expansion(n)` 真正用栈逐次按规则把每个 $k>1$ 展开成五个子数，对 $n=1..200$ 及 13 个包含 6250、10000 的边界值，总操作数与递推逐一相等。

## 4. 错在哪一段：m=6 的 F 值是偶数，整段不应计入

官方解答自己给出了两个可检验的模式；直接把上述递推在 1..10000 上枚举，得到：

**闭区间 $[2\cdot5^{m-1},5^m]$**：$F(n)=(5^m-1)/4$ 为常数。

| m | 截取到 n≤10000 的范围 | 个数 | $F(n)$ | 奇偶 | 真正获胜的 n 数 | 官方 5707 的计入 |
|---:|---|---:|---:|---|---:|---:|
| 1 | [2, 5] | 4 | 1 | 奇 | 4 | 4 |
| 2 | [10, 25] | 16 | 6 | 偶 | 0 | 0 |
| 3 | [50, 125] | 76 | 31 | 奇 | 76 | 76 |
| 4 | [250, 625] | 376 | 156 | 偶 | 0 | 0 |
| 5 | [1250, 3125] | 1876 | 781 | 奇 | 1876 | 1876 |
| **6** | **[6250, 10000]** | **3751** | **3906** | **偶** | **0** | **3751（错误）** |

奇数 $m=1,3,5$ 的闭区间胜出总数为 **4 + 76 + 1876 = 1956**。$m=6$ 的完整闭区间是 [6250,15625]，$F=(5^6-1)/4=3906$ 为偶数；其中落在题设上限内的 [6250,10000] 共 **3751** 个数全部是后手胜，一个也不应计。比如 $n=6250$ 与 $n=10000$ 的完整操作次数都是 3906（偶数）。

**开区间 $(5^m,2\cdot5^m)$**：$F(n)$ 随 $n$ 每次改变奇偶交替，区间长 $5^m-1$ 为偶数，恰一半为奇数。m=1..5 各贡献 2、12、62、312、1562，总数 **1950**。这一段官方计算正确。

因此正确总数是

$$
\underbrace{4+76+1876}_{1956,\ \text{闭区间}}+\underbrace{1950}_{\text{开区间}}=\boxed{3906},
$$

而不是 7657。官方错算的 5707 恰好是 **1956 + 3751**：它把 m=6 那 3751 个全部加上，再加正确的开区间 1950，得 5707+1950=7657。**7657 − 3906 = 3751，差值精确等于被误计的整段长度**。脚本直接枚举 $n=1,\ldots,10000$ 得 3906 个胜出值（最小为 2、3、4、5、7、9，最大到 6249 的奇数，**6250..10000 无一胜出**），与区间计数完全一致。

## 5. 对评分和论文结果的直接影响

- **标准答案决定自动分数。** 当前数据行 `answer_type="number"`；官方 [`grading.py` 第 25–33、37–64 行](https://github.com/meituan-longcat/AMO-Bench/blob/52e1f378e4bcb0c593e860be38f9251b1a192571/grading.py#L25-L64) 把该类型的预测抽取后交给 `verify_number_set_answer`，[`utils.py` 第 187–198 行](https://github.com/meituan-longcat/AMO-Bench/blob/52e1f378e4bcb0c593e860be38f9251b1a192571/utils.py#L187-L198) 用 `math_verify` 对该 gold 做数值等价判定。**3906 与 7657 是不相等的整数**，所以按当前发布记录：正确算出 3906 被判错，算出收录的 7657 反而得满分。
- **官方示例已经展示这条错链。** 固定提交的 `model_responses/example.jsonl` 中 question_id=35 的回答末尾为 `The final answer is: \boxed{7657}`，`grading_results/result_example.jsonl.log` 给该题 `1.0`（整套示例 1.0）。这里只说明公开示例奖励了错误数值，不把它当作某个外部被测模型的真实成绩。
- **边界：不能给出实际榜单变化幅度。** 固定仓库未发布论文 26 个模型的全部原始答题文本／逐题判定，只有示例。若真实模型输出正确值 3906，会按当前 gold 失分；若输出错误 7657，反而得分。究竟多少模型、多少采样命中这两个数，本稿无法核实，因此不声称已发表平均分、名次或某模型分数必然改变。模型回显官方解答的 7657 是错误答案，不属于等价表示。

## 6. 反例、替代解释与交叉核验

- **是否误读 non-negative？** 题面字段明确是 `five non-negative integers`，不是原 strictly positive；仓库 README 两次更新公告也明确修订为非负并规定 1 不可替换。附件脚本对 prompt 原文片段逐字断言并输出该行。
- **是否策略／先后手解释不同？** 每次拆分多重集唯一，$F(n)$ 是确定的完整操作数；对每个 $n$ 不存在会改变总步数的合法分支选择。用显式展开核对前 200 个及关键边界，排除把“并行轮数”误当“总操作数”的编程假象。
- **奇偶模式是否只是猜测？** 官方 `solution` 本身提出闭区间公式 $F=(5^m-1)/4$ 与开区间公式；递推枚举对 1..10000 验证这些解析模式。即使不使用任何闭式公式，单靠对每个 $n$ 的确定递推也已穷举得 3906；只展示奇偶的第三种实现得同一结果。证明缺口仅是未在文中展开闭式公式的归纳证明，而穷举递推是自足可执行的。
- **对原严格正数版本的对照。** 若子项必须为正，$n\le4$ 时不能操作，$F^+(n)=0$；$n\ge5$ 用同一递推。附件独立计算该变体得 **7656**，恰好等于仓库 README 所说的原题正确值。这验证了胜负模型和递推方向；允许 0 后新增 2、3、4 可拆分且改变大量局面的奇偶，3906 与 7656 的差异不应被误当作不可能。也说明 README 已修正历史变体的数，却没有修正当前数据集的 gold。
- **未做：** 未联系作者确认是否有尚未发布的 HF 新提交；固定到上面具名 revision 与哈希，镜像 resolve 在 2026-12-30 给出的仍是该版本。若之后更新数据，应以新 revision 复核本条是否已修复。

## 7. 复算方法、附件来源与许可

环境：Windows，Python 3.8.3；纯标准库递推即可完成全部数学结果。仅当额外传入 `--parquet` 时用 PyArrow 14.0.2 读取官方 parquet 并与附件行比对。无网络、GPU、模型或 API 调用。

```text
python evidence/verify_amo_problem35.py \
  --record-json evidence/problem35_record.json \
  --parquet /path/to/test-00000-of-00001.parquet \
  --csv-output evidence/interval_breakdown.csv --output evidence/verify_output.txt
```

省略 `--parquet` 也可只用所附原始行复算。脚本先核对 parquet SHA-256、50 行、question_id=35 的五个字段与附件记录完全一致；再验证发布 gold 7657，最后独立求值。任何一步不符都会断言失败。

- [`evidence/verify_amo_problem35.py`](evidence/verify_amo_problem35.py)：本次原创核验脚本（与正文均按仓库现行 **MITNC-1.0（No Claude）**贡献；未使用 Claude，不依赖第三方数学库）。
- [`evidence/verify_output.txt`](evidence/verify_output.txt)：实际完整 UTF-8 输出（原创输出数据 CC BY 4.0），含 gold、题面断言、递推样例、双实现一致性、直接展开、区间表、总数与原正数变体交叉核验。
- [`evidence/interval_breakdown.csv`](evidence/interval_breakdown.csv)：11 个闭／开区间的长度、恒定 $F$ 或交替奇偶、胜出个数（原创整理数据 CC BY 4.0）。
- [`evidence/problem35_record.json`](evidence/problem35_record.json)：从官方数据集逐字段提取的**一行原题**，只用于定位题面与 gold；第三方材料，版权 Meituan／AMO-Bench 贡献者，按数据集卡标注的 MIT 许可原样引用，不随本稿改授。对应许可全文见 [`evidence/AMO-Bench-LICENSE.txt`](evidence/AMO-Bench-LICENSE.txt)。

其余附件与正文均为原创，不含模型私有回答、个人信息、密钥、未公开试题或第三方图片。论文/仓库/数据集仅链接及最小必要引用。

## 8. AI 参与、独立性与操作者确认

- **AI 参与**：AI 助手 **DeepSeek V4.1 Flash（经 DeepSeek Harness）**完成候选检索、论文/代码定位、数学推导与最终核验。其中一名 AI 子任务先发现 AMO-Bench 线索并提出递推；主助手随后重新从镜像 resolve 下载固定 parquet、独立核对哈希和原始行、重新推导唯一拆分与胜负奇偶、另写并运行最终脚本，并亲自交叉检查原正数版本和官方示例，未直接照搬子任务结论。使用 shell、GitHub API、Hugging Face 镜像、PyArrow／Python；未调用被评模型或裁判 API，未联系作者或第三方。
- **独立性与利益关系**：投稿人与 Meituan、LongCat／AMO-Bench 作者及 Hugging Face 无隶属、资助、经济或声誉合作关系；本稿是自动辅助的答案键数学核查，不是人工同行评审，也不推断作者动机或数据造假。
- **操作者确认**：操作者已亲自核对拟公开的完整正文与六份附件，确认来源、内容与公开范围并同意公开；明确同意原创正文／核验脚本按仓库现行 **MITNC-1.0（No Claude）**、原创输出与区间 CSV 按 **CC BY 4.0** 授权，并知悉 `problem35_record.json` 与 `AMO-Bench-LICENSE.txt` 是 AMO-Bench 官方数据集的 MIT 第三方最小必要摘录、保留原许可。AI 仅在操作者确认后按其指示提交，不自行合并或联系作者。

## 9. 建议的更正与请作者核查

1. 把当前 Problem 35 的 `answer` 从 `\boxed{7657}` 更正为 **`\boxed{3906}`**；把官方解答的“5707”改为 **1956**，删去把 [6250,10000] 全部计为胜出的 3751 项（该段 $F=3906$ 为偶数），并保留正确的开区间 1950。
2. 请确认修订后的数据 revision、公开仓库示例和排行榜是否使用更正值重评；公布受影响模型的逐题预测或更正说明，以量化多少模型因 3906／7657 的答案键错误被误判。若作者认为题意另有解释，请给出使 7657 成立的具体反例或规则文字，而非只保留旧解。
