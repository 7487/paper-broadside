# 新主张 · KernelBench（arXiv:2502.10517v1）

## 一句话标题

KernelBench：判分未切 eval，完全相同的 ModelNew 也 0/5 通过？

## 一分钟读懂

KernelBench 测试模型能否把 250 个 PyTorch 计算图改写成更快的 GPU 内核。新实现 ModelNew 须匹配 5 组随机输入的参考输出。Level 2 的 66 题是矩阵乘→Dropout→Softmax，Dropout 会随机清零 20% 数值。评分器未切推理模式，先算参考再算候选，不重置随机数，两次清零位置不同：即使 ModelNew 与参考相同，5 次也全错；切 .eval() 后 5 次全对。本次 CPU 缩小批量对照中，相同实现可能被拒绝。

## 原说法

论文 arXiv:2502.10517v1 第 3.2 节：250 题分三级（100/100/50）。第 3.3 节：按题目形状与精度随机生成输入，比较参考 Model 与 ModelNew 输出，每题 5 组；fast_0 为正确率，fast_p 只算正确且快于基线 p 倍的题。README 第 39 行要求对比 n_correctness 次。

## 动手核对

看 Level 2 的 66_Matmul_Dropout_Softmax：线性层→Dropout(0.2)→Softmax，输入 128×16384，fp32。两份模型同代码、同种子初始化。评测脚本先用种子生成输入，再设同一种子依次跑两个模型的前向。Dropout 仍开启时，两份输出会相同吗？atol=rtol=1e-4 的 allclose 会通过吗？

## 核对结果

CPU 复现（批量缩为 8，其余同题）：两份权重完全相同，两个模型 training=True。5 次最大绝对差 2.24e-4–3.07e-4，均超 1e-4，0/5 通过；改 .eval() 后 5/5 通过（差为 0）。另一含 Dropout 的 Level 2 第 83 题参考输出恒为零，不受影响；250 题中仅第 66 题含有效 Dropout。

## 证据边界

没有 GPU，只在 CPU 上把批量从 128 缩到 8；没跑完整评分脚本，没测任何生成内核，未重算论文的 fast_p 表。只说明本次缩小批量对照（该题默认 fp32）中，相同实现被拒绝；若仅该题失败且其余 249 题全过，上限才为 249/250。fp16/bf16 容差 1e-2，不受此约束；候选刻意操纵随机数可能绕过。不评价模型能力。

## 来源定位

https://github.com/ScalingIntelligence/KernelBench/tree/423217d9fda91e0c2d67e4a43bf62f96f6d104f1 固定提交 423217d：src/kernelbench/eval.py 第 93–102、488–500、559–565、727–806 行；KernelBench/level2/66_Matmul_Dropout_Softmax.py 第 11、22、29、31–35 行；对照 level2/83_Conv3d_GroupNorm_Min_Clamp_Dropout.py 第 12、19、30 行。论文 arXiv:2502.10517v1 第 3.2–3.3 节；README 第 39、48–53 行；kernel_bench_verified PR #3 描述同类 RNG 机制。

## 调查记录

### 固定版本、原文与公开讨论

- **论文**：Anne Ouyang、Simon Guo、Simran Arora、Alex L. Zhang、William Hu、Christopher Ré、Azalia Mirhoseini，*KernelBench: Can LLMs Write Efficient GPU Kernels?*，[arXiv:2502.10517v1](https://arxiv.org/abs/2502.10517)（2025-02-14，CC BY 4.0）。第 3.2 节写明 250 题分三级：Level 1 100 题、Level 2 100 题、Level 3 50 题；第 3.3 节写明正确性是对 5 组随机输入比较参考 Model 与 ModelNew 的输出，并定义 fast_0 为正确率、fast_p 为「正确且加速比 > p」的题占比。本稿只针对这 250 题（Levels 1–3）；仓库后来新增的 Level 4（20 题）不在论文范围，也不在本稿主张内。
- **代码版本**：`ScalingIntelligence/KernelBench` 固定提交 [`423217d9fda91e0c2d67e4a43bf62f96f6d104f1`](https://github.com/ScalingIntelligence/KernelBench/tree/423217d9fda91e0c2d67e4a43bf62f96f6d104f1)（`main`，提交时间 2026-03-05T08:38:15Z；2026-12-30 通过 GitHub API 查询仍为 `main` 最新提交）。该提交下四个文件的 git blob SHA-256 为：`src/kernelbench/eval.py` `b42ce1268ec64ee7274db307ab98945c1e868792b54689554014b28c41787ee6`；`KernelBench/level2/66_Matmul_Dropout_Softmax.py` `7a8bcefb75586bbf0acfcdeb0e8391c8881548fe9b55844c0033a96e9f898a29`；`KernelBench/level2/83_Conv3d_GroupNorm_Min_Clamp_Dropout.py` `223d45d8423c55369bd0b1277abca1d358a28ad77cf7661f1c6e602c856a694a`；`README.md` `5428d91bcdebbfb09fbe97608177d485a3babfe0ea6dac7ab3c0dee809fa4196`。仓库 LICENSE 为 MIT 许可文本；本稿不再分发其源码，脚本按固定提交读取公开文件。
- **默认口径**：`eval_kernel_against_ref` 的默认精度是 `torch.float32`（`eval.py:408`），`get_tolerance_for_precision` 对 fp32 返回 `1e-4`（`eval.py:95`），fp16/bf16 返回 `1e-2`（`eval.py:97-98`）；`run_and_check_correctness` 默认 `num_correct_trials=5`；仓库 `scripts/eval_from_generations.py:143`、`generate_and_eval_single_sample.py:51` 等脚本的默认精度也都是 `"fp32"`。
- **公开讨论**：在上游 `ScalingIntelligence/KernelBench` 用 GitHub 搜索 issue/PR（2026-12-30）检索 `dropout`、`training mode`、`RNG`、`stochastic`、`66_Matmul`、`83_Conv3d`、`eval mode`、`model.eval`、`deterministic correctness` 等词，**没有**找到这条 eval 模式/RNG 问题的报告；命中的 issue 属于其他问题：#151（整数输入被强转 float 导致 L1-95）与 #185/#152（相关 PR）、#165（4 个 Level 1 题返回全零也能过）、#172（8 个题的参考实现不能当正确性测试）、#171（计时循环复用同一输入、可记忆化）、#74（维护路线图）。在 paper-broadside 的登记与投稿、以及可见 PR 标题中检索 `KernelBench`、`66_Matmul`、`Dropout`，未发现同题案件。
- **相关但不在同一仓库**：另一个公开仓库 [`facebookresearch/kernel_bench_verified`](https://github.com/facebookresearch/kernel_bench_verified)（不是 GitHub fork；推送日期 2026-07-17）的 [PR #3 "Fix RNG alignment for stochastic correctness checks"](https://github.com/facebookresearch/kernel_bench_verified/pull/3)（2026-09-01 打开，仍为 open，作者 FanxwGit）描述了同一机制：顺序跑参考与候选时 RNG 前进，training-mode Dropout 得到不同掩码，连 pass-through 候选也会报错；该 PR 在参考前向之前保存 CPU/CUDA RNG 状态、候选前恢复，并加入 identical training-mode Dropout 回归测试。**因此「同一 dropout 模型因 RNG 错位而失败」并非本稿首次公开描述**；本稿新增的是对 canonical KernelBench 仓库固定提交的核对：在论文的 250 题范围内逐题确定受影响集合（只有 Level 2 第 66 题），给出 CPU 可复现的 identical-ModelNew 对照，并验证第 83 题因参考输出恒为零而不受影响。另注意该 PR 只对齐 RNG、不切 eval 模式；若照它的修法，一个正确内核仍必须复现参考实现的随机掩码才能过，这不是推理基准应有的判定。

### 代码路径与最小反例

- **模型构造**：`eval.py:488-500` 用 `Model(*init_inputs)` 构造参考模型；`eval.py:559-565` 用 `ModelNew(*init_inputs)` 构造候选；两处前后只调用 `set_seed`，`eval.py` 全文没有 `.eval()` 或 `.train()`（脚本静态核对：0 处），所以两个模块都保持 `nn.Module` 默认的 `training=True`。
- **五次试验**：`run_and_check_correctness`（`eval.py:727` 起）先 `torch.manual_seed(seed)` 生成 5 个 trial seed（`eval.py:760-764` 附近）；每个 trial：`set_seed(trial_seed)` → `get_inputs()` → `set_seed(trial_seed)` → `model = original_instance.to(...)` → `set_seed(trial_seed)` → `model_new = new_instance.to(...)` → `output = model(*inputs)`（`eval.py:777`）→ `output_new = model_new(*inputs)`（`eval.py:782`）。两次前向之间没有保存/恢复 RNG。
- **题目**：`KernelBench/level2/66_Matmul_Dropout_Softmax.py` 第 11 行 `self.dropout = nn.Dropout(dropout_p)`、第 22 行 `x = self.dropout(x)`、第 29 行 `dropout_p = 0.2`、第 31–35 行输入固定为 128×16384（`torch.rand`）且构造参数为 16384/16384/0.2。
- **最小反例**：令 `ModelNew` 与 `Model` 是同一个类、同一份种子初始化的两份权重（脚本验证 `torch.equal` 逐参数为 True）。第 1 次 trial 参考前向把 20% 的 logits 置零并消耗随机数，候选前向从已推进的 RNG 状态取到另一组掩码，softmax 输出不同；后续 4 次同样。实测 0/5 通过。把两个模型切换为 `.eval()` 后 dropout 关闭，输出逐位相同，5/5 通过。这说明失败的原因只在评测时的训练模式与 RNG 顺序，而不在候选实现。
- **候选条件与受影响集合**：Level 1 的 100 个文件不含 dropout；Level 2 只有第 66、83 两题含 `nn.Dropout`（均 `dropout_p=0.2`）；Level 3 有 23 个文件出现 dropout 字样，但构造参数均为 0.0 或默认 0（VGG16/19、DenseNet121/201、SqueezeNet、MobileNetV2、VisionTransformer、SwinMLP/SwinTransformerV2、CVT、LSTM/GRU 系列、MiniGPT 的 attn/resid pdrop 等；本稿逐文件人工核对）。第 83 题虽含 Dropout(0.2)，但其 `forward` 先 `torch.min(x, 0.0)` 再 `torch.clamp(x, min=0.0, max=1.0)`，输出对任何输入恒为全零，dropout 作用在零上没有影响；脚本用与第 66 题相同的流程跑第 83 题，training/eval 两种模式均为 5/5、最大差 0，并确认参考输出非零元素数为 0。因此 250 题中，只有第 66 题同时满足「含非零 Dropout」和「参考输出不是常数」这两个条件；本稿的实测只覆盖这一题的 CPU 缩小批量对照。

### 数值复现

证据脚本 [evidence/verify_kernelbench_dropout.py](evidence/verify_kernelbench_dropout.py) 只依赖 Python 标准库与 `torch`。默认模式用 HTTPS 从 GitHub raw 按固定提交读取上述 4 个文件并逐一核对 SHA-256；也可用 `--repo PATH` 从本地 clone 的 `git show 423217d:...` 读取（同样核对 SHA-256）。静态核对 `eval.py` 中 `.eval()/.train()` 出现 0 次、两次前向之间无 `set_seed`、fp32 容差 1e-4；随后原样执行 shipped 的第 66 题源码，按评测器的构造/取种/前向顺序在 CPU 上跑 5 个 trial（批量从 128 缩为 8，其余不变）。完整输出见 [evidence/verify_output.txt](evidence/verify_output.txt)。

本次运行环境：Windows，Python 3.11.9，torch 2.5.1+cu121，`torch.cuda.is_available() == False`。实际输出摘要：

```
[static] occurrences of .eval()/.train() in eval.py: 0
[static] eval.py: set_seed L65; run_and_check_correctness L727; reference forward L777;
         candidate forward L782; allclose L804; fp32 tolerance L95 = 1e-4; no reseed between the two forwards

[L2-66 Matmul-Dropout-Softmax] reduced batch=8; init_inputs=[16384, 16384, 0.2];
  identical weights=True; training flags ref=True new=True
  trial 0: allclose=False  max_abs_diff=3.027e-04
  trial 1: allclose=False  max_abs_diff=3.069e-04
  trial 2: allclose=False  max_abs_diff=2.320e-04
  trial 3: allclose=False  max_abs_diff=2.856e-04
  trial 4: allclose=False  max_abs_diff=2.237e-04
  identical ModelNew, training mode: 0/5 passed
  identical ModelNew, eval mode    : 5/5 passed
  reference output identically zero on trial 0: False

[L2-83 Conv3d-GroupNorm-Min-Clamp-Dropout (contrast, reference is constant zero)]
  training mode: 5/5 passed; eval mode: 5/5 passed; reference output identically zero on trial 0: True
```

汇总：在本次 CPU 缩小批量对照中，identical ModelNew 在默认训练模式下 0/5 通过、切到 eval 模式 5/5 通过（第 66 题）；论文 250 题里只有这一题同时含非零 Dropout 且参考输出并非常数。**若该题在所有运行条件下都判失败、其余 249 题全部通过，fast_0/fast_p 的条件上限才是 249/250（99.6%）**。一次固定环境、5 组输入的结果不能推出所有随机种子、等价实现或设备都必然失败；也不等于其余 249 题容易，亦未重算论文表格中的任何模型分数。

### 解释、影响边界与未做项

- **最可能的解释**：评测脚本是为「推理输出对比」设计的，但没有把两个 `nn.Module` 放进 eval 模式，也没有为候选前向恢复参考前向消耗掉的 RNG。作者在其他地方处理过相邻问题（例如 `check_for_excessive_speedup` 阈值标记、#165/#172 的容差与退化参考讨论），但这一条对 canonical 仓库仍是缺失的。
- **能说明什么**：在本次 CPU 缩小批量对照（固定提交 `423217d`、默认 fp32、5 组输入、批量 8）中，第 66 题上连参考实现的完整副本都被判 0/5；切到 eval 模式则 5/5。这给出一个可复核的反例：按设计应让「相同实现通过」的判分，在该设置下没有做到。若这一失败在所有随机种子、等价实现和设备上都成立，该题才始终不能在 `fast_0`/`fast_p` 中计分，届时条件上限为 249/250（99.6%，少 0.4 个百分点）；本稿没有验证这一普遍性。
- **不能说明什么**：没有 GPU 实测（CPU 上复现了完全相同的 PyTorch 前向与判分逻辑，但未调用 `torch.cuda.synchronize`/`torch.cuda.manual_seed` 的路径）；没有跑完整的 `scripts/run_and_eval`、没有生成任何 CUDA/Triton 内核、没有重算论文 Figure 2/3 或任何模型的 fast_p。论文报出的 fast_1 在 0–36% 之间；即使该失败在所有条件下成立，这一题也只对应 0.4 个百分点的条件上限，远高于论文的实际水平，所以**不主张论文已发表的数字被系统性歪曲**，也不主张排名变化。本稿只报告一个判分反例及其条件上限，不评价模型能力。
- **其他解释与反例**：候选若在 `forward` 内重设全局 RNG（`torch.manual_seed`）恰好复现参考掩码，或直接操纵评测内部状态，可能通过；这属于针对评测器的取巧，不是正常内核行为。使用 fp16/bf16 时容差为 1e-2，第 66 题的输出差（约 3e-4）会落在容差内，因此本结论限定在默认 fp32。第 83 题不在受影响集合内；它「参考输出恒为零、全零候选也能过」是另一类问题（与本稿主张分开，未在此提交）。
- **未做**：未测试其他精度/设备/lasthorizon 设置；未验证 `ModelNew` 若调用 `self.eval()` 之外的等价写法（例如只在 `forward` 里关 dropout）会怎样（按代码会与仍开启 dropout 的参考输出不同，仍失败，但未单独跑）；未检查全部 270 个题（Level 4 的 20 题在论文的 250 题之外，且该提交下另受整数输入被强转的问题 #151 影响）；未做独立第三方人工复核。
- **建议**：(1) 在 `run_and_check_correctness`（以及计时比较）对 `model` 与 `model_new` 统一调用 `.eval()`，把「正确」定义为推理输出相等，而不是随机掩码相等；(2) 若保留训练模式，至少在候选前向恢复参考前向消耗的 RNG，并把这一规则写进文档；(3) 加一个「identical ModelNew」回归用例覆盖所有含 dropout 的题，并把 `excessive_speedup` 等标记的处理写清。

### 复核方式

```bash
# 方式一：不克隆，直接按固定提交从 GitHub 取 4 个文件并核对 SHA-256（需要网络）
python evidence/verify_kernelbench_dropout.py

# 方式二：用本地 clone（推荐，可离线）
git clone https://github.com/ScalingIntelligence/KernelBench.git
git -C KernelBench checkout 423217d9fda91e0c2d67e4a43bf62f96f6d104f1
python evidence/verify_kernelbench_dropout.py --repo ../KernelBench
```

依赖 Python 3.10+、`torch`（无 GPU 也可）；本次运行使用 Windows / Python 3.11.9 / torch 2.5.1+cu121。脚本只读取固定提交的 4 个文件并执行第 66、83 题的原始题目代码；不修改检出、不下载数据、不联网（`--repo` 模式）。默认模式只访问 `raw.githubusercontent.com`。输出中的 SHA-256 是 git blob 字节（LF）的哈希；在 Windows 工作区若发生 CRLF 转换，直接对工作区文件计算哈希可能不同。

### 附件清单

| 文件 | 用途 | 来源与许可 | 可公开范围 |
| --- | --- | --- | --- |
| [evidence/verify_kernelbench_dropout.py](evidence/verify_kernelbench_dropout.py) | 核对固定提交与 4 个文件的 SHA-256；静态检查 `eval.py` 的评分顺序与容差；在 CPU 上按评测器的种子/前向顺序运行第 66 题（主实验）与第 83 题（对照），输出 5 次试验的差值与通过数 | 本次独立编写的原创脚本（Python 标准库 + torch）；按仓库规则以 MITNC-1.0 提供；不内嵌或再分发 KernelBench 源码（运行时按固定提交读取） | 完全公开，不含隐私、密钥或受限材料 |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 固定提交上的完整运行输出（环境、哈希、静态检查、两题逐 trial 结果与汇总） | 本次运行生成，按 CC BY 4.0 提供 | 完全公开，仅含公开代码位置、公开数值与汇总 |

### AI 参与与利益关系

本调查的选题、源码与论文阅读、脚本编写、复算与草稿撰写由 AI 助手（DeepSeek）完成；与 KernelBench 作者、Stanford Scaling Intelligence、Meta 或相关论文作者无利益关系。公开 PR 前由操作者核对正文、附件与预览并确认公开；尚未经过独立第三方人工科学复核。上游 `ScalingIntelligence/KernelBench` 代码为 MIT 许可，论文为 arXiv CC BY 4.0（arXiv:2502.10517v1）；本稿只链接并按固定提交读取公开文件，不再分发。`facebookresearch/kernel_bench_verified` 的 PR #3 仅作为公开讨论引用，未复制其代码。
