# 新主张 · OmniAnomaly 的 point-adjust 回填漏掉首点索引 0

## 一句话标题

OmniAnomaly 异常段回填循环漏掉索引 0，首点异常永远不被回填

## 一分钟读懂

OmniAnomaly 第 6 页 §5.1 定义 point-adjust：连续异常段检出任一点，该段全部观测都算检出。但固定代码 `adjust_predicts` 第 59 行写成 `range(i, 0, -1)`，Python 中停在索引 1、永不访问索引 0。标准库 AST 实跑两步异常第 2 步命中：起点为 1 得 F1=1.00，起点为 0 却漏掉首点只得 F1=0.67。仅证代码边界缺陷，不外推主表。

## 原说法

论文第 6 页 §5.1 写明：对于真实连续异常段中的任意观测，只要有一点被检出，就认为该段被正确检出，且该段内全部观测均视为正确检出异常（point-adjust）。

## 动手核对

在投稿目录运行 `python3 evidence/verify_adjust_index_zero.py --upstream <UPSTREAM_ROOT>/omni_anomaly/eval_methods.py`，以阈值 `0.10` 对比起点 `t=0`（`[1,1]`）与平移起点 `t=1`（`[0,1,1]`）两组末点命中输入。

## 核对结果

上游 `adjust_predicts` 对起点 `t=1` 回填为 `[False, True, True]`（F1 `0.99999`、召回 `1.0`）；对起点 `t=0` 漏掉索引 0，仅得 `[False, True]`（F1 `0.666658`、召回 `0.5`、延迟 `0.0`）。3 点段 `[1,1,1]` 同样漏掉索引 0。

## 证据边界

这证明固定实现在“异常段始于测试序列索引 0 且首点未被直接命中”时违反论文 §5.1 的整段回填定义。若实际测试集首点不是异常、或首点本身即被直接触发，结果不受该行影响；未核查全部公开数据集标签起点，不外推论文表 2 分数或排名变化。

## 来源定位

https://netman.aiops.org/wp-content/uploads/2019/08/OmniAnomaly_camera-ready.pdf#page=6 论文 PDF 第 6 页 §5.1 point-adjust 定义（KDD 2019，DOI https://doi.org/10.1145/3292500.3330672）；https://github.com/NetManAIOps/OmniAnomaly/blob/7fb0e0acf89ea49908896bcc9f9e80fcfff6baf4/omni_anomaly/eval_methods.py#L25-L73 固定提交第 59 行 `range(i, 0, -1)`。哈希见 `evidence/sources.json`。

## 调查记录

### 目标、版本与代码路径

核查对象为 Su 等人发表于 KDD 2019 的 *Robust Anomaly Detection for Multivariate Time Series through Stochastic Recurrent Neural Network*（OmniAnomaly）。公开 camera-ready PDF（SHA-256 `e09319f9f62505d6b49497484c9c2dd599e94d7bd484704d867c6bdb8f8652b3`）第 6 页 §5.1 明确定义：连续异常段内任一点被检出，则该段内全部观测均视为正确检出。

官方仓库固定提交 `7fb0e0acf89ea49908896bcc9f9e80fcfff6baf4` 的 `omni_anomaly/eval_methods.py`（SHA-256 `814b5649e74cf5b8d256b3967f61fb90ffc29bee9523c75e79abc11be7396bd3`）中，`adjust_predicts`（第 25–73 行）被 `calc_seq`、`bf_search` 与 `pot_eval` 共同调用（入口见 `main.py` 第 160–185 行）。第 55–69 行在 `actual[i] and predict[i] and not anomaly_state` 时向前扫描同段未检出点，但第 59 行写成 `for j in range(i, 0, -1):`。Python 的 `range(i, 0, -1)` 不含终止值 `0`，因此当异常段始于索引 `0` 且索引 `0` 未被直接检出时，索引 `0` 永远不会被回填，且 `latency` 也会少计 1 步。

### 实跑方法与结果

`evidence/verify_adjust_index_zero.py` 仅使用 Python 标准库，先校验外部固定文件的 SHA-256，再用 AST 动态加载并执行上游真实 `adjust_predicts` 与 `calc_point2point`（不复制上游源码）。运行目录可为投稿根目录，命令如下：

```sh
python3 evidence/verify_adjust_index_zero.py --upstream <UPSTREAM_ROOT>/omni_anomaly/eval_methods.py --json-out evidence/results.json
```

| 情形 | 输入标签 / 分数 | 上游输出 | 论文定义对照 | 上游 F1 / 召回 | 对照 F1 / 召回 |
| --- | --- | --- | --- | --- | --- |
| 起点 `t=0` 两点段，末点命中 | `[1,1]` / `[0.20,0.05]` | `[False, True]` | `[True, True]` | 0.666658 / 0.5 | 0.99999 / 1.0 |
| 起点 `t=1` 平移对照，末点命中 | `[0,1,1]` / `[0.20,0.20,0.05]` | `[False, True, True]` | `[False, True, True]` | 0.99999 / 1.0 | 0.99999 / 1.0 |
| 起点 `t=0` 三点段，末点命中 | `[1,1,1]` / `[0.20,0.20,0.05]` | `[False, True, True]` | `[True, True, True]` | 0.799992 / 0.666664 | 0.999993 / 1.0 |
| 起点 `t=0` 首点直接命中（前向填充对照） | `[1,1]` / `[0.05,0.20]` | `[True, True]` | `[True, True]` | 0.99999 / 1.0 | 0.99999 / 1.0 |
| 无异常正常对照 | `[0,0]` / `[0.20,0.20]` | `[False, False]` | `[False, False]` | 0.0 / 0.0 | 0.0 / 0.0 |
| 恰等于阈值边界（严格 `<`） | `[1,1]` / `[0.10,0.10]` | `[False, False]` | `[False, False]` | 0.0 / 0.0 | 0.0 / 0.0 |

同时已核验 `calc_latency=False`、`pred` 外部覆盖分支与长度不等 `ValueError` 守卫，并用真实 NumPy 数组交叉复核一致；完整输出见 [`evidence/results.json`](evidence/results.json) 与 [`evidence/verify_output.txt`](evidence/verify_output.txt)。

### 反向核查与替代解释

平移对照（起点 `t=1`）和首点直接命中对照（起点 `t=0`、第 0 点直接命中）均与论文定义一致，排除了算术或数组桩导致的普遍偏差，确认差异唯一来自第 59 行 `range(i, 0, -1)` 遗漏 `j=0`。若所测数据集中不存在始于索引 0 的异常段，或索引 0 恰好被阈值直接检出，则本行不会改变指标数值；本稿未遍历 SMD/SMAP/MSL 全部测试集，不据此修改论文表 2 分数或排名。

### 查重、许可与 AI 参与

四重查重（本地 cases/submissions、在线根路径 `registry.json` 与全量 PR 列表）均零命中，命令与原样输出见 [`evidence/dedup-proof.txt`](evidence/dedup-proof.txt)。原创代码与文档采用 `MITNC-1.0 (No Claude)`，原创结构化元数据 JSON（`results.json`、`sources.json`、`word-counts.json`）采用 `CC BY 4.0`（见 `DATA-LICENSE.md`），第三方论文与代码仅保留固定 HTTPS 链接与 SHA-256 哈希，不重新授权。本调查由 Codex GPT-6.3 Astra 完成，未使用 Claude；本地 Astro `/contribute/` 三步互动与复制卡实测已记录在 [`evidence/interactive-card-record.md`](evidence/interactive-card-record.md)。

### 附件清单

- `evidence/verify_adjust_index_zero.py`：标准库 AST 见证脚本（MITNC-1.0）。
- `evidence/results.json`：6 组对照与 3 组附加分支的结构化实测结果（CC BY 4.0）。
- `evidence/verify_output.txt`：实跑原样输出（MITNC-1.0）。
- `evidence/dedup-proof.txt`：四重查重命令与原样输出（MITNC-1.0）。
- `evidence/sources.json`：固定来源 URL、页码、代码行号、SHA-256 与双许可声明（CC BY 4.0）。
- `evidence/http-proof.txt`：固定来源 URL 的 HTTP 200 核验记录（MITNC-1.0）。
- `evidence/word-counts.json`：八段标题与含空格字符数上限校验结果（CC BY 4.0）。
- `evidence/LICENSE.txt`：双许可拆分与第三方材料边界（MITNC-1.0）。
- `evidence/share-card.txt`：本地 Astro 互动页实测复制的独立分享卡（MITNC-1.0）。
- `evidence/interactive-card-record.md`：本地 Astro `/contribute/` 三步互动实测与遮蔽可读性复核记录（MITNC-1.0）。
