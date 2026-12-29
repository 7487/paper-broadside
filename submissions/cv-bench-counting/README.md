# CV-Bench 的计数题只选第三大的数字，就能答对 728/788 题

论文为 Tong 等的 [Cambrian-1: A Fully Open, Vision-Centric Exploration of Multimodal LLMs](https://doi.org/10.52202/079017-2771)（NeurIPS 2024）。[第 2.2 节](https://papers.nips.cc/paper_files/paper/2024/file/9ee3a664ccfeabc0da16ac6f1f1cfe59-Paper-Conference.pdf#page=4)把物体计数列为评估二维视觉理解的任务。[附录 E 及表 5](https://papers.nips.cc/paper_files/paper/2024/file/9ee3a664ccfeabc0da16ac6f1f1cfe59-Paper-Conference.pdf#page=20)说明，作者围绕正确数量生成相近的选项，再人工检查和调整。这样生成的选项本身能透露多少答案信息？

在公开的 788 道计数题中，把选项里的数字从大到小排列，**选第三个数对应的字母，准确率为 92.39%**。这条规则不读图像、问题、物体名、来源、样本编号或答案键。规则是在查阅题目构造方法和公开样本后提出的，没有训练模型，也没有预注册或在新题集上测试。

## 选项提供了什么线索

全部 788 题的第三大数都等于最大数减 2。以自拟选项 `5、0、6、2、3、4` 为例，最大数为 6，规则选 4，返回 F。逐题枚举所有选项顺序，共检查 130,632 种排列，规则选中的数字始终不变。

| 计数题 | 规则答对 | 准确率 | 该组最常见的正确数字及出现次数 |
| --- | ---: | ---: | --- |
| 四选一 | 463/493 | 93.91% | 1，463 次 |
| 五选一 | 146/156 | 93.59% | 2，146 次 |
| 六选一 | 119/139 | 85.61% | 3，49 次 |
| 合计 | 728/788 | 92.39% | 1，466 次 |

若每题在自己的选项里均匀猜测，期望准确率为 `(493/4 + 156/5 + 139/6) / 788 ≈ 22.54%`。正确答案确实偏向小数值，但即便只看六选一题，最常见的数字也只覆盖 49 题，按大小排序能答对 119 题。按图像来源分开算，ADE20K 为 299/342（87.43%），COCO 为 429/446（96.19%）。

忽略选项顺序，788 题一共只有 13 种数字集合。按集合分组，第三大数在 12 组是唯一最常见的正确答案，在 1 组并列第一。把各组最高频次相加正好是 728。这是所有只根据无序数字集合、对同一集合总选同一数字的规则在这批题上的上限。这一步用答案键做事后分析，预测时不查询分组统计。

## 这条规则能拿到多少二维分数

在 1,438 道二维题中，除计数题外的 650 道空间关系题均为二选一。数字选项沿用上面的规则，其他选项一律选 A 或一律选 B。按[附录 E 第 22 页](https://papers.nips.cc/paper_files/paper/2024/file/9ee3a664ccfeabc0da16ac6f1f1cfe59-Paper-Conference.pdf#page=22)分别求两个数据来源的准确率，再等权平均。

| 空间关系题的处理 | ADE20K | COCO | CV-Bench 2D |
| --- | ---: | ---: | ---: |
| 全部选 A | 445/633 | 610/805 | 73.04% |
| 全部选 B | 444/633 | 607/805 | 72.77% |

若每道空间关系题独立等概率选 A 或 B，二维分数的期望是两行未舍入分数的均值 **72.91%**。作为对照，若所有二维题都逐题均匀猜选项，按同一公式得到的期望为 **34.98%**。

[论文表 4](https://papers.nips.cc/paper_files/paper/2024/file/9ee3a664ccfeabc0da16ac6f1f1cfe59-Paper-Conference.pdf#page=10)报告的 Cambrian-1-8B、13B、34B 的二维分数依次为 72.3、72.5、74.0。这里只对照同一列的分数范围，未重跑这些模型，未改算三维任务或整套基准，也不能把该差值解释成模型分数被高估的幅度。

## 已有研究和反例

Brown 等的 [Test-set Stress-Test（arXiv:2511.04655v2，2026-10-07）](https://arxiv.org/pdf/2511.04655v2#page=6)已经分析 CV-Bench 的无图作答现象。[表 5](https://arxiv.org/pdf/2511.04655v2#page=17)和[特征代码](https://github.com/vision-x-nyu/test-set-training/blob/547a39dd2bb8821a3dc803156f0fbc1552a47bb2/src/TsT/benchmarks/cvb/models.py#L31-L155)包含选项数、物体统计和选项到均值的距离。本次补充的是一条无需拟合的排序规则、按选项数分层的结果，以及按原论文口径计算的二维分数。

实际模型未必会采用这条规则。将该研究的 [GPT-4o 无图作答存档](https://github.com/vision-x-nyu/test-set-training/blob/547a39dd2bb8821a3dc803156f0fbc1552a47bb2/reproduce/data/gpt4o/cvb_mc.jsonl.gz)按编号、正确字母和选项数与 2,638 题逐一核对，按照[无法解析计错的规则](https://github.com/vision-x-nyu/test-set-training/blob/547a39dd2bb8821a3dc803156f0fbc1552a47bb2/reproduce/README.md#L187-L206)，全卷为 1,183/2,638（44.84%，与其表 1 的 44.8% 一致），其中计数题为 **110/788**，含 149 条未给出有效选项的记录。这是另一项研究的无图设置，不能据此推断 Cambrian-1 的答题过程。

建议在同一批图像和题干上比较自由填数、原选择题、重构干扰项三种条件下的计数成绩，并单列无图对照。若要判断某个模型是否跟随选项变化，可保持图像、题干、正确数字和选项数不变，用不同的干扰项改变正确数字在数值排序中的位置，逐题比较回答。当前证据说明，只看二维总分难以区分视觉计数和选项规律各自的贡献。它无法证明模型使用了这条规则、训练数据受到污染或论文算错了分。

## 如何复算

在本目录用 Python 3.9 或更高版本运行以下命令，仅需标准库。

```sh
python3 evidence/check.py
python3 evidence/check.py --full
```

- 第一条读取[作者公开的二维标注](https://huggingface.co/datasets/nyu-visionx/CV-Bench/resolve/bc284db50d036958861cb60cdd7b77612052ce0d/test_2d.jsonl)，逐题核对 `prompt` 里的选项与 `choices` 一致，再计算上表。
- 第二条还核对 [2024 年 7 月版](https://huggingface.co/datasets/nyu-visionx/CV-Bench/resolve/22409a927ab5cf68e3655023d51694587455fc99/test.jsonl)和评测代码指向的 [ADE20K](https://github.com/cambrian-mllm/cambrian/blob/539ffc3254bba004e5d012b65c0ad6cb308897c5/eval/eval/ade/ade_eval.py#L75)、[COCO](https://github.com/cambrian-mllm/cambrian/blob/539ffc3254bba004e5d012b65c0ad6cb308897c5/eval/eval/coco/coco_eval.py#L76) 两个数据仓库中的 [ADE20K 标注表](https://huggingface.co/datasets/SaiCharithaAkula21/benchmark_ade_manual/resolve/7d9cfe48b4f87b85f9e06d12c65b348ba7438bb6/metadata.csv) 和 [COCO 标注表](https://huggingface.co/datasets/SaiCharithaAkula21/benchmark_coco_filtered/resolve/50e4ed2314141662f5d9dc25c7f3a6c526765f06/metadata.csv)。按来源及行序对齐，1,438 条提示、选项与答案键均相同。最后复算上面的无图存档。两版标注和表格来自同一批题，不能作为独立重复实验。
- 本次还单独从旧版 `prompt` 提取选项，按第三大数生成单字母预测，用作者的 [ADE20K](https://github.com/cambrian-mllm/cambrian/blob/539ffc3254bba004e5d012b65c0ad6cb308897c5/eval/eval/ade/ade_test.py#L21-L79) 和 [COCO](https://github.com/cambrian-mllm/cambrian/blob/539ffc3254bba004e5d012b65c0ad6cb308897c5/eval/eval/coco/coco_test.py#L21-L79) 评分程序核对，得到相同分子与分母。附件用等价的单字母比较，不运行外部代码。
- 唯一附件 [evidence/check.py](evidence/check.py) 为本次编写的复算脚本。各输入均固定版本并校验 SHA-256。离线可按脚本 `FILES` 中的本地文件名备齐输入，追加 `--data-dir 目录`。不附原图、题库、模型输出或第三方代码。
- 本次投稿的原创正文和复算脚本采用 [MITNC-1.0（No Claude）](https://github.com/stlin256/paper-broadside/blob/main/LICENSE)，原创统计数据采用 [CC BY 4.0](https://github.com/stlin256/paper-broadside/blob/main/DATA-LICENSE.md)。第三方材料沿用各自许可。

OpenAI Codex（GPT-6）参与选题、检索、原文核对、编程、执行和撰稿。作为对照的 GPT-4o 也来自 OpenAI。未重新调用被评测模型，未人工复点图中物体。
