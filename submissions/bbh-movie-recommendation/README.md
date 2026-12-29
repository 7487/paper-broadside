# BBH 电影推荐题：用一张固定片名表能答对 245/250 题

在 BIG-Bench Hard（BBH）的 Movie Recommendation 任务中，**把候选片名与一张含 119 个片名的表做精确匹配，能答对 245 题（98.0%）**。其余 5 题弃答，全部计错。建表时用 BBH 题干排重，片名全部来自上游 BIG-bench 的其他题干。表一旦固定，作答时就可以遮住当前用户的整张喜好片单。

## 这项分数能说明什么？

Suzgun 等的 [*Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them*](https://aclanthology.org/2023.findings-acl.824/)（Findings of ACL 2023，DOI `10.18653/v1/2023.findings-acl.824`）在[附录 A](https://aclanthology.org/2023.findings-acl.824.pdf#page=13)要求根据用户可能看过且喜欢的电影推荐新片。[§5.3](https://aclanthology.org/2023.findings-acl.824.pdf#page=6)将其列为涉及事实知识的任务。[表 3](https://aclanthology.org/2023.findings-acl.824.pdf#page=7)报告 Codex 直接作答 84.8%、思维链作答 90.4%。作者在[§8.2](https://aclanthology.org/2023.findings-acl.824.pdf#page=9)也明确提醒，随机抽样和调整选项顺序后仍可能存在标签偏差。

这里检查的是，答对这些题需要在多大程度上利用**当前用户**的偏好。根据[上游构题说明](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/movie_recommendation/README.md#L76-L86)，题干列出四部受喜欢的电影，正确项是第五部受喜欢的电影，三个干扰项取自不受喜欢的电影。因此，一个片名能在别题题干中出现，本身就可能携带偏好信息。

## 如何建表和判分

1. 读取[上游 500 题](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/movie_recommendation/task.json)和 [BBH 250 题](https://github.com/suzgunmirac/BIG-Bench-Hard/blob/9ee07bd481feebf959a6b59d61ea57bdcf30964d/bbh/movie_recommendation.json)的题干片单。去掉固定提示和末尾冒号，按英文逗号加空格切分。建表和排重只取恰好四段的片单，避免把含逗号的片名拆进表里。评分保留全部 250 题。
2. 将每张片单排序。BBH 的 247 张四段片单有 214 种。上游 495 张四段片单中，剔除与这 214 种相同的 297 张，剩下 198 张（184 种）。合并去重得到 119 个片名。全程不用上游选项和答案，也不用 BBH 标签建表。
3. 逐行读取 BBH 展示的选项，去掉字母标记后原样查表。只在恰好一项入表时输出该项标记，与 `target` 精确比较。零项或多项入表均计错。例子按数组从 1 编号，第 1 题只有 C 入表，可在[上游第 151 题的题干](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/movie_recommendation/task.json#L1369)查到该片名。

**为什么几乎每次都能选对？** 在标准答案能对应选项标记的 249 题中，正确选项有 **246/249** 次入表，干扰项只有 **1/765** 次入表，按出现次数统计。第 61 题的 B 和 C 同时入表。第 54、130、140、164 题没有选项入表。第 164 题把[上游的一个完整片名](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks/movie_recommendation/task.json#L2593-L2599)拆成两项，标签仍为完整片名。只在统计选项角色时排除这一题，主结果照计一错。

## 三个对照

| 条件 | 答对 / 总题数 | 零项入表 | 多项入表 |
| --- | ---: | ---: | ---: |
| 固定 119 个片名 | 245/250（98.0%） | 4 | 1 |
| 固定表，只计题干四段且展示四项的题 | 225/228（98.7%） | 2 | 1 |
| 每题再删去与本题片单共享任一片段的上游参考行，重新建表 | 222/250（88.8%） | 27 | 1 |
| 仅用论文三个示例题干中的 12 个片名 | 61/250（24.4%） | 189 | 0 |

四种条件下，凡是只有一项入表都选对了。第一项对照针对[已有讨论中的选项切分问题](https://github.com/suzgunmirac/BIG-Bench-Hard/pull/6#issuecomment-1505842761)。第二项会读取当前题干来进一步排除近似片单。第三项只从[附录 C.10](https://aclanthology.org/2023.findings-acl.824.pdf#page=32)对应的[公开提示](https://github.com/suzgunmirac/BIG-Bench-Hard/blob/9ee07bd481feebf959a6b59d61ea57bdcf30964d/cot-prompts/movie_recommendation.txt)提取三个问题的片单，不用示例答案。此时规则有 189 题无法作答，显示额外题干对覆盖率有多重要。

## 结论边界与复核

这套题的高分可以来自跨题共享的片名信息，单看准确率难以判断答题者是否使用了当前用户的片单。片名热度或群体共同偏好也可能是有价值的推荐信号。要检验某个模型对个体偏好的依赖，可固定选项、交换题干，选用交换后正确答案也随之改变的配对题，检查模型能否两题都答对。

规则是在查看公开数据后设计的。它利用了同源题库的额外信息，不能与论文的少样本成绩直接排名。没有重跑模型，无法据此认定模型使用了这条规则、训练时见过题目，或估算思维链增益中有多少来自这种分布。结论只针对所链接的版本。若排重后仍有相同四片片单，或逐题匹配结果与上述五个例外不符，应重新核算。

在本目录用 Python 3.9 以上版本执行 `python3 evidence/reproduce.py`。脚本只用标准库，读取以上三个固定版本的公开文件并校验 SHA-256。离线可将上游题集、BBH 题集和提示分别保存为 `upstream.json`、`bbh.json`、`prompt.txt`，执行 `python3 evidence/reproduce.py 文件所在目录`。

唯一附件 [reproduce.py](evidence/reproduce.py) 是为本次核查编写的复算脚本，输出汇总数和例外题号。原创文档和脚本按 [MITNC-1.0](../../LICENSE) 提供，原创数据按 [CC BY 4.0](../../DATA-LICENSE.md) 提供。第三方材料只链接原出处，保留原许可。

OpenAI Codex（GPT-6）负责选题、查重、文献核对、编写和运行脚本及起草。另一次由同一模型分开编写的计算核对了主结果，共用相同数据，不能算作独立团队复现。利益关系见 PR 披露。
