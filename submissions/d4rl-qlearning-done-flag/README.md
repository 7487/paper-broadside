# 新主张 · D4RL `qlearning_dataset` 超时终止标记

## 一句话标题

D4RL 转换器把超时末步保留却不置为终止

## 一分钟读懂

D4RL 为离线强化学习提供公开数据和转换工具。`terminate_on_end=True` 的说明承诺保留每段轨迹最后一步并置 `done=True`。固定代码遇到只有 `timeouts[i]` 的末步时，确实保留了样本，却仍把原始 `terminals[i]=False` 写入结果。最小复现得到三条样本而末项仍为 False。它会让下游 Q 学习把时间上限误当成可继续估值，影响范围限于调用此转换器的流程。

## 原说法

D4RL 论文 v4 第 5 节把离线数据与评测环境作为公开基准。官方函数文档写明，`terminate_on_end=True` 会把轨迹最后一步设为 `done=True`。

## 动手核对

在投稿目录运行 `python3 evidence/verify_d4rl_qlearning_dataset.py --upstream <UPSTREAM_ROOT>/d4rl/__init__.py`，用第 3 条超时记录对比 `terminate_on_end=True` 输出与文档预期 `[False, False, True]`。

## 核对结果

上游函数实际返回 `[False, False, False]`。正常终止分支和 `terminate_on_end=False` 的跳过分支均按预期运行。结果来自固定提交的实际执行，不是改写代码后的模拟。

## 证据边界

这证明转换函数的超时标记与自身文档不一致。没有重跑论文表 2、表 3，也没有把该局部缺陷外推为 D4RL 榜单或算法排名变化。需逐一核对调用方是否传入 `terminate_on_end=True`。

## 来源定位

https://arxiv.org/abs/2004.07219v4 论文 v4 第 5 节第 5–6 页、附录 A 表 1 第 13 页、附录 B 表 2 第 15 页和表 3 第 16 页；https://github.com/Farama-Foundation/D4RL/blob/89141a689b0353b0dac3da5cba60da4b1b16254d/d4rl/__init__.py 固定提交，`qlearning_dataset` 第 69–139 行，文档第 79–81 行、分支第 116–131 行。

## 调查记录

### 固定材料与执行

论文 PDF v4（arXiv:2004.07219v4，2021-02-06）SHA-256 为 `8a7b164dda59674366520aabbd6717b1049b489af383cb9b17b505b861799f5f`。代码固定提交 `89141a689b0353b0dac3da5cba60da4b1b16254d`，`d4rl/__init__.py` SHA-256 为 `e9ecb8876c592bd94af05ba206be960b8bf51652215acb47ee5859ef30ceb01a`。论文链接、PDF 链接、GitHub `/blob/` 链接和 raw 链接均返回 HTTP 200，记录见 `evidence/source-http-check.txt`。

见证脚本只用 Python 标准库。命令在 `<UPSTREAM_ROOT>` 所指的固定代码目录执行：

```text
python3 <STAGING_ROOT>/evidence/verify_d4rl_qlearning_dataset.py --upstream <UPSTREAM_ROOT>/d4rl/__init__.py
```

脚本先校验 SHA-256，再用 AST 从外部文件取出并执行真实 `qlearning_dataset` 函数。它用标准库小型对象提供 `shape`、`astype` 和 `array` 所需接口，没有复制上游源码，也没有导入 numpy。

### 实跑结果

| 分支 | 输入 | 实际输出 | 结论 |
| --- | --- | --- | --- |
| `terminal_control` | 无 `timeouts`，第二条 `terminals=True` | `[False, True, False]` | 对照通过 |
| `timeout_skip` | 第三条超时，`terminate_on_end=False` | `[False, False]` | 跳过分支通过 |
| `timeout_keep_counterexample` | 第三条超时，`terminate_on_end=True` | `[False, False, False]` | 与文档 `[False, False, True]` 不符 |
| `implicit_timeout_skip` | 无 `timeouts`，按最大步数判断 | `[False, False]` | 回退分支通过 |
| `one_record_boundary` | 仅一条记录 | `[]` | `range(N-1)` 边界如实记录 |

原样日志在 `evidence/upstream-run.log`，结构化结果在 `evidence/results.json`。

### 代码路径与替代解释

第 124–125 行遇到 `done_bool or final_timestep` 只重置 `episode_step`。第 131 行始终追加 `done_bool`，因此显式超时不能变成终止标记。若调用方故意把 timeout 当作可自举的截断而非终止，仍需说明它与函数参数文档不一致，且本证据不判断该调用方的算法设计。`terminate_on_end=False` 的跳过分支和真实 terminal 分支均已对照，排除了把所有末步都误标为 done 的解释。

### 查重、许可与 AI 参与

四重查重命令与原样输出见 `evidence/dedup-proof.txt`。本地 cases、submissions、在线 `registry.json` 和全部 GitHub PR 标题均对 `D4RL`、`qlearning_dataset`、`terminate_on_end` 零命中。原创代码与文档（本 README、脚本、文本和 Markdown）采用 `MITNC-1.0 (No Claude)`。原创结构化数据采用 `CC BY 4.0`，依据 `DATA-LICENSE.md`。第三方论文、代码和数据只保留固定 HTTPS 链接与 SHA-256，不重新授权。调查由 Codex GPT-6.3 Astra 完成，未使用 Claude。

### 附件清单

- `evidence/verify_d4rl_qlearning_dataset.py`：标准库见证脚本，读取固定上游文件并执行函数。
- `evidence/upstream-run.log`：见证脚本原样标准输出。
- `evidence/results.json`：实跑结果的结构化副本，CC BY 4.0。
- `evidence/source-http-check.txt`：论文与固定代码链接的 HTTP 状态检查。
- `evidence/sources.json`：来源、版本、页码、代码行和双许可声明，CC BY 4.0；第三方材料不重新授权。
- `evidence/word-counts.json`：八段正文的含空格字符数，CC BY 4.0。
- `evidence/dedup-proof.txt`：四重查重命令和输出。
- `evidence/LICENSE.txt`：原创代码文档与原创数据的许可边界。
- `evidence/share-card.txt`：遮蔽论文名和方法名后的独立分享文案。
- `evidence/interactive-card-record.md`：本地 Astro `/contribute/` 三步互动实测与遮蔽名称可读性复核记录。
- `evidence/manifest.sha256`：除本文件外全部 evidence 文件的自排除 SHA-256 清单。
- `evidence/repo-test-note.txt`：仓库只读测试结果与基线失败说明。

仓库只读测试中，`npm test` 的 107 项里有 1 项既有 CLI 集成测试因解析空 JSON 失败；单独运行的 82 项核心测试与仓库检查通过，详见 `evidence/repo-test-note.txt`。本目录没有复制论文 PDF、上游源码或第三方数据。
