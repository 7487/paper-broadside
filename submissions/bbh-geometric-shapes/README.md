# BBH 几何题若接受上游双答案，Codex 的 CoT 增益会变多少？

BIG-Bench Hard（BBH）的 250 道几何题中，有 50 道在上游 BIG-bench 中各有两个满分选项，BBH 只接受其中一个。固定作者公开的模型回答，若这 50 题接受任一满分选项，Codex 直接作答（AO）会多对 7 题，思维链作答（CoT）的得分不变。**CoT 相对 AO 的优势从 22.4 缩小到 19.6 个百分点。**

## 论文说了什么

Suzgun 等的 [*Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them*](https://aclanthology.org/2023.findings-acl.824/)（Findings of ACL 2023，DOI `10.18653/v1/2023.findings-acl.824`）在[附录 A](https://aclanthology.org/2023.findings-acl.824.pdf#page=13)要求根据 SVG 路径识别图形。[第 3 节及脚注 4](https://aclanthology.org/2023.findings-acl.824.pdf#page=4)说明模型看到全部选项，生成的最终答案与标签精确匹配。[表 3，印刷页 13009](https://aclanthology.org/2023.findings-acl.824.pdf#page=7) 的 Geometric Shapes 行报告了 Codex（`code-davinci-002`）的准确率，AO 为 32.0%，CoT 为 54.4%。表头将 11.6% 的随机基线归于 Srivastava 等。

## 哪些答案会改判

[BBH 题集](https://github.com/suzgunmirac/BIG-Bench-Hard/blob/9ee07bd481feebf959a6b59d61ea57bdcf30964d/bbh/geometric_shapes.json)中，200 题只有 A–J，另 50 题多出 K。**只要出现 K，BBH 标准答案就是 K**。在这 50 题上，无需读取 SVG 路径即可确定标签。上游[题目文件](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/geometric_shapes/task.json#L14-L21)选用 `multiple_choice_grade`，按[所选名称在 `target_scores` 中的分值](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/api/task_metrics.py#L28-L43)计分。这 50 题每题都有两个选项得 1 分。

下面用作者公开的[直接作答输出](https://raw.githubusercontent.com/suzgunmirac/BIG-Bench-Hard/9ee07bd481feebf959a6b59d61ea57bdcf30964d/code-davinci-002-outputs/code-davinci-002-direct/geometric_shapes_few_shot_template_0-255000.json)和[思维链输出](https://raw.githubusercontent.com/suzgunmirac/BIG-Bench-Hard/9ee07bd481feebf959a6b59d61ea57bdcf30964d/code-davinci-002-outputs/code-davinci-002-cot/geometric_shapes_few_shot_template_0-255000.json)统计。箭头左侧为 BBH 命中数，右侧为接受全部满分选项后的命中数。

| 题组 | 题数 | 上游满分选项 | AO | CoT |
| --- | ---: | --- | ---: | ---: |
| 无 K | 200 | 与 BBH 相同 | 66 → 66 | 111 → 111 |
| K 为梯形 | 25 | H 矩形、K 梯形 | 14 → 21 | 0 → 0 |
| K 为椭圆 | 25 | A 圆、K 椭圆 | 0 → 0 | 25 → 25 |
| 合计 | 250 | | 80 → 87 | 136 → 136 |
| 准确率 | | | 32.0% → 34.8% | 54.4% → 54.4% |

按 JSON 数组从 1 编号，AO 新增得分的是第 **30、73、81、99、112、225、239** 题，均答 H。例如第 30 题对应[上游第 253 题](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/geometric_shapes/task.json#L4104-L4120)。它的路径画出一个宽 64、高 35 的矩形。上游 `target` 为矩形，矩形和梯形的 `target_scores` 都是 1。AO 选 H（矩形），BBH 只接受 K（梯形）。

作为对照，[上游第 343 题](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/geometric_shapes/task.json#L5561-L5577)对应 BBH 第 14 题，圆和椭圆均可得分，CoT 已选 K，放宽计分没有额外收益。

## 同一计分差异也会改变随机基线

在每道题显示的选项中均匀抽一个，按 BBH 单标签计算的期望准确率为 `(200/10 + 50/11) / 250 ≈ 9.82%`。按[上游随机基线公式](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/api/json_task.py#L535-L541)在同一批题上计算，结果为 `(200/10 + 2×50/11) / 250 ≈ 11.64%`，保留一位小数与表 3 的 11.6% 一致。因此，直接用 11.6% 比较 BBH 的单标签得分，会把随机猜中的期望值抬高约 1.8 个百分点。

[图 9，印刷页 13018](https://aclanthology.org/2023.findings-acl.824.pdf#page=16) 第三排的随机线约为 11.6%。有 4 个点低于这条线，却高于 9.82%。按图中缩写，InstructGPT 的 b-1 AO 约 10.8%、c-1 AO 和 b-1 CoT 均约 10.0%，PaLM 8B CoT 约 10.4%。这些是 PDF 矢量图读数。这个比较只描述点与参照线的相对位置，未做显著性检验。

## 怎样复核

唯一附件 [`evidence/rescore.py`](evidence/rescore.py) 是为此次核查编写的脚本。在本目录运行 `python3 evidence/rescore.py`，只需 Python 标准库。脚本读取上述 4 个固定版本的公开 JSON，校验 SHA-256，输出匹配题号、改判明细和汇总。核对图 9 时，建议使用 `pdfplumber==0.11.9`，运行 `python3 evidence/rescore.py --figure9` 会多读取 ACL PDF。已有原文件可用 `--local 目录` 离线运行，文件名见脚本的 `SOURCES`。

1. 去掉 BBH 的选项段，去除题干首尾空白，与上游按完整题干匹配，再核对选项名称。上游第 21 和 49 条题干及标注相同，对应 BBH 第 240 题，只计一次。250 个 BBH 题干均匹配成功。
2. 逐条核对两组日志中最后一道题的题干、选项及目标标签。AO 取整个选项标记，CoT 提取结尾 `the answer is (X)` 中的标记，允许句末句点。CoT 第 25、43、51、118、196 条未匹配，保留在分母中按错计，均属无 K 组。两组原分均与表 3 一致。
3. 保持预测不变，将字母映射回选项名，比较单标签命中和上游满分选项命中。图 9 用 0 与 100 刻度的纵坐标对折线顶点作线性换算，可用 Codex d-2 的 32.0% 和 54.4% 交叉检查。

## 证据边界与披露

[BBH Issue #20](https://github.com/suzgunmirac/BIG-Bench-Hard/issues/20) 已报告双答案和 K 选项规律，[后续评论](https://github.com/suzgunmirac/BIG-Bench-Hard/issues/20#issuecomment-7454897678)也复核了题号。本次补充公开预测的逐题重算和图 9 的基线核对。以上分析共用同一批上游数据，不能算作独立模型实验。

论文[第 8.1–8.2 节](https://aclanthology.org/2023.findings-acl.824.pdf#page=9)已提醒人类基线有局限，也可能仍有标签偏差。BBH 可以自定单标签任务，按该规则可复算出表中原分。这里仅借用上游的满分选项集合，没有复现其按选项概率选答案的过程。CoT 在两种计分下都领先。它在 K 为椭圆的 25 题上全部选 K，在 K 为梯形的 25 题上却一次也没选 K。仅凭这组结果，无法判断模型是否利用了选项规律，也无法推断训练集污染或主观意图。未重新调用模型、改动选项重测或复核人类逐题成绩，不据此改写论文的跨任务结论。

建议在这项任务上同时标明可得分的选项和对应的随机基线。如果有逐题评分日志显示这 7 条已获分，或有任一条的题干、选项或预测未能对齐，应重新核定 2.8 个百分点的差异。

OpenAI Codex（GPT-6）辅助选题、查阅论文与公开讨论、编写和运行脚本、核对图表并起草本文。被评测的 `code-davinci-002` 也来自 OpenAI。脚本及本文可按 MIT 公开，本次原创复算数据按 CC BY 4.0 提供。第三方材料只链接至来源，保留原许可。
