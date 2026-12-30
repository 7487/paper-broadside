# 一手来源、附件出处与核验命令索引

所有在线核验均基于 `2026-12-30`（UTC）可公开访问的一手来源。

- 论文 `arXiv:2402.14008v1/v2` 采用 `arXiv` **nonexclusive-distrib/1.0** 许可：本文件**不包含**任何论文正文原文摘录，仅记录版本信息与结构化定位。
- 官方代码仓库 `OpenBMB/OlympiadBench` 采用 **`MIT License`**（`Copyright (c) 2024 OpenBMB`）。
- Hugging Face 数据集 `Hothan/OlympiadBench` 采用 **`Apache-2.0`**（`cardData.license = apache-2.0`）：[`./affected_items.csv`](./affected_items.csv) 仅记录 `8` 条最小结构化元数据字段（无完整题干文本）。

## 1. 论文（arXiv，`nonexclusive-distrib/1.0`）

| 标识 | 标题与版本 | 提交/修订时间（UTC） | 固定链接 | 许可 | 说明（零原文摘录） |
|---|---|---|---|---|---|
| `arXiv:2402.14008v1` | *OlympiadBench: A Challenging Benchmark for Promoting AGI with Olympiad-Level Bilingual Multimodal Scientific Problems*（Chaoqun He 等 14 人；ACL 2024 Main） | `2024-02-21T18:49:26Z` | https://arxiv.org/abs/2402.14008v1 | `nonexclusive-distrib/1.0` | 历史版本 `v1`。 |
| `arXiv:2402.14008v2` | 同上（最新 `v2`） | `2024-06-06T13:19:44Z` | https://arxiv.org/abs/2402.14008v2 | `nonexclusive-distrib/1.0` | 基准主论文；仓库 `inference/readme.md` L4 将论文实验结果关联至 `inference/` 目录下评测代码（并指引运行 `python judge.py`）。 |

## 2. 官方代码仓库（`OpenBMB/OlympiadBench`，`MIT License`）

- 固定 `main` HEAD SHA：`ba5b26a7e2849940b598a9159c1190daa2b9175f`（`2025-06-08`）。

| 文件与行号 | 固定链接 | 核验要点（中文概述） |
|---|---|---|
| `LICENSE` L1–L3 | https://github.com/OpenBMB/OlympiadBench/blob/ba5b26a7e2849940b598a9159c1190daa2b9175f/LICENSE | `MIT License`，`Copyright (c) 2024 OpenBMB`。 |
| `inference/readme.md` L4, L16–L20, L28–L32 | https://github.com/OpenBMB/OlympiadBench/blob/ba5b26a7e2849940b598a9159c1190daa2b9175f/inference/readme.md#L4-L32 | 中文转述：说明 `inference/code` 为论文实验所用的评测代码，并指引用户在模型推理后执行 `python judge.py` 与 `python calculate_accuracy.py`（发布时仅微调部分提示词）。 |
| `README.md` L74 | https://github.com/OpenBMB/OlympiadBench/blob/ba5b26a7e2849940b598a9159c1190daa2b9175f/README.md#L74 | 另行链接独立的 `eval/auto_scoring_judge.py` 自动化判分脚本。 |
| `inference/judge.py` L78, L84, L87, L89 | https://github.com/OpenBMB/OlympiadBench/blob/ba5b26a7e2849940b598a9159c1190daa2b9175f/inference/judge.py#L76-L90 | 全部 4 处调用均反转传入 `(model_answer, question['final_answer'][0], ...)`，与 `MathJudger.judge` 约定相反（其中 L84 传入多答案容差列表 `precisions`）。 |
| `inference/code/math_judger.py` L67–L69, L101–L109, L170–L189, L455 | https://github.com/OpenBMB/OlympiadBench/blob/ba5b26a7e2849940b598a9159c1190daa2b9175f/inference/code/math_judger.py#L67-L115 | L68 注释默认 `expression1` 为标准答案；L102 按 `idx` 将 `precision[idx]` 绑定至 `temp_list1[idx]`；L109 `precision.remove(self.precision)` 原地修改调用方列表；L170–L189 `numerical_equal` 默认 `include_percentage=True`（接受 `reference/100` 与 `reference*100`，绝对容差为 `self.precision * 1.01`）；L455 自测调用按 `(ground_truth, model_output, precision)` 传参。 |
| `eval/auto_scoring_judge.py` L378 | https://github.com/OpenBMB/OlympiadBench/blob/ba5b26a7e2849940b598a9159c1190daa2b9175f/eval/auto_scoring_judge.py#L373-L381 | 按正确顺序 `scorer.judge(ground_truth, model_output, precision)` 调用。 |

## 3. 数据集与上游公开披露（`parents`/`group`）

| 类型 | 链接 | 时间（UTC） / 许可 | 说明 |
|---|---|---|---|
| HF 数据集 `Hothan/OlympiadBench` | https://huggingface.co/datasets/Hothan/OlympiadBench | `Apache-2.0` | 经 `repro_judge_arg_swap.py --scan-hf` 复核扫描全部 5 个纯文本 `OE_TO_*` 划分（共 `2,673` 行）：在已扫描的 `2,673` 道纯文本开放题中，发现 `8` 道具有不等分项容差标注的候选题目（`OE_TO_physics_en_COMP` `7/236`：`1066, 1073, 1214, 1215, 1350, 1354, 1482`；`OE_TO_maths_zh_COMP` `1/408`：`356`；其余 3 个划分 `115 + 674 + 1,240` 为 `0`）。其中 `1` 道（`id=1350`）已用于构造可复现的双向判分差异；尚未逐题证明其余题目均实际发生误判。5 个多模态 `OE_MM_*` 划分因 HTTP 429 **未**扫描。 |
| Issue `#20` | https://github.com/OpenBMB/OlympiadBench/issues/20 | `2026-11-02T16:08:17Z`（`OPEN`，0 评论） | `@damienen` 先期公开报告 `inference/judge.py` 参数顺序反转（无修复 PR）。 |
| Issue `#21` | https://github.com/OpenBMB/OlympiadBench/issues/21 | `OPEN` | 同作者 `@damienen` 另行报告元组/区间维度相关问题。 |
| Issue `#10` | https://github.com/OpenBMB/OlympiadBench/issues/10 | `2024-10-10`（`OPEN`，0 评论） | 询问 `eval/auto_scoring_judge.py` 与 `inference/judge.py` 的差异。 |

## 4. 附件来源与许可说明表

| 附件（相对路径） | 来源 | 用途 | 许可与公开范围 | 核验命令 |
|---|---|---|---|---|
| [`./repro_judge_arg_swap.py`](./repro_judge_arg_swap.py) | 原创 Python 3 纯标准库脚本；最小逻辑镜像参考 `OpenBMB/OlympiadBench`（`MIT`） | 离线镜像与内容级 CSV 校验；`--fetch` 运行数值路径隔离模式（桩模块屏蔽 `sympy`）；`--fetch --real-sympy` 运行真实 `sympy`/`antlr4` 未修改 `MathJudger`；`--scan-hf` 复扫 5 个 `OE_TO_*` 划分（零 `assert`，兼容 `python3 -O`） | 原创脚本拟按 `MITNC-1.0 (No Claude)` 贡献；参考逻辑归属 `OpenBMB/OlympiadBench`（`MIT License`） | 见第 5 节 |
| [`./affected_items.csv`](./affected_items.csv) | 经 HF `datasets-server` API 从 `Hothan/OlympiadBench`（`Apache-2.0`）程序化提取 | 列出 5 个纯文本 `OE_TO_*` 划分检出的 `8` 道不等分项容差候选题目的最小元数据（无完整题干） | 原创结构化整理（拟按 `CC BY 4.0` 贡献）；上游数据归属 `Apache-2.0` | 见第 5 节 |
| [`./sources.md`](./sources.md) | 原创索引与简短中文概述 | 固定 URL、UTC 时间戳、许可边界、先期披露与复核命令 | 原创说明文档（拟按 `MITNC-1.0 (No Claude)` 贡献） | 见第 5 节 |

## 5. 独立复核命令

```bash
# 1. 离线最小镜像与内容级 CSV 校验（默认），以及联网隔离数值路径模式（--fetch）；兼容 python3 -O
python3 ./evidence/repro_judge_arg_swap.py
python3 -O ./evidence/repro_judge_arg_swap.py
python3 ./evidence/repro_judge_arg_swap.py --fetch
python3 -O ./evidence/repro_judge_arg_swap.py --fetch

# 2. 使用真实 sympy + antlr4-python3-runtime 运行未修改 MathJudger（零 monkey-patch）
python3 -m venv /tmp/ob_venv
/tmp/ob_venv/bin/pip install 'sympy==1.14.0' 'antlr4-python3-runtime==4.11.1'
/tmp/ob_venv/bin/python ./evidence/repro_judge_arg_swap.py --fetch --real-sympy

# 3. 在线重扫全部 5 个 OE_TO_* 划分（2,673 行）并与 affected_items.csv 逐项核对
python3 ./evidence/repro_judge_arg_swap.py --scan-hf

# 4. 校验 affected_items.csv（预期 8 行 × 8 列，拒绝 None 键、None 值与空字符串，不使用 assert）
python3 -c "import csv, sys; r=list(csv.DictReader(open('./evidence/affected_items.csv', encoding='utf-8', newline=''))); sys.exit('CSV CHECK FAILED') if len(r)!=8 or any(None in x or len(x)!=8 or any(v is None or v=='' for v in x.values()) for x in r) else print('CSV OK:', len(r))"

# 5. 直接查看固定 commit 的调用差异（L84 vs L378 / L455）与 L68/L109/L170-189
curl -sSL https://raw.githubusercontent.com/OpenBMB/OlympiadBench/ba5b26a7e2849940b598a9159c1190daa2b9175f/inference/judge.py | nl -ba | sed -n '76,90p'
curl -sSL https://raw.githubusercontent.com/OpenBMB/OlympiadBench/ba5b26a7e2849940b598a9159c1190daa2b9175f/inference/code/math_judger.py | nl -ba | sed -n '67,69p;101,110p;170,189p;453,457p'
curl -sSL https://raw.githubusercontent.com/OpenBMB/OlympiadBench/ba5b26a7e2849940b598a9159c1190daa2b9175f/eval/auto_scoring_judge.py | nl -ba | sed -n '373,380p'
```
