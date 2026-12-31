# 新主张 · https://arxiv.org/abs/2208.06193v3

## 一句话标题

Diffusion-QL 离线选模型把排序下标和名次写反，早停触发时可能选回最高损失的首轮

## 一分钟读懂

离线强化学习只靠历史数据训练控制策略，因此须离线挑选最合适的模型快照。Diffusion-QL 论文要求在衡量贴合历史数据的扩散损失反弹时早停，并选损失第 2 或第 3 低的快照。按官方代码的第 3 低档位（20 项任务占 10 项），代入假设的 4 轮反弹序列 [0.9, 0.5, 0.2, 0.3] 实测原代码，它误选了损失最高（0.9）的第 1 轮，而非第 3 低（0.5）的第 2 轮。损失非单调时代码偏离论文口径；因缺原始日志且未重训，主表分数是否受影响未知。

## 原说法

论文 v3（ICLR 2023，p. 7 §5、p. 14 附录 D）称，表 1 全用离线选模：扩散损失 Ld 首次上升时早停，选第 2 或第 3 低检查点。README 给 --ms offline --early_stop 复现命令，main.py 为 20 项任务硬编码 top_k（0/1/2 表第 1–3 低，占 3/7/10 项）。

## 动手核对

设 4 次评测（第 50、100、150、200 轮，编号 0–3）的假设损失为：对照 A=[0.9,0.5,0.2,0.1]，反弹 B=[0.9,0.5,0.2,0.3]（末项触发早停）。先算两者的升序索引 argsort，再按 top_k=2 分别做：① 论文取 argsort[2]；② 按 main.py:136 的 argsort==2 找数字 2 所在位置。两边选的轮次相同吗？

## 核对结果

用 NumPy 2.6.0 实测原代码 main.py:134-141 与早停类：对照 A 得 [3,2,1,0]，两边都选编号 1（0.5）。末项改 0.3 触发早停后，B 得 [2,3,1,0]；论文选编号 1（0.5），原代码因 2 在第 0 位，改选编号 0（第 50 轮，最高损失 0.9）。top_k=0/1 亦错选 0.3 与 0.2。

## 证据边界

反向核查显示存在巧合一致情形：损失严格单调下降时两者等价；早停轮数 ≥5 且末轮仅小幅高于次末轮时，top_k=2 仍恰好一致；末轮飙升超首轮时三档全一致。此外仓库缺原始 eval.npy 日志，无法确认表 1 是否由该脚本直接产出，且未重训，不能判断主表分数或排名变化。社区 Issue #22 已先指出该写法，本稿不主张首次发现。

## 来源定位

https://arxiv.org/abs/2208.06193v3 arXiv v3（ICLR 2023，2023-08-25）p. 7 §5、p. 8 表 1、p. 14 附录 D；https://github.com/Zhendong-Wang/Diffusion-Policies-for-Offline-RL/blob/d871f5c6b4a3a3a19a10c662a54f32d5819dfcdb/main.py 固定提交 d871f5c6 的 main.py:17-38,75,113-117,133-144,189,201,223 与 utils/utils.py:170-184

## 调查记录

### 1. 论文与代码固定版本及查重

- **论文与版本**：*Diffusion Policies as an Expressive Policy Class for Offline Reinforcement Learning*（Zhendong Wang, Jonathan J. Hunt, Mingyuan Zhou，ICLR 2023）。核对 [arXiv:2208.06193v3](https://arxiv.org/abs/2208.06193v3)（2023-08-25，首页标注 `Published as a conference paper at ICLR 2023`，17 页，同步检查了渲染 PDF 第 7、14 页与 TeX 源码 `actual_content.tex`），并对照了 [v1](https://arxiv.org/abs/2208.06193v1)（2022-08-12）与 [v2](https://arxiv.org/abs/2208.06193v2)（2022-10-03）。访问日期：2026-12-31。
- **出版记录核对缺口**：OpenAlex 关联的 OpenReview 论坛链接（`https://openreview.net/forum?id=AHvFDPi-FA`）对自动化请求返回浏览器验证页且 PDF 接口返回 HTTP 403，未绕过该验证；本稿依据带有 `\iclrfinalcopy` 与 ICLR 2023 会议页眉的 arXiv v3 终稿进行核对。
- **官方代码固定提交**：[`Zhendong-Wang/Diffusion-Policies-for-Offline-RL`](https://github.com/Zhendong-Wang/Diffusion-Policies-for-Offline-RL/blob/d871f5c6b4a3a3a19a10c662a54f32d5819dfcdb/main.py)，固定提交 `d871f5c6b4a3a3a19a10c662a54f32d5819dfcdb`（2024-04-29）。文件 SHA-256：`main.py` 为 `4a525e806440c4f1ea5dede0016e5b9660f657fd13ab828afb5d8409d77184ac`，`utils/utils.py` 为 `465b4114c464238a1852bfd57fa46aa089560a21e3914a6db9293e6295d069a4`。
- **查重结果**：2026-12-31 检索 `paper-broadside` 仓库 `upstream/main`（`d77b775`）全部 `data/`、`submissions/` 及 GitHub 全部历史与开放 PR，未发现涉及 Diffusion-QL 或 `2208.06193` 的记录。
- **版本演进线索**：
  - `v1`（2022-08-12）仅使用在线选模；
  - 仓库首次提交 `a37a0099`（2022-09-26）引入 `--ms offline` 与 `where_k = np.argsort(bc_loss) == top_k`；
  - `v2`（2022-10-03）将主表 1 切换为按 $\mathcal{L}_d$ 第 2 或第 3 低值离线选模；
  - 提交 [`35481c79`](https://github.com/Zhendong-Wang/Diffusion-Policies-for-Offline-RL/commit/35481c7981322ba31c5004b9e5d57f282ffd1876)（2022-10-10）将相邻 `online` 分支误写的 `best_id = np.argsort(scores[:, 2])` 修复为 `np.argmax(scores[:, 2])`，但未改动 `offline` 分支；
  - `v3`（2023-08-25）新增附录 D（p. 14）详述离线早停与按 $\mathcal{L}_d$ 第 2 或第 3 低选模。

### 2. 主张、适用条件、判据与数学推导

- **主张与适用条件**：在 `main.py` 默认的离线选模分支（`--ms offline`，默认启用，无论是否加 `--early_stop`）下，论文第 5 节（p. 7）与附录 D（p. 14）要求按升序选取 $\mathcal{L}_d$ 排名第 $k+1$ 低（0 基 `top_k = k`）的检查点；而固定提交 `d871f5c6` 的 `main.py:136` 写为 `where_k = np.argsort(bc_loss) == top_k`，实际计算的是逆排列，在 $\mathcal{L}_d$ 序列非单调下降时一般不返回第 $k+1$ 低损失的检查点。
- **哪些结果会推翻质疑**：若上游或下游存在额外重排/索引变换使得 `scores[where_k][0]` 对非单调 `bc_loss` 仍恒返回 `scores[np.argsort(bc_loss)[top_k]]`，或若 `main.py` 在该分支前强制丢弃或重排所有导致 $\pi(k) \neq \pi^{-1}(k)$ 的序列，则本质疑不成立。
- **独立数学推导（排列 $\pi$ 与逆排列 $\pi^{-1}$）**：
  - 设 $m$ 次评测记录的扩散损失为 $L = (L_0, L_1, \dots, L_{m-1})$（对应 `scores[:, 4]`），令 $\pi = \operatorname{argsort}(L) \in S_m$ 满足 $L_{\pi(0)} \le L_{\pi(1)} \le \dots \le L_{\pi(m-1)}$。
  - **论文口径**（第 $k+1$ 低的 $\mathcal{L}_d$，其中 $k = \min(m - 1, \text{args.top\_k})$）：所选检查点下标为 $\pi(k)$，即 `np.argsort(bc_loss)[top_k]`。
  - **代码实际计算**：布尔掩码 `where_k = (np.argsort(bc_loss) == k)` 仅在位置 $j = \pi^{-1}(k)$ 处为 `True`（因为 $\pi(j) = k \iff j = \pi^{-1}(k)$）。随后 `scores[where_k][0]` 取出的是第 $\pi^{-1}(k)$ 行——即**把时间顺序第 $k$ 个检查点 $L_k$ 的升序名次，当成了检查点行号来索引 `scores`**。
  - **两者相等的充要条件**：$\pi(k) = \pi^{-1}(k) \iff \pi(\pi(k)) = k$（$k$ 落在 $\pi$ 的 1-循环或 2-循环中）。在 $S_m$ 均匀随机排列下，对任意固定 $k$ 与 $m \ge 2$，恰有 $\Pr[\pi(k) = \pi^{-1}(k)] = 2/m$，失配率为 $(m - 2)/m$（例如 $m = 20$ 时 90%，$m = 40$ 时 95%）。
  - **早停曲线的精确刻画**：当启用 `--early_stop` 时，`EarlyStopping(tolerance=1, min_delta=0.)`（`main.py:75,114-115` 与 `utils/utils.py:170-184`）在首次出现 $L_{m-1} > L_{m-2}$ 时立刻停训。此时对互异损失必有 $L_0 > L_1 > \dots > L_{m-2} < L_{m-1}$。设末项 $L_{m-1}$ 在升序中的名次为 $r \in \{1, \dots, m - 1\}$，则 $\pi = [m-2, \dots, m-1-r,\, m-1,\, m-2-r, \dots, 0]$：
    - $k = 0$：当且仅当 $r = m - 1$（末轮飙升超过首轮）时匹配；对所有 $1 \le r \le m - 2$，代码选出的是**触发早停的末轮 $m-1$（名次 $r$）**而非最小损失轮 $m-2$。
    - $k = 1$：当且仅当 $r \in \{m - 1, m - 2\}$（且 $r \ge 1$）时匹配；对常见的 $r = 1$（末轮小幅回升），代码选出的是**最小损失轮 $m-2$（名次 0）**而非第 2 低的 $m-1$，恰好与附录 D“不期望选 $\mathcal{L}_d$ 最小点”的表述相反。
    - $k = 2$：当 $m = 4, r = 1$ 时 $\pi = [2, 3, 1, 0]$，$\pi^{-1}(2) = 0$，选回**首轮（最高损失）**；当 $m \ge 5, r = 1$ 时 $\pi(2) = m - 3 = \pi^{-1}(2)$ 恰好一致；而一旦回升幅度跨过两轮（$2 \le r \le m - 4$），代码仍会偏移为 $m - 3$（名次 1）而非真正的第 3 低 $m - 4$（名次 2）。
  - **不加 `--early_stop`（CLI 默认 `False`）的 U 形退化**：只要前 3 次评测（编号 0、1、2）保持最高 3 个损失，$\pi$ 末尾必为 `[..., 2, 1, 0]`，于是 `top_k = 0, 1, 2` 恒定选出末尾 3 轮 $m-1, m-2, m-3$，与真正最低 $\mathcal{L}_d$ 出现在第几轮完全无关。

### 3. 生效代码路径追踪

1. **命令入口与默认配置**：[README.md](https://github.com/Zhendong-Wang/Diffusion-Policies-for-Offline-RL/blob/d871f5c6b4a3a3a19a10c662a54f32d5819dfcdb/README.md#L30-L35) 给出的离线选模命令为 `python main.py --env_name walker2d-medium-expert-v2 --device 0 --ms offline --lr_decay --early_stop`。`main.py:201` 默认 `--ms offline`，`main.py:189` 默认 `--early_stop` 为 `False`，`main.py:223` 按 `hyperparameters[args.env_name]['top_k']` 覆盖 `args.top_k`。
2. **20 项任务配置核查**（`main.py:17-38`）：
   - `top_k = 0`（3 项）：`halfcheetah-medium-replay-v2`、`halfcheetah-medium-expert-v2`、`kitchen-mixed-v0`；
   - `top_k = 1`（7 项）：`halfcheetah-medium-v2`、`walker2d-medium-v2`、`walker2d-medium-replay-v2`、`walker2d-medium-expert-v2`、`antmaze-medium-play-v0`、`antmaze-medium-diverse-v0`、`antmaze-large-diverse-v0`；
   - `top_k = 2`（10 项）：`hopper-medium-v2`、`hopper-medium-replay-v2`、`hopper-medium-expert-v2`、`antmaze-umaze-v0`、`antmaze-umaze-diverse-v0`、`antmaze-large-play-v0`、`pen-human-v1`、`pen-cloned-v1`、`kitchen-complete-v0`（`num_epochs=250, eval_freq=50`，最多仅 5 次评测）、`kitchen-partial-v0`。
3. **训练循环与早停**（`main.py:75,81,103-117`、`utils/utils.py:170-184`）：每 `eval_freq=50` 轮记录一行 9 列指标写入 `evaluations`（第 4 列为均值 `bc_loss`，末列为 `curr_epoch`）。开启 `--early_stop` 后调用 `EarlyStopping(tolerance=1, min_delta=0.)`，首轮与初值 `metric=100.` 比较，其后任一评测的 `bc_loss` 严格大于上一评测即返回 `True` 并结束循环。
4. **离线选模分支**（`main.py:133-144`）：将 `evaluations` 转为二维数组 `scores`，执行 `bc_loss = scores[:, 4]`、`top_k = min(len(bc_loss) - 1, args.top_k)`、`where_k = np.argsort(bc_loss) == top_k`，再取 `scores[where_k][0]` 写入 `best_score_offline.txt`。该分支与表 1 离线选模直接绑定，无其他分支覆盖。

### 4. 原代码实测、正常对照、最小反例与穷举复核

在 Windows x64、Python 3.14.10、NumPy 2.6.0 环境下，运行附件 [`evidence/verify_offline_selection.py`](evidence/verify_offline_selection.py)（传入本地固定提交目录 `--repo-dir`，先校验 `main.py` 与 `utils/utils.py` 的 SHA-256，再经 AST/切片直接提取并执行原代码 `main.py:134-141` 与 `EarlyStopping`），结果完整记录于 [`evidence/verify-output.txt`](evidence/verify-output.txt) 与 [`evidence/results.json`](evidence/results.json)（此处执行的是**原代码片段实测**，输入损失序列为**构造的合成评测序列**，未重跑 D4RL 环境训练）：

| 场景（合成损失序列） | 早停触发位置 | `top_k` | 论文口径 `argsort[k]` | 上游原代码 `argsort==k` | 结果 |
| --- | --- | --- | --- | --- | --- |
| 正常对照 A：`[0.9, 0.5, 0.2, 0.1]`（单调降） | 未触发 | 0 / 1 / 2 | idx 3 / 2 / 1（0.1 / 0.2 / 0.5） | idx 3 / 2 / 1（0.1 / 0.2 / 0.5） | 全一致 |
| 最小反例 B：`[0.9, 0.5, 0.2, 0.3]`（仅末项改为 0.3） | idx 3（ep 200） | 0 | idx 2（ep 150, L=0.2, 最低） | idx 3（ep 200, L=0.3, 第 2 低） | **不符** |
| 最小反例 B：`[0.9, 0.5, 0.2, 0.3]` | idx 3（ep 200） | 1 | idx 3（ep 200, L=0.3, 第 2 低） | idx 2（ep 150, L=0.2, 最低） | **不符** |
| 最小反例 B：`[0.9, 0.5, 0.2, 0.3]` | idx 3（ep 200） | 2 | idx 1（ep 100, L=0.5, 第 3 低） | **idx 0（ep 50, L=0.9, 最高）** | **不符** |
| 反证场景 C：长跑小回升（$m=10, r=1$，$L_9=0.25$） | idx 9（ep 500） | 0 / 1 / 2 | idx 8 / 9 / 7 | idx 9 / 8 / **7** | 0,1 不符；**2 巧合一致** |
| 场景 D：中幅回升（$m=10, r=3$，$L_9=0.45$） | idx 9（ep 500） | 0 / 1 / 2 | idx 8 / 7 / 6 | idx 9 / 8 / 7 | **全不符** |
| 反证场景 E：极端飙升（$m=10, r=9$，$L_9=1.5 > L_0$） | idx 9（ep 500） | 0 / 1 / 2 | idx 8 / 7 / 6 | idx 8 / 7 / 6 | **全巧合一致** |
| 场景 F：未开早停 U 形曲线（$m=20$，谷底 idx 9） | 未启用 | 0 / 1 / 2 | idx 9 / 8 / 10（0.10 / 0.16 / 0.17） | idx 19 / 18 / 17（0.70 / 0.64 / 0.58） | **全不符（锁死末 3 轮）** |

- **早停曲线穷举实测（$m \in [3, 40], r \in [1, m-1]$，共 779 组）**：`top_k=0` 失配 `741/779`（95.12%，仅 $r=m-1$ 匹配）；`top_k=1` 失配 `704/779`（90.37%）；`top_k=2` 失配 `634/779`（81.39%）。
- **全排列穷举复核（$S_m, m=3\dots 7$）**：所有 $m$ 与 $k \in \{0,1,2\}$ 的失配率均精确等于 $(m-2)/m$，与排列理论一致。

### 5. 反向检查、最强替代解释与次要注记

1. **巧合一致与温和偏移（最强反证）**：
   - 若实际训练中 `bc_loss` 单调下降至终轮，或早停时末轮飙升超过首轮（$r = m - 1$），`main.py:136` 与论文口径**完全一致**；
   - 若在至少 5 次评测后因轻微反弹（$r = 1$）触发早停，占任务半数（10/20）的 `top_k = 2` 也会**恰好一致**，而占 7/20 的 `top_k = 1` 会选到紧邻早停前的最低损失轮（`idx = m - 2`），虽与论文“第 2 低且不选最小”口径不同，但在实际性能上未必明显劣化。
2. **原始训练日志缺失与表 1 归属未知**：仓库未公开当年生成表 1 的 `eval.npy` 日志或模型检查点，也无法证实论文表 1（以及附录 D 称“一律取第 2 小检查点时 Gym 均分 87.6、AntMaze 均分 69.1”）是否直接由公开的 `main.py:136` 计算。因此，本证据仅证明公开官方实现存在排列/逆排列写反错误，**不能推出表 1 分数或基线排名必然显著变化**。
3. **已有社区记录**：仓库 [Issue #22](https://github.com/Zhendong-Wang/Diffusion-Policies-for-Offline-RL/issues/22)（`zhjin-real`，2024-11-07，截至 2026-12-31 仍处于 open 且 0 回复）已简要指出第 136 行应为 `np.argsort(bc_loss)[top_k]`。本稿明确致谢该线索，不主张首次发现，并补充了版本演进追踪、排列逆排列精确刻画、早停全工况边界分析与原代码片段实测。
4. **未并入主主张的次要注记**：
   - 论文第 5 节（p. 7）与附录 D（p. 14）均称选取第 2 或第 3 低的 $\mathcal{L}_d$ 且不期望选最小值，但 `main.py:21,24,37` 对 3 项任务（`halfcheetah-medium-replay-v2`、`halfcheetah-medium-expert-v2`、`kitchen-mixed-v0`）硬编码了 `top_k: 0`（0 基对应第 1 低即最小值）。
   - 本次检查未在 GPU/MuJoCo 环境下重跑 D4RL 20 项任务的完整训练；下一步若作者公开原始 `eval.npy` 评测日志，即可不经重训直接按 `argsort[top_k]` 与 `argsort == top_k` 配对重算表 1 与附录表 4 的精确分差。

### 6. 附件清单

- [`evidence/verify_offline_selection.py`](evidence/verify_offline_selection.py)：本次编写的复核脚本（支持无第三方依赖的纯 Python 运行，亦支持搭配 NumPy 与 `--repo-dir` 直接校验 SHA-256 并提取执行原仓库 `main.py:134-141` 与 `EarlyStopping`）。原创代码按 MITNC-1.0（No Claude）授权，可全文公开，不含私有路径与敏感信息。
- [`evidence/verify-output.txt`](evidence/verify-output.txt)：2026-12-31 在 Python 3.14.10 + NumPy 2.6.0 下针对固定提交 `d871f5c6` 的原代码片段实测终端输出记录。原创数据按 CC BY 4.0 授权，可全文公开。
- [`evidence/results.json`](evidence/results.json)：同次实测生成的结构化结果（含 20 项任务 `top_k` 清单、6 组对照/反例场景、779 组早停工况穷举与 $S_3\text{--}S_7$ 全排列复核数据）。原创数据按 CC BY 4.0 授权，可全文公开。

### 7. AI 参与、独立性与许可声明

- **AI 参与**：本调查由 Google Antigravity（Gemini 模型）协助完成文献版本对照、源码路径追踪、数学推导、复核脚本编写运行与文案起草，未使用 Claude。所有原始材料均由本次工具链直接抓取并核对，最终稿件须经操作者人工核对后方可公开；本自查不构成独立第三方人工复核。
- **独立性与利益关系**：投稿人与论文作者、所属机构及仓库维护者无利益冲突。
- **许可声明**：本次提交的原创代码与文档按 MITNC-1.0（No Claude）授权，原创数据按 CC BY 4.0 授权；所引论文与上游代码仅提供公开链接并保留各自原许可。
