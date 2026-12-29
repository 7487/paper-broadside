# HeRo（DAC 2026 / `arXiv:2603.01661v2`）：图 5–6 按延迟柱矢量读数之比无法还原同图加速比红线

## 对象与版本
- **论文**：Maoliang Li, Jiayu Chen, Zihao Zheng, Ziqian Li, Xinhao Sun, Guojie Luo, Chenchen Liu, Xiang Chen, *HeRo: Adaptive Orchestration of Agentic RAG on Heterogeneous Mobile SoC*（DAC 2026 登记题名：*HeRo: Adaptive Orchestration of Retrieval-Augmented Generation on Heterogeneous Mobile SoC*，DOI `10.1145/3770743.3804310`）
- **核查版本与来源区分**：
  - `arXiv:2603.01661v2`（https://arxiv.org/abs/2603.01661v2 ，7 页，标明 `Will appear in DAC'2026, Camera Ready`）；
  - 作者合作者主页公开的 DAC 2026 稿件（https://zhengzihaopku.github.io/files/DAC_2026_HeRo/HeRo.pdf ）：已核对与 `arXiv:2603.01661v2` 字节完全一致（完整 MD5：`5608901fb9a9b64d3d402c3e93429067`）。
  - 注：尚未下载 ACM Digital Library 付费出版商版本，本观察仅适用于上述公开 PDF 版本。
- **核心核查位置**：Abstract（p. 1）、Sec. 6.1 `Metric.`（p. 5）、Sec. 6.2 `End-to-End Speedup.`（p. 5–6）、Fig. 5 & Fig. 6（p. 6）

## 可核查观察
使用 `PyMuPDF` 提取公开 PDF 第 6 页 Fig. 5 与 Fig. 6 的原始矢量矩形与网格线坐标，并按各子图左纵轴（`Latency (s)`）与右纵轴（`Speedup`）刻度网格做线性标定（见附件 `evidence/verify_hero_vectors.py` 与 `evidence/verify_output.txt`）。图例标出四根延迟柱为 `Llamacpp-GPU`、`Powerserve-NPU`、`Ayo-like Schedule`、`HeRo`，Sec. 6.2 将最高加速比描述为 *"up to 10.94× improvement over the GPU-only execution"*。按图中 `Llamacpp-GPU` 与 `HeRo` 两根延迟柱之比复算，无法还原同图叠加的红色加速比折线：

1. **正文报告的最高加速比 `10.94×`（Fig. 5 `Workflow 2@8Gen3`, `WikiMultihop`）**：
   - 目视原图与矢量坐标均确认该组蓝色 `Llamacpp-GPU` 柱子**未截顶**（顶部无数字标注且低于图框上沿），按左轴网格线标定读数为 `GPU = 31.05 s`、`HeRo = 7.21 s`，两根延迟柱直接比值仅为 **`4.30×`**（即使按距基线像素高度比 `z0` 亦仅为 `4.94×`）。
   - 然而，同组上方红色三角标记按右轴网格线标定读数为 **`10.93×`**（对应正文 *"up to 10.94×"*）。对比同子图左侧相邻的 `Truthful` 组（`GPU = 26.56 s`, `HeRo = 2.73 s`, 柱比 `9.72×`, 红标 `9.42×`），到 `WikiMultihop` 时 `HeRo` 柱读数升至 `2.64×` 而 `GPU` 柱仅升至 `1.17×`，红色加速比折线反向上升至 `10.93×`。
2. **Fig. 5 `Workflow 3@8Gen3`（含两根截顶柱人工替换标注值重算）与 `Workflow 3@8Gen4`**：
   - 两个子图左轴刻度为 `15–40`（柱底基线位于 `~11.09–11.21 s`，非零起点）。
   - 对 `WF3@8Gen3` 中 `Hotpot` 与 `WikiMultihop` 两根超出上界的蓝柱，脚本直接按柱顶坐标标定的截顶处读数为 `43.34 s` 与 `43.06 s`；图上在该两根柱顶明确印有标注值 **`47`** 与 **`49`**（表明左轴 `15–40` 确为秒数刻度）。附件脚本中已单独列出人工代入标注值 `47 s`、`49 s` 的重算步骤：`Hotpot` 为 `47 / 13.45 = 3.49×`（红标 `8.31×`）、`WikiMultihop` 为 `49 / 12.65 = 3.87×`（红标 `10.66×`）。
   - 同子图未截顶的 `FinqaBench`（`38.32 / 13.00 = 2.95×` vs 红标 `10.28×`）、`Truthful`（`39.17 / 13.10 = 2.99×` vs 红标 `10.24×`），以及 `WF3@8Gen4` 全部四组未截顶数据（柱比 `2.51×–3.09×` vs 红标 `8.05×–10.09×`），同样无法由两根延迟柱之比还原红线。

## 反证、替代解释与待确认项
- **替代解释 1（加速比聚合口径不同）**：Sec. 6.1 `Metric.` 说明论文以查询平均端到端延迟为主指标并剔除异常过短或过长轨迹（*"we remove traces with abnormally short or long latencies"*）。若红线实际绘制的是**逐查询加速比的算术平均**（$\frac{1}{N}\sum_i (T_{\text{GPU},i}/T_{\text{HeRo},i})$）而非两根均值延迟柱之比（$\bar{T}_{\text{GPU}}/\bar{T}_{\text{HeRo}}$），在单查询延迟分布极度偏斜或两处采用不同异常值过滤时，两者数值可能分离。
- **替代解释 2（绘图脚本错误或截断基线偏移）**：在 `WF3` 中，若按减去柱底基线偏移的像素高度比（`z0`）计算，柱高比会放大至 `11.1×–24.1×`，仍与红线（`8.05×–10.66×`）不匹配，且 `WF2@8Gen3 WikiMultihop` 无论是否去偏移（`4.30×` / `4.94×`）均远低于红线 `10.93×`。也可能是绘图时红线与柱状图引用了不同版本的实验表或错位数组。
- **待确认项与修正条件**：需作者澄清（1）红线的精确比较对象与数学定义（均值之比 vs 逐查询比值平均），（2）Fig. 5–6 柱状图与红线是否使用完全相同的样本筛选集合，以及（3）公开各子图原始数值表与绘图脚本。若原始数据证实红线与柱状图采用不同但合理的定义，应补充图注说明并据此修订本记录。
- **范围说明**：本投稿仅聚焦 Fig. 5–6 延迟柱读数与同图加速比红线无法相互还原这一单一问题；初稿中提及的 Table 3 单样本消融、Eq. (5) 与 Algorithm 1 已按单问题聚焦原则移出本 PR。

## 证据附件、授权与复核方式
- [evidence/verify_hero_vectors.py](evidence/verify_hero_vectors.py)：对公开 `arXiv:2603.01661v2` PDF 第 6 页做矢量坐标标定，并显式输出 `WF3@8Gen3` 两根截顶柱（脚本读数 `43.34 / 43.06` 替换为图上印字 `47 / 49`）的重算步骤（在本项目中按 `MITNC-1.0` 授权，需 `pymupdf`）。
- [evidence/verify_output.txt](evidence/verify_output.txt)：脚本在公开 `arXiv:2603.01661v2` PDF 上的完整实测输出（按 `CC BY 4.0` 授权）。
- **AI 参与与局限披露**：由 AI 辅助（Codex CLI）完成 PDF 矢量提取、放大目视核对与脚本撰写；未获取论文未公开源码与原始测量日志，未核对 ACM DL 出版商版 PDF，不推断个人动机。操作者已核对完整内容与附件并同意公开；无利益冲突。
