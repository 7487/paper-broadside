# 论文 §3 的 balanced success 判据缺少公开评估代码强制要求的「捕获点在足底支撑凸包内」条件

## 对象与查重

- 论文：Singh, Ashtekar, Dutta, *Natural Sit-to-Stand Motion Synthesis For Humanoids via Guided Assistance Curricula and Staged Rewards*，arXiv:2608.20823v1（2026-08-21 提交），§3 *Results and Discussion* 判据段。固定链接：[abs](https://arxiv.org/abs/2608.20823v1) · [HTML](https://arxiv.org/html/2608.20823v1)
- 对照代码：作者公开仓库 `meetpal644/Sit-to-Stand-Motion-Synthesis-For-Humanoids`，固定提交 `3dddc2d24f80db10464195f47725c49b751e102a`（2026-07-02）：
  - [`g1_sit_eval.py`](https://github.com/meetpal644/Sit-to-Stand-Motion-Synthesis-For-Humanoids/blob/3dddc2d24f80db10464195f47725c49b751e102a/g1_sit_eval.py#L336-L344)（判据常量 L56、L62–64；`held_cp` L340；`balanced` L341–344）
  - [`README.md`](https://github.com/meetpal644/Sit-to-Stand-Motion-Synthesis-For-Humanoids/blob/3dddc2d24f80db10464195f47725c49b751e102a/README.md#L226-L235)（*Metric Definitions*，L226–235）
  - [`models_g1_sit_gen_best/eval_full.json`](https://github.com/meetpal644/Sit-to-Stand-Motion-Synthesis-For-Humanoids/blob/3dddc2d24f80db10464195f47725c49b751e102a/models_g1_sit_gen_best/eval_full.json)（结果文件）
  - [`models_g1_sit_gen_best/run_meta.json`](https://github.com/meetpal644/Sit-to-Stand-Motion-Synthesis-For-Humanoids/blob/3dddc2d24f80db10464195f47725c49b751e102a/models_g1_sit_gen_best/run_meta.json)
  - [`models_g1_sit_genbest_v2/eval_full_n40.json`](https://github.com/meetpal644/Sit-to-Stand-Motion-Synthesis-For-Humanoids/blob/3dddc2d24f80db10464195f47725c49b751e102a/models_g1_sit_genbest_v2/eval_full_n40.json)
- 查重（2026-12-29）：已登记 `registry.json` 的 30 条为 PLOS ONE 撤稿档案；PR #1/#5/#6/#7/#19 涉及机器人与具身智能，均非本文。未发现同问题投稿。

## 论文具体说了什么

§3 原文：

> A trial is a *balanced success* only if, over the final second, the head stays above the gate, horizontal COM speed < 0.15 m/s, and trunk tilt < 0.4 rad; a fall before timeout is a failure. Success/fall use all 50×8=400 trials; other means exclude early-terminated trials.

据此，成功需满足三项条件（头部高度、COM 水平速度、躯干倾角）且未在超时前跌倒。全文未出现「capture point」「convex hull」「1.2706」等判据要素（仅 §2 背景提及 ZMP/COP 应位于支撑多边形内、§2.2 用支撑包络质心做奖励塑形，均未列为成功判据）。

## 公开材料给出什么

同一评估协议下，代码把「捕获点在足底支撑凸包内」作为成功的**必要条件**之一：

- `g1_sit_eval.py` 常量：`GATE = 1.2706`、`HOLD_S = 1.0`、`V_MAX = 0.15`、`TILT_MAX = 0.4`；
- `run_episode()` 中：`cp = com[:2] + com_vel_xy / omega`，`cp_in = point_in_hull(cp, hull)`，其中 `hull = convex_hull_xy(foot_corners(mj_data))`；在最后 `hold_window`（1 s）上计算 `held_cp = np.array(cp_in_hist[-w:], dtype=bool)`；
- 成功判定：`balanced = (bool(np.all(held_head) and np.all(held_v) and np.all(held_tilt) and np.all(held_cp)) and reason == "timeout")`。
- `README.md` 的 *Metric Definitions* 同步列出 5 项条件，第 5 条为「**Capture point in support:** the capture point lies inside the convex hull of the foot contacts」，并给出头部高度门限 `1.2706 m`（站立头高 `1.3236 m` 的 96%）、末端持续 ≥ 1.0 s。

即：在版本 V（arXiv:2608.20823v1）、条件 C（确定性、无力辅助、每椅位 50 次重置、8 椅位、`beta=0.6`）下，论文文字给出的成功判据为 3 项，而同一仓库的公开评估代码实际执行 4 项（另加超时未跌倒）。

## 如何核对

1. 读论文 §3 判据句与代码 `g1_sit_eval.py` 的 `balanced = ...` 一行，逐项对照。
2. 核对随附 [`eval_full.json`](https://github.com/meetpal644/Sit-to-Stand-Motion-Synthesis-For-Humanoids/blob/3dddc2d24f80db10464195f47725c49b751e102a/models_g1_sit_gen_best/eval_full.json)（同一提交）：8 条 lane 的 `balanced_success_mean` 分别为 0.92 / 0.96 / 0.96 / 1.00 / 1.00 / 1.00 / 1.00 / 0.98，均值 `overall_success = 0.9775`，`fell_mean` 合计 9/400 = 2.25%；与论文 Table 3 的 97.8% / 2.2% 一致。其余指标按非终止回合（391 次）加权复算：action jitter 1.535、S_q 0.963、Energy 115.6 J、t_stand 3.54 s、DoF jitter 0.105，也与 Table 3 逐项吻合。**随附汇总与 Table 3 吻合，但实际运行版本待确认**：现有公开材料中没有把该次 Table 3 运行与提交 `3dddc2d` 明确关联的记录（如运行日志、校验和或 commit 引用）；若要保留确切归因，需作者补充此类记录。

## 证据能说明什么，还有什么解释可能

- 能说明的：论文的成功判据描述不完整，读者仅按论文文字复现会漏掉捕获点约束，无法保证与 97.8% 一致。按 METHODOLOGY 属于「数值与统计 / 可复现性」类口径问题。
- **不能说明的**：新增条件更严格，因此这一遗漏**不表明**已报告的 97.8% 被虚高；也没有证据显示结果有误。代码与 README 都公开写了该条件，属于论文与代码之间的描述不一致，而非隐藏放宽判据。
- 可能的替代解释：作者在论文中简写了判据，或截稿前收紧了判据而未同步正文；若作者在后续版本或公开声明中补齐捕获点条件，本主张应相应修正或撤回。仅凭公开汇总无法判断该条件对 97.8% 的影响幅度：`eval_full.json` 的 `cp_in_support_frac_mean` 是整段回合的步比例（各 lane 0.987–0.995，低于 1），不是末 1 s 的逐回合通过/失败计数，因而无法区分最后一秒内有多少回合仅因 `held_cp` 失败、其他三项均通过。若要量化，需要末 1 s 内「其余条件全过、仅 `held_cp` 失败」的逐回合计数；当前公开材料未提供该字段。

## 同批次顺带发现（建议另案，不并入本条主张）

1. **消融行分母未闭合**：论文 Table 3 的 `Rise-frac-off` 行 `Success 0.0%`、`Fall 59.3%`，两者合计 59.3%；按 400 次试验，约 163 次（40.7%）既非成功也非跌倒，论文未定义或说明这批超时回合的结果类别；`Omega-off` 行 88.0% + 11.8% = 99.8%，也留有约 1 次未归类。
2. **消融材料不足**：§3 称「All policies are scored with one deterministic, force-free evaluator」，但公开仓库仅含 `gen_best` 与 `genbest_v2` 两个完整策略，不含 4 组消融权重，且 README 明确「The training environment and learning code are not included」。按 METHODOLOGY，这只能记为材料不足（E1），不能支持或否定消融结论；README 自称可「independently confirm the paper's claims」的范围实际限于主策略。
3. **课程与评估的椅位集合差异**：Table 1 最后阶段（`F_max ≤ 20 N`）解锁 `{1,2,3,4,5,6,7}`，不含最低椅位 lane 0；`run_meta.json` 为 `force_max=0.0, beta_max=0.6, holdout_lanes=[]`，评估仍对 lane 0 做 50 次重置，且 lane 0 成功率 92% 为八条最低。Table 1 已披露该解锁集合，但摘要与结论未提示最低椅位在最后课程阶段被移出训练分布。
4. **README 与论文的 98.8% / 97.8% 差异**：README 顶部称 released policy 达 98.8%，正文表格说明这是 `genbest_v2` 在 40 次/椅位下的结果；论文 97.8% 为 `gen_best` 在 50 次/椅位下的结果。两者协议与策略均不同，不构成论文数值错误。README *Expected Results* 的 `t_stand=3.55 s` 与论文 `3.54 s` 也是按 lane 简单平均（3.547）与按非终止回合加权（3.543）的口径差。

## 核对范围、工具参与与许可

- 亲自核对：论文 arXiv HTML 全文（v1）；仓库固定提交 `3dddc2d...` 的文件树、`g1_sit_eval.py`、`README.md`、`models_g1_sit_gen_best/eval_full.json`、`models_g1_sit_gen_best/run_meta.json`、`models_g1_sit_genbest_v2/eval_full_n40.json`；上述加权复算。
- 未做的实验：未安装 MuJoCo 环境实际重跑 400 次评估；上述数值核对基于仓库随附的 `eval_*.json` 与源码静态检查。
- AI 参与：本次调查由 AI 辅助完成检索、源码比对与数值复算，由操作者核对后再决定是否投稿。
- 利益关系：与论文作者、机构及目标仓库无利益关系；不向第三方举报，不自行合并或批量投递。
- 附件：无新增附件，全部依据固定提交与 arXiv 版本链接，可公开核验。引用时请一并给出 PIR 编号、相关 EVID、记录链接与访问日期，并直接引用原论文与代码。
