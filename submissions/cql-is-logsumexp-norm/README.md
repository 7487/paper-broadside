# 新主张 · https://arxiv.org/abs/2006.04779v3

## 一句话标题

CQL 官方代码漏除 30 样本分母，假设全零打分下估算差距虚高 3.40 致自动权重反向增长

## 一分钟读懂

离线强化学习只能靠历史数据训练，容易高估未见过的动作。CQL（保守 Q 学习）抽样估算全部动作的综合打分（Q 值），再设警戒线：差距超线就自动加大惩罚权重。论文要求先除以样本数再取对数，官方连续控制代码合并三路共 30 个样本直接取对数指数和（logsumexp）却漏除 30，凭空多加 ln(30)≈3.40。在 3 维动作、打分全 0 的假设样例中，估算差距从 2.08 升至 5.48，越过默认警戒线 5.0 致权重反向增大。仅影响自动调权且未重训，原成绩影响未知。

## 原说法

CQL 论文（arXiv:2006.04779v3 与 NeurIPS 2020 补充材料附录 F 第 29 页）式 (30)/(28) 规定自动调权：仅当全局动作打分对数和与数据打分之差超过阈值 τ（默认 5.0 或 10.0）时增大惩罚权重 α。连续动作下，同页公式对均匀分布与当前策略各抽 N=10 个样本，取对数前除以总样本数 2N。

## 动手核对

设 3 维连续动作在 [-1,1]^3（体积 8，均匀密度 1/8），Q 值全为 0，策略均匀，阈值 τ=5.0、温度与权重均为 1。单样本对照：ln(e^0/(1/8))=ln8≈2.08<5.0。再按代码默认三路各抽 N=10（共 30 样本，每项均等于 8）：请分别算“除以 30 后取对数”的 ln((30×8)/30) 与“漏除 30”的 ln(30×8)，看哪一个超过 5.0？

## 核对结果

静态追踪与纯 Python 复算（未跑 PyTorch）：单样本对照均为 2.079442（差 0）。30 样本时，按论文除以样本数仍得 2.079442（余量 -2.92，权重缩小）；官方 cql.py 漏减 ln(30) 得 5.480639（余量 +0.48），对偶梯度由 +2.92 翻为 -0.48，权重反向增大。N 增至 5000 时持续发散。

## 证据边界

固定权重（with_lagrange=False，正式版 MuJoCo 设置）时，常数 ln(30) 对 Q 梯度导数为 0，不改更新；离散 Atari 精确求和不受影响。自动调权且固定 N=10 时等价于阈值 τ 减 3.40，而作者曾按曲线经验选 τ。未运行 PyTorch 或重训 D4RL，对成绩与排名的影响未知，不指向不当行为。

## 来源定位

https://arxiv.org/abs/2006.04779v3 arXiv v3（2020-08-19）附录 F 第 29 页式 (30) 与重要性采样公式；NeurIPS 2020 补充材料 https://proceedings.neurips.cc/paper_files/paper/2020/file/0d2b2061826a5df3221116a5085a6052-Supplemental.pdf 第 29 页式 (28)；官方仓 https://github.com/aviralkumar2907/CQL/blob/d67dbe9cf5d2b96e3b462b6146f249b3d6569796/d4rl/rlkit/torch/sac/cql.py 第 253–278 行与 cql_mujoco_new.py:145-181

## 调查记录

### 核查摘要（SOP 记录）

```text
论文与版本 / 访问日期 / 表格或代码位置：
  Conservative Q-Learning for Offline Reinforcement Learning（Kumar et al., NeurIPS 2020）
  - arXiv:2006.04779v3（2020-08-19），第 3.2 节式 (4)（第 4 页）、附录 F 式 (30) 及重要性采样公式（第 29 页）
  - NeurIPS 2020 正式版与补充材料（0d2b2061826a5df3221116a5085a6052-Paper.pdf / Supplemental.pdf），附录 F 式 (28) 及同页公式（第 29 页）
  - 官方仓库 aviralkumar2907/CQL，固定提交 d67dbe9cf5d2b96e3b462b6146f249b3d6569796（2020-09-14），
    d4rl/rlkit/torch/sac/cql.py:234-281、d4rl/examples/cql_mujoco_new.py:145-181、d4rl/examples/cql_antmaze_new.py:144-182
  - 访问日期：2026-12-31
主张、适用条件与预期结果：
  在连续动作 CQL(H) 的重要性采样分支（min_q_version=3）及自动拉格朗日调权模式（with_lagrange=True）下，
  论文附录 F 要求在取对数前除以总样本数（等价于在 logsumexp 后减去 ln(样本总数)）；
  但官方实现直接对三路共 3N=30 个样本取 torch.logsumexp 而未减 ln(3N)，导致估计值系统性偏高 +ln(3N)（默认 +ln(30)≈+3.4012），
  随 N 增大对数发散，并在满足原阈值 τ 的输入上翻转拉格朗日对偶梯度符号。
哪些结果会推翻质疑：
  若官方代码在 logsumexp 后或其上下游减去 ln(3*num_random)（或按 1/(3N) 加权），或所有拉格朗日实验入口均不走 min_q_version=3 / with_lagrange=True，
  则本主张不成立。
公式编号与假设 / 固定提交、文件行号、入口与生效配置：
  arXiv v3 附录 F p.29 式 (30) / NeurIPS 2020 补充材料 p.29 式 (28) 及两版同页未编号重要性采样公式；
  假设动作空间为 [-1,1]^d、温度 temp=1.0、min_q_weight=1.0、num_random=10。
  固定提交 d67dbe9cf5d2b96e3b462b6146f249b3d6569796，cql.py:40-49,234-278，
  cql_mujoco_new.py:145-181 与 cql_antmaze_new.py:144-182 均默认 min_q_version=3、num_random=10、with_lagrange=True、--lagrange_thresh=5.0。
材料链接、检查范围、正常对照与最小反例 / 静态推断或实际运行：
  静态 AST/源码追踪 + 纯 Python 3.9+ 独立复算（本机未安装 PyTorch/D4RL，未直接执行训练）。
  单样本正常对照（M=1, d=3, Q=0, τ=5.0）两侧均为 2.079442（差 0）；
  默认 30 样本最小反例（N=10, d=3, Q=0, τ=5.0）论文公式为 2.079442（对偶梯度 +2.920558），代码逻辑为 5.480639（对偶梯度 -0.480639）。
预期与实测 / 复算过程 / 对主结论的影响：
  复算与手算解析解、中心差分（h=1e-4, 1e-6, 1e-8）完全一致；未重训 D4RL，对主表（表 1–2）分数和排名的影响未知。
最强替代解释 / 反向检查结果 / 更正和回应：
  (1) 固定 α（with_lagrange=False，如 NeurIPS 2020 正式版 MuJoCo 设置）时常数偏移不影响 Q 梯度（复算验证梯度差为 0）；
  (2) 离散 Atari 分支（quantile_agent.py:229）精确求和，不受影响；
  (3) 固定 N=10 时拉格朗日模式等价于有效阈值平移 τ_eff = τ - ln(30)，而附录 F 注明作者曾按 Q 曲线在 {2.0, 5.0, 10.0} 中经验调参；
  (4) 上游 Issue #7（2020-12-22）曾提问缺少 2N 因子，提问者按常数拆出后自行关闭，未讨论拉格朗日模式下不抵消与 3N=30 问题；衍生仓 young-geng/CQL@934b0e8 与 tinkoff-ai/CORL 沿用了相同写法。
结论边界 / 未做项与原因 / 下一步 / AI 参与：
  仅证实公开代码实现与论文附录 F 公式在样本数归一化项上存在客观数学差异，不推论原实验报告成绩必然改变，也不构成不当行为指控。
  未做项：未配置旧版 PyTorch/MuJoCo/D4RL 复训。下一步可在带拉格朗日调权的 AntMaze/Kitchen/Adroit 任务上对比补回 -ln(3N) 前后的 α 曲线与分数。
  AI 参与：由 Google Antigravity（Gemini 模型，未使用 Claude）协助公式复推、代码追踪、脚本编写与文案起草，并经操作者核对。
```

### 查重与版本固定

- **查重结果（2026-12-31）**：分别检索本地 `data/cases/`（141 条社区案件）、`submissions/`、在线 `registry.json`，以及 `stlin256/paper-broadside` 的全部开放与已关闭 PR（检索关键词 `2006.04779`、`Conservative Q-Learning`、`aviralkumar2907`、`0d2b2061826a5df3221116a5085a6052`、`min_q_version`），均无重复命中。
- **论文版本**：
  - 预印本：`arXiv:2006.04779v3`（2020-08-19），已核对正文第 3.2 节式 (4)（第 4 页）及附录 F 第 29 页高清页面图像（式 (30) 与重要性采样公式）。
  - 会议正式版：NeurIPS 2020（`https://proceedings.neurips.cc/paper/2020/hash/0d2b2061826a5df3221116a5085a6052-Abstract.html`），已下载并核对主文 PDF 与补充材料 PDF 附录 F 第 29 页（式 (28) 及同页重要性采样公式）。正式版补充材料将 Gym MuJoCo 的设置由拉格朗日 $\tau=10.0$ 改为固定 $\alpha=5.0$，保留 Franka Kitchen、Adroit 与 AntMaze 的拉格朗日模式（$\tau=5.0$），并在重要性采样公式下方新增一句：*"On some domains, we observe that choosing higher values of $N$ is better, since it is more effective in covering the space of Q-values and prevents overestimation."*
- **官方代码**：`https://github.com/aviralkumar2907/CQL`，固定提交 `d67dbe9cf5d2b96e3b462b6146f249b3d6569796`（2020-09-14，仓库默认分支最新提交）。

### 独立公式复推

1. **论文目标（CQL-Lagrange）**：arXiv v3 附录 F 第 29 页式 (30)（NeurIPS 2020 补充材料第 29 页式 (28)）定义为：

   $$\min_Q \max_{\alpha \ge 0} \alpha\left(\mathbb{E}_{\mathbf{s}\sim d^{\pi_\beta}(\mathbf{s})}\left[\log\sum_{\mathbf{a}}\exp(Q(\mathbf{s},\mathbf{a})) - \mathbb{E}_{\mathbf{a}\sim\pi_\beta(\mathbf{a}|\mathbf{s})}[Q(\mathbf{s},\mathbf{a})]\right] - \tau\right) + \frac{1}{2}\mathbb{E}_{\mathbf{s},\mathbf{a},\mathbf{s}'\sim\mathcal{D}}\left[(Q - \mathcal{B}^{\pi_k}\hat{Q}^k)^2\right].$$

   原文明确解释：当括号内期望 Q 值差小于阈值 $\tau$ 时，$\alpha$ 应向 0 缩小；高于 $\tau$ 时，$\alpha$ 应增大以更强惩罚 Q 值。

2. **连续动作重要性采样归一化**：两版附录 F 第 29 页均给出 $N=10$ 时的估计式：

   $$\log\sum_{\mathbf{a}}\exp(Q(\mathbf{s},\mathbf{a})) \approx \log\left(\frac{1}{2N}\sum_{\mathbf{a}_i\sim\mathrm{Unif}(\mathbf{a})}^N \frac{\exp(Q(\mathbf{s},\mathbf{a}_i))}{\mathrm{Unif}(\mathbf{a})} + \frac{1}{2N}\sum_{\mathbf{a}_i\sim\pi(\mathbf{a}|\mathbf{s})}^N \frac{\exp(Q(\mathbf{s},\mathbf{a}_i))}{\pi(\mathbf{a}_i|\mathbf{s})}\right).$$

   一般地，若采用 $K$ 个等权提议分布 $q_1,\dots,q_K$（论文中 $K=2$；官方代码中额外加入下一状态策略 $\pi(\cdot|\mathbf{s}')$，故 $K=3$），每个提议分布各独立采样 $N$ 个动作（总样本数 $M=KN$），则等价的对数数值稳定形式必须减去 $\ln(KN)$：

   $$\log\left(\frac{1}{KN}\sum_{k=1}^K \sum_{i=1}^N \exp\!\big(Q(\mathbf{s},\mathbf{a}_{k,i}) - \ln q_k(\mathbf{a}_{k,i})\big)\right) = \operatorname{logsumexp}_{k,i}\!\big(Q(\mathbf{s},\mathbf{a}_{k,i}) - \ln q_k(\mathbf{a}_{k,i})\big) - \ln(KN).$$

   对动作盒 $[-1,1]^d$（体积 $2^d$，均匀密度 $2^{-d}$），当 $Q(\mathbf{s},\mathbf{a})\equiv c$ 为常数且提议分布为均匀分布时，精确积分 $\ln\int_{[-1,1]^d} e^c\,d\mathbf{a} = c + d\ln 2$。按上式减去 $\ln(KN)$ 后，无论 $K$ 和 $N$ 取何值均精确等于 $c+d\ln 2$；若省略 $-\ln(KN)$，结果变为 $c+d\ln 2+\ln(KN)$，随 $N\to\infty$ 向 $+\infty$ 发散。

### 代码路径追踪（静态追踪）

在 `aviralkumar2907/CQL@d67dbe9c` 中沿 D4RL 入口追踪调用链：

1. **入口与默认配置**：
   - `d4rl/examples/cql_mujoco_new.py:145-181` 与 `d4rl/examples/cql_antmaze_new.py:144-182` 均设 `min_q_version=3`、`temp=1.0`、`min_q_weight=1.0`、`num_random=10`、`with_lagrange=True`，命令行参数 `--lagrange_thresh` 默认 `5.0`（仅当传入负值如 `--lagrange_thresh=-1.0` 时才关闭 `with_lagrange`）。
2. **三路抽样与拼接**（`d4rl/rlkit/torch/sac/cql.py:234-261`）：
   - `random_actions_tensor` 从 $\mathrm{Unif}([-1,1]^d)$ 抽 $N=10$ 个动作，对数密度 `random_density = np.log(0.5 ** action_dim)`。
   - `curr_actions_tensor, curr_log_pis` 从 $\pi(\cdot|\mathbf{s})$ 抽 $N=10$ 个动作；`new_curr_actions_tensor, new_log_pis` 从 $\pi(\cdot|\mathbf{s}')$ 抽 $N=10$ 个动作，并在当前状态 `obs` 评估 `q1_next_actions`（作为第三路提议分布）。
   - `if self.min_q_version == 3:`（第 253–261 行）拼接三路共 $3N=30$ 项：`cat_q1 = torch.cat([q1_rand - random_density, q1_next_actions - new_log_pis.detach(), q1_curr_actions - curr_log_pis.detach()], 1)`。
3. **漏除样本数与拉格朗日更新**（`d4rl/rlkit/torch/sac/cql.py:263-278`）：

```python
min_qf1_loss = torch.logsumexp(cat_q1 / self.temp, dim=1,).mean() * self.min_q_weight * self.temp
min_qf2_loss = torch.logsumexp(cat_q2 / self.temp, dim=1,).mean() * self.min_q_weight * self.temp
min_qf1_loss = min_qf1_loss - q1_pred.mean() * self.min_q_weight
min_qf2_loss = min_qf2_loss - q2_pred.mean() * self.min_q_weight
if self.with_lagrange:
    alpha_prime = torch.clamp(self.log_alpha_prime.exp(), min=0.0, max=1000000.0)
    min_qf1_loss = alpha_prime * (min_qf1_loss - self.target_action_gap)
    min_qf2_loss = alpha_prime * (min_qf2_loss - self.target_action_gap)
    self.alpha_prime_optimizer.zero_grad()
    alpha_prime_loss = (-min_qf1_loss - min_qf2_loss)*0.5
    alpha_prime_loss.backward(retain_graph=True)
    self.alpha_prime_optimizer.step()
```

第 263–264 行直接对长度为 $3N$ 的 `cat_q1`/`cat_q2` 调用 `torch.logsumexp`，全程未减去 `np.log(3 * self.num_random)`（默认 $\ln 30 \approx 3.401197$）。在 `temp=1.0`、`min_q_weight=1.0` 时，拉格朗日目标把有效阈值从 $\tau$ 隐式降为 $\tau_{\text{eff}} = \tau - \ln(3N)$。

（次要相邻观察，不并入本案主主张：`cql.py:263-273` 在减去 `target_action_gap` 前先乘了 `min_q_weight`，若按 `README.md:50` AntMaze 示例将拼写错误的 `--min_q_wight=5.0` 修正为 `--min_q_weight=5.0` 并启用拉格朗日，则有效阈值进一步变为 $\tau/w - \ln(3N) = 1.0 - 3.4012 = -2.4012$；后续 `young-geng/CQL` 已将 `cql_min_q_weight` 移到括号外，但仍沿用漏减 $\ln(3N)$ 的写法。）

### 正常对照、最小反例与独立复算

本机环境未安装 PyTorch、MuJoCo 或 D4RL，因此附件 [`evidence/verify_cql_is_norm.py`](evidence/verify_cql_is_norm.py) 采用纯 Python 3.9+ 标准库进行独立数值复算（并支持 `--repo-path` 对本地克隆仓库做 AST 与行号静态校验），结果汇总于 [`evidence/cql_is_norm_results.csv`](evidence/cql_is_norm_results.csv)：

1. **正常对照（单样本 $M=1$，$d=3$，$Q\equiv 0$，$\tau=5.0$，因 $\ln 1 = 0$）**：
   - 归一化 IS（$\operatorname{logsumexp} - \ln 1$）与未归一化 `logsumexp` 均得 `2.079442`（精确值 $3\ln 2$），余量 $\hat\Delta - \tau = -2.920558$，差值 `0.000000e+00`。
2. **最小反例（仅将样本数改为默认 $N=10$，三路 $3N=30$，$d=3$ Hopper 维度，$Q\equiv 0$，$\pi=\mathrm{Unif}([-1,1]^3)$，$\tau=5.0$，$w=1.0$，$T=1.0$）**：
   - 论文附录 F 公式（$2N=20$，减 $\ln 20$）与三路归一化（$3N=30$，减 $\ln 30$）：均精确得 `2.079442`，余量 `-2.920558 < 0`。
   - 官方 `cql.py:253-278`（$3N=30$，漏减 $\ln 30$）：得 `5.480639`（偏高 `+3.401197`），余量 `+0.480639 > 0`。
   - **中心差分梯度核对**（在 $\log\alpha'=0$ 即 $\alpha'=1$ 处验证 $\partial\mathcal{L}_{\alpha'}/\partial\log\alpha'$，步长 $h \in \{10^{-4}, 10^{-6}, 10^{-8}\}$）：
     - 论文公式：`+2.92055846`（三组步长一致，梯度下降缩小 $\alpha'$）。
     - 官方代码：`-0.48063892`（三组步长一致，梯度下降**增大** $\alpha'$，符号完全相反）。
3. **非恒定 $Q(\mathbf{s},\mathbf{a}) = -\|\mathbf{a}\|^2$ 与真实 `TanhNormal(0,1)` 策略（按 `rlkit/torch/distributions.py:31-43` 含雅可比修正、`eps=1e-6`，$d=3$，$\mathbf{a}_{\text{data}}=\mathbf{0}$）**：
   - 精确解析值：$\ln\int_{[-1,1]^3} e^{-\|\mathbf{a}\|^2}\,d\mathbf{a} = 3\ln(\sqrt{\pi}\operatorname{erf}(1)) = 1.203665$。
   - 随 $N$ 增大，归一化 IS 收敛至真值，官方 `cql.py` 则按 $+\ln(3N)$ 持续发散：

| 每路样本数 $N$ | 总样本数 $3N$ | 论文公式 ($2N$, 减 $\ln 2N$) | 三路归一化 ($3N$, 减 $\ln 3N$) | 官方 `cql.py` ($3N$, 未减) | 相对真值偏差 |
|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 0.924337 | 0.859599 | 1.958211 | +0.754546 |
| 10 | 30 | 1.212323 | 1.316744 | 4.717941 | +3.514276 |
| 50 | 150 | 1.115762 | 1.095246 | 6.105881 | +4.902216 |
| 200 | 600 | 1.188204 | 1.155664 | 7.552594 | +6.348929 |
| 1000 | 3000 | 1.188652 | 1.198626 | 9.204993 | +8.001328 |
| 5000 | 15000 | 1.218550 | 1.208266 | 10.824072 | +9.620407 |

4. **典型 D4RL 配置下的有效阈值平移（$N=10$，恒定 $Q\equiv 0$ 时真值差距为 $d\ln 2$）**：
   - `w=1.0, τ=10.0`（arXiv v3 MuJoCo）：$\tau_{\text{eff}} = 10.0 - \ln 30 = +6.5988$。
   - `w=1.0, τ=5.0`（CLI 默认 / Kitchen / Adroit / AntMaze）：$\tau_{\text{eff}} = 5.0 - \ln 30 = +1.5988$。
   - `w=1.0, τ=2.0`（附录 F 初步实验称 $\alpha$ 暴增至百万级）：$\tau_{\text{eff}} = 2.0 - \ln 30 = -1.4012 < 0$（注：因未重训原实验，此处仅记录阈值符号变化，不断言这是原实验 $\alpha$ 暴增的唯一原因）。

### 反向核查、替代解释与社区讨论

1. **固定权重模式不受影响（最强反证边界）**：`verify_cql_is_norm.py` 测试 3 在线性可微网络 $Q_\theta(\mathbf{s},\mathbf{a}) = \theta_0 + \theta_1 a_1$、`with_lagrange=False`、`min_q_weight=5.0` 下做中心差分核对：标量损失相差 $+5\ln 30 = +17.00598691$，但参数梯度 $\nabla_\theta \mathcal{L}_Q$ 的最大差值在 $h=10^{-4}$ 时为 `0.00e+00`、$h=10^{-6}$ 时为 `8.88e-10`（解析值为 0）。因此对固定 $\alpha$ 的实验（含 NeurIPS 2020 正式版 Gym MuJoCo 及 `README.md:39-42` 的 `--lagrange_thresh=-1.0` 命令），本缺陷不改变 Q 网络梯度更新。
2. **离散动作 Atari 分支不受影响**：`atari/batch_rl/multi_head/quantile_agent.py:229` 调用 `tf.reduce_logsumexp(self._replay_net_outputs.q_values, 1)` 对全部离散动作精确求和且不使用拉格朗日阈值，与式 (4) 一致。
3. **固定 $N$ 下的阈值吸收解释**：若训练中固定 $N=10$、`temp=1.0`、`min_q_weight=1.0`，漏减 $\ln(30)$ 等价于把阈值平移为 $\tau - \ln(30)$。两版附录 F 第 29–30 页说明作者曾基于 Q 值曲线在 $\{2.0, 5.0, 10.0\}$ 中筛选 $\tau$，因此不能排除原实验调参过程已在客观上吸收了这一固定偏移；但一旦按 NeurIPS 2020 补充材料第 29 页建议增大 $N$，或按论文文字独立复现并照搬 $\tau=5.0/10.0$，两者将不再等价。
4. **上游讨论与下游沿用**：
   - `aviralkumar2907/CQL#7`（2020-12-22）曾提出 `cql.py:263-271` 缺少 $2N$ 因子，但提问者随后以“$N_1=N_2$ 时 $\ln(2N)$ 可作为常数拆出”自行关闭议题，未指出该常数在 `with_lagrange=True` 下与 $\tau$ 耦合而不抵消，也未指出代码实际为三路 $3N=30$ 样本。另有 `#4`/`#10` 讨论 `q1_next_actions` 与 `obs` 配对、`#23` 询问 `alpha_prime` 与 `min_q_weight` 重复相乘。
   - 经直接核对源码，衍生实现 `young-geng/CQL`（提交 `934b0e8354ca431d6c083c4e3a29df88d4b0a24d`，`SimpleSAC/conservative_sac.py:193-194`）及 `tinkoff-ai/CORL`（`algorithms/offline/cql.py`）均沿用了不减 `log(3 * cql_n_actions)` 的 `torch.logsumexp` 写法。

### 未做项与局限

- 本机未安装 PyTorch、MuJoCo 与 D4RL，未直接执行 `cql.py` 或重训任何离线 RL 基准，故所有数值均为独立 Python 复算与源码静态追踪结果。
- 无法评估补回 $-\ln(3N)$ 后对论文表 1–2（AntMaze、Adroit、Franka Kitchen 等）归一化得分与方法排名的实际影响。

### 附件清单

| 文件 | 来源 | 用途 | 可公开范围与许可 |
|---|---|---|---|
| [`evidence/verify_cql_is_norm.py`](evidence/verify_cql_is_norm.py) | 投稿人自编（零依赖 Python 3.9+） | 复现单样本正常对照、30 样本最小反例、中心差分梯度核对、`with_lagrange=False` 梯度零差反证、`TanhNormal` 随 $N$ 发散测试及可选仓库 AST 校验 | 原创代码，允许公开，MITNC-1.0（No Claude） |
| [`evidence/cql_is_norm_results.csv`](evidence/cql_is_norm_results.csv) | 运行 `verify_cql_is_norm.py` 生成 | 记录正常对照、最小反例与 $N \in \{1,10,50,200,1000,5000\}$ 的完整数值结果 | 原创数据，允许公开，CC BY 4.0 |

### AI 参与与利益关系声明

- 本次调查由独立投稿人在 Google Antigravity 环境中使用 Gemini 模型协助完成论文版本比对、公式独立复推、代码静态追踪、复算脚本编写及文案起草（**未使用 Claude**），操作者核对全部原文、附件与互动预览后决定是否公开。
- 原创代码和文档按 MITNC-1.0（No Claude）授权，原创数据按 CC BY 4.0 授权；所引论文与上游代码片段保留各自原许可，未转载论文原图或大段原文。
- 与论文作者及上述代码库维护者无利益冲突。
