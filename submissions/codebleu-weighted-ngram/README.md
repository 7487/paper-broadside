# 新主张 · CodeBLEU 加权 n-gram 的阶数差异（arXiv:2009.10297v2）

## 一句话标题

CodeBLEU 加权匹配项：论文只算一阶，公开实现默认算四阶？

## 一分钟读懂

CodeBLEU 用于给 AI 生成的代码评分。仅交换加法表达式最后两个变量，词元及次数完全相同。按论文只算单个词元的加权项，两段代码应得 100%；CodeXGLUE 固定版本的默认计算却还比较连续的 2、3、4 个词元，局部实测为 64.35%。这说明加权匹配项口径不同，不等于整个 CodeBLEU 或论文实验成绩下降 35.65 分。

## 原说法

论文 v2 第 3.1 节式 (3) 后明确设 N=1、w₁=1；按此计算，加权 n-gram 项只取一元匹配，并乘短句惩罚 BP。这是四个组成项之一，并非普通 BLEU 或整个 CodeBLEU。

## 动手核对

参考：return a + b + c + d；候选：return a + b + d + c。按空格分成 8 个词元，先核对各词元出现次数是否相同（等长，BP=1）。再数参考中连续 2、3、4 元片段与候选重合的次数，重复按较少次数计。对比一元得分与四阶得分的几何平均。

## 核对结果

独立复算：一元为 1，二至四元分别为 6/7、3/6、2/5。实测固定源码函数默认取四阶等权几何平均，得 0.643458884161；显式设 weights=(1.0,) 得 1。完全相同的正常对照均得 1。这里未运行全部 CodeBLEU 流程。

## 证据边界

可能是论文把“仅一元应用关键词权重”简写成了 N=1，也可能公开实现后来调整了口径。等长同词元样例排除了分母方向和长度惩罚的干扰。未确认 2020 年实验使用的代码与配置，未重算原表，不据此判断整体指标有效性或学术不端。

## 来源定位

https://arxiv.org/pdf/2009.10297v2 PDF 第 2 页，第 3.1 节式 (2)(3) 与其后文字。
https://github.com/microsoft/CodeXGLUE/blob/ac74a62802a0dd159b3258c78a2df8ad36cdf2b9/Code-Code/code-to-code-trans/evaluator/CodeBLEU/weighted_ngram_match.py#L94-L206 2024-04-23 固定提交；同目录 calc_code_bleu.py L52–58 为入口。

## 调查记录

### 1. 研究对象、版本与查重

- 论文：*CodeBLEU: a Method for Automatic Evaluation of Code Synthesis*，arXiv:2009.10297v2，2020-09-27，DOI [10.48550/arXiv.2009.10297](https://doi.org/10.48550/arXiv.2009.10297)。[arXiv 记录](https://arxiv.org/abs/2009.10297)，[DBLP 记录](https://dblp.org/rec/journals/corr/abs-2009-10297.html)。2026-12-30 访问。核查 v2 PDF 第 2 页原始排版、式 (1)–(3) 与第 3–4 页相关示例；未取得 v1 PDF，未找到经核实的正式出版替代版本。
- 公开实现：microsoft/CodeXGLUE，固定提交 [ac74a62802a0dd159b3258c78a2df8ad36cdf2b9](https://github.com/microsoft/CodeXGLUE/tree/ac74a62802a0dd159b3258c78a2df8ad36cdf2b9/Code-Code/code-to-code-trans/evaluator/CodeBLEU)，提交日期 2024-04-23。另核对 2023-03-06 提交 6744a7f6ab658a15382f842df6b9c5f148423a49，两处关键文件 Git blob SHA 相同，说明至少这两个可定位的版本实现相同；不能据此推断 2020 年的实验代码。
- 2026-12-30 对 [登记库](https://stlin256.github.io/paper-broadside/registry.json) 返回的 JSON 文本搜索 CodeBLEU 和 2009.10297，未命中；对目标仓库代码和全部状态 PR 搜索 CodeBLEU、2009.10297、DOI 字符串，均返回零命中。公开提交前已再次刷新登记库（96 条案件）并搜索目标仓库代码和全部状态 PR，CodeBLEU 与 2009.10297 均未命中。搜索索引可能遗漏刚提交内容。

### 2. 单一主张与反证条件

只核查加权 n-gram 的有效阶数 N：论文 v2 明示 N=1；公开评测入口是否默认也只取 N=1？如果入口覆盖默认参数为 (1.0,)，或高阶统计最终不参与计算，或等长且同词元的重排样例实测与一元公式相同，则本次差异主张应撤回或收窄。若有历史配置或作者勘误，则须另据其修订对论文实验的判断。

### 3. 独立复推公式

按式 (2) 计算一元加权匹配比例：候选词元计数 c(t)，参考计数 r(t)，关键词权重取 5，其他取 1。单参考下，分子为 Σ_t weight(t)·min(c(t),r(t))，分母为 Σ_t weight(t)·c(t)。式 (3) 明示 N=w₁=1，因此 BLEU_weight=BP·p₁。等长时 BP=exp(1−r/c)=1；当词元计数完全一致，分子等于分母，故 p₁=1。

公开实现的默认阶数权重为 (1/4,1/4,1/4,1/4)，在本例四阶分子均大于零且 BP=1，故其实际输出为 (p₁p₂p₃p₄)^(1/4)。其中只有 p₁ 使用关键词加权；二至四阶使用普通截断计数。参考分母与候选分母在本例一致，刻意隔离阶数这一变量。

### 4. 实际代码路径（固定版本）

- [calc_code_bleu.py L44–58](https://github.com/microsoft/CodeXGLUE/blob/ac74a62802a0dd159b3258c78a2df8ad36cdf2b9/Code-Code/code-to-code-trans/evaluator/CodeBLEU/calc_code_bleu.py#L44-L58)：按空格切分；L52–54 关键词赋 1、其余赋 0.2（相对权重为 5:1）；L58 调用 corpus_bleu 时不传阶数权重。L19、L25 的 --params 属于四个 CodeBLEU 组成项，不是 corpus_bleu 的阶数参数。
- [weighted_ngram_match.py L94–206](https://github.com/microsoft/CodeXGLUE/blob/ac74a62802a0dd159b3258c78a2df8ad36cdf2b9/Code-Code/code-to-code-trans/evaluator/CodeBLEU/weighted_ngram_match.py#L94-L206)：L97 默认四阶等权，L161–164 遍历所有阶数，L204–206 将各阶对数加权求和并指数化。
- [weighted_ngram_match.py L209–268](https://github.com/microsoft/CodeXGLUE/blob/ac74a62802a0dd159b3258c78a2df8ad36cdf2b9/Code-Code/code-to-code-trans/evaluator/CodeBLEU/weighted_ngram_match.py#L209-L268)：L243–251 对一元应用词元权重；L253–255 对其余阶应用普通计数。默认平滑在 L193–202、L444–453；本例没有零命中，平滑不改变结果。
- [utils.py](https://github.com/microsoft/CodeXGLUE/blob/ac74a62802a0dd159b3258c78a2df8ad36cdf2b9/Code-Code/code-to-code-trans/evaluator/CodeBLEU/utils.py#L51-L106)：连续 n-gram 提取。
- [Python 关键词表](https://github.com/microsoft/CodeXGLUE/blob/ac74a62802a0dd159b3258c78a2df8ad36cdf2b9/Code-Code/code-to-code-trans/evaluator/CodeBLEU/keywords/python.txt)：return 为关键词；a、b、c、d、+ 均非关键词。

上述调用入口为静态追踪；本次实际运行的是所调用的已审核函数，不是 CLI 全程。公开 README 将 CodeBLEU 列为代码翻译评估指标，见 [CodeXGLUE 任务说明](https://github.com/microsoft/CodeXGLUE/blob/ac74a62802a0dd159b3258c78a2df8ad36cdf2b9/Code-Code/code-to-code-trans/README.md)。

### 5. 最小对照与实际结果

合成输入不是论文样本，不执行表达式。仅改变最后两个变量位置，其余输入、词元权重、长度、参考数和计算环境不变。

| 条件 | 一阶匹配 | 二阶匹配 | 三阶匹配 | 四阶匹配 | 论文式 (3) | 公开默认实测 | 显式一阶实测 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 完全相同 | 1 | 7/7 | 6/6 | 5/5 | 1 | 1 | 1 |
| 仅交换末尾 c、d | 1 | 6/7 | 3/6 | 2/5 | 1 | 0.643458884161 | 1 |

手算：第一阶权重总和为 1+7×0.2=2.4，匹配权重同为 2.4；二至四阶重合次数分别为 6、3、2，分母分别为 7、6、5。四阶等权输出为 (1×6/7×3/6×2/5)^(1/4)=0.643458884161。差异为该组成项的 35.6541 个百分点。在式 (1) 的 β=0.25 且其余项保持不变的假设下，单项贡献差为 −0.089135278960（0–1 计分，即 −8.9135 个百分点）；这只是代数上的条件量，不是整个 CodeBLEU 的实测变化。

实测环境 CPython 3.13.5。因执行容器无公网 DNS，使用 GitHub 读取接口返回的固定提交源码，选取并逐行整理已审核的函数代码（仅去除注释、空行、文档字符串及行末空白），在读取端计算 FNV-1a 校验值，再在执行端比对；关键词表的完整 Git blob SHA-1 也核对一致。未运行未知上游脚本或整个模块；源文件读取结果的 blob SHA 见复算脚本。FNV-1a 用于转录差错检测，不等同于完整源码的密码学验证。此次实际执行了 corpus_bleu、modified_recall、closest_ref_length、brevity_penalty、method1、ngrams、make_weights 等源码片段；独立公式和计数与运行结果分别核对。

复现者可在联网环境运行 `python3 evidence/reproduce.py`：下载四个固定版本文件，校验完整 Git blob SHA-1，仅执行已审核行段；也可从已取得的 CodeBLEU 源目录运行 `python3 evidence/reproduce.py --source-dir /path/to/CodeBLEU`。本次实际运行的是 `--reviewed-extract-dir` 模式，联网下载模式未在当前容器实测；固定文件无需安装额外 Python 包。完整结果见 [reproduction.txt](evidence/reproduction.txt)。

### 6. 主动寻找反证与证据边界

- 最强解释：论文可能只想说关键词权重作用于一阶，而其他阶仍以普通权重参加计算，公开实现确实如此；但式 (3) 后同时明确 N=1、w₁=1，与这个解释的实际数学阶数不一致。更合理的表述是论文文字/参数与固定版本公开实现之间存在可复核差异，不把两者的差别归因于主观意图。
- 实际用显式 `weights=(1.0,)` 核对，结果回到论文值；正常对照无差异。长度、词频、单参考及非零各阶命中条件均已控制，所以分母方向、短句惩罚和平滑规则不能解释本例差异。对其他输入并不作同样保证。
- 检索公开论文版本、CodeXGLUE issue、勘误及有关 weighted n-gram/unigram 的讨论。未发现直接解释本次阶数差异的经核实作者回应；相关 [issue #192](https://github.com/microsoft/CodeXGLUE/issues/192) 讨论 AST 示例，[issue #162](https://github.com/microsoft/CodeXGLUE/issues/162) 讨论多参考输入，均不构成本主张的独立印证。
- 未取得论文实验当年的评估脚本、配置及逐例数据；未重跑原文 Table 1 或其他主表、未运行 Tree-sitter/AST/data-flow 部件。更不能从单例推断模型排名、人工评分相关性或全部 CodeBLEU 变化。若获得原始实验版本和配置，下一步应在完全相同样本上仅切换阶数，比较加权项和主表结果。没有可靠历史证据前，不认定原实验有错。

### 7. 附件、AI 与独立性

| 附件 | 说明及来源 | 可公开范围 |
|---|---|---|
| [reproduce.py](evidence/reproduce.py) | 原创 Python 复算脚本；引用固定上游文件，不包含上游完整源码 | 拟按项目代码与文档许可 MITNC-1.0；投稿人已同意公开及对应许可 |
| [reproduction.txt](evidence/reproduction.txt) | 实际运行标准输出，含版本、输入、结果和断言 | 原创合成数据与输出拟按 CC BY 4.0；投稿人已同意公开及对应许可 |
| [preview-check.md](evidence/preview-check.md) | 草稿互动与分享检查记录 | 拟按项目代码与文档许可 MITNC-1.0；投稿人已同意公开及对应许可 |
| [share-card.txt](evidence/share-card.txt) | 草稿卡复制文案 | 拟按项目代码与文档许可 MITNC-1.0；投稿人已同意公开及对应许可 |

没有附论文原文、原图、第三方完整代码或受限数据；所有示例均为本次新构造。使用 ChatGPT（GPT-6.2）辅助查重、公式推导、代码核查、程序编写和草拟；AI 自查不是独立人工复核。投稿人已明确同意公开本次正文及附件、接受项目对应许可，并确认不存在与本论文的利益冲突；本次技术核查由 AI 完成，投稿人未进行独立人工科学复核，不声称逐字人工复查。官方 React/json-render 预览、原生剪贴板和完整仓库测试尚未完成，具体见互动检查记录。本稿仅以 Draft PR 提交，交维护者复核，维护者负责证据编号与评级。
