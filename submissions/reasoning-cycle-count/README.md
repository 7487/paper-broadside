# 新主张 · https://papers.nips.cc/paper_files/paper/2025/file/147521db4d049c75cf18d9ff96bf68f5-Paper-Conference.pdf

## 一句话标题

构造同一条推理路径，按正文计 2 次，按附录及公开函数计 1 次

## 一分钟读懂

模型在推理时会不会反复走回同一步？Topology of Reasoning 把相似步骤归为同一节点。正文看哪个节点被反复访问的次数最多。附录示例和公开函数只数最先重复的那个节点。用六步就能构造出两种规则答案不同的路径。要看这处差异对图 5 有多大影响，还得拿到原始路径。

## 原说法

第 4 页把循环次数定义为任一节点的最大重访次数，排除自环与相邻重复。第 20 页附录 C 只数首先重复的节点。第 6 页图 5(a) 比较模型的循环次数分布。

## 动手核对

写下 0→1→0→1→2→1。首次出现不算重访。分别数一数节点 0 和节点 1 的重访次数。取两者较大值，再只看最先重复的节点。再把最后的 1 换成 0，两个答案各是多少？

## 核对结果

原路径中节点 0 先重复，只重访 1 次。节点 1 重访 2 次。按正文取最大值得 2，按附录复算和实跑公开函数都得 1。把末尾换成 0 后，两边都得 2。两条都是构造输入。

## 证据边界

公开函数和论文都能判断这两条路径出现过循环。出图可能用了另一版代码。要判断分布和模型排序是否受影响，需要生成图 5 的版本与逐样本路径。

## 来源定位

https://papers.nips.cc/paper_files/paper/2025/file/147521db4d049c75cf18d9ff96bf68f5-Paper-Conference.pdf#page=4 NeurIPS 2025 第 4 页 Cycles 段、第 6 页图 5(a) 和第 20 页附录 C。 https://github.com/gouki510/Topology_of_Reasoning/blob/5bd287dd82e4a7c28cda10a0ae4172658a244c01/src/utils.py#L253-L272 计数逻辑。

## 调查记录

### 核对对象

[Topology of Reasoning: Understanding Large Reasoning Models through Reasoning Graph Properties](https://papers.nips.cc/paper_files/paper/2025/file/147521db4d049c75cf18d9ff96bf68f5-Paper-Conference.pdf#page=4) 的第 4 页给定义，第 6 页[图 5(a)](https://papers.nips.cc/paper_files/paper/2025/file/147521db4d049c75cf18d9ff96bf68f5-Paper-Conference.pdf#page=6) 展示分布。本次只检验计数规则。若只判断有没有循环，两种规则对这里的示例给出相同答案。

[第 20 页附录 C](https://papers.nips.cc/paper_files/paper/2025/file/147521db4d049c75cf18d9ff96bf68f5-Paper-Conference.pdf#page=20) 的示意代码在遇到首个重复节点时计算它的出现次数减一，随即退出查找。下列输入都没有相邻重复，附录在这些输入上与公开函数一致。

[公开函数](https://github.com/gouki510/Topology_of_Reasoning/blob/5bd287dd82e4a7c28cda10a0ae4172658a244c01/src/utils.py#L253-L272) 从前往后扫描路径，首次遇到非相邻重访时记下该节点并停止搜索。之后它只对这个节点计数。仓库的 [README](https://github.com/gouki510/Topology_of_Reasoning/blob/5bd287dd82e4a7c28cda10a0ae4172658a244c01/README.md) 指向生成脚本。[调用处](https://github.com/gouki510/Topology_of_Reasoning/blob/5bd287dd82e4a7c28cda10a0ae4172658a244c01/src/cluster_steps_generated.py#L382-L397) 把节点序列和步间距离交给 analyze_graph_v2。原仓库的 [Issue #1](https://github.com/gouki510/Topology_of_Reasoning/issues/1) 讨论返回值数量。本稿只核函数第二个返回值的含义，不就接口另提主张。

### 复算与对照

在本稿目录运行 `python3 -I evidence/check.py` 可比较两种规则。要对照原函数，从上面的固定提交取得完整的 src/utils.py，保存为当前目录的 utils.py，再运行 `python3 -I evidence/check.py utils.py`。脚本先核文件校验值，再单独加载第 231–336 行的函数。相邻距离均设为 1，计数分支不读取距离。

用三种节点枚举相邻不同的序列。长度 2 到 5 全部一致。长度 6 有 6/96 条不同，长度 7 有 36/192 条不同。实际运行的原函数与附件对其计数规则的复算逐条一致。这里的比例只针对所列枚举空间。没有运行模型、聚类或整条出图流程。若提供原分析版本，可以用真实路径逐条比较。

### 证据和披露

OpenAI Codex（GPT-6）协助核对来源和起草文稿，也编写并运行了复算程序，在本地操作了互动卡。论文和作者代码来自同一项研究。只对构造路径调用了指定版本的函数。投稿人无相关利益关系。本稿证据暂列 E2。

唯一附件是为本次核对编写的 [复算程序](evidence/check.py)。程序离线运行。论文和第三方文件只给公开链接，保留原许可。原创文稿与代码按 MITNC-1.0（No Claude）授权，原创数据按 CC BY 4.0 授权。
