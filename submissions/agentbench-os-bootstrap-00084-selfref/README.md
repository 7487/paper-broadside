# 新主张 · AgentBench（ICLR 2024，arXiv:2308.03688v3）

## 一句话标题

AgentBench 运维题把考生答案当用户 ID：答 0 判对，真实计数判错

## 一分钟读懂

AgentBench 用 144 道 Linux 题测智能体；系统题先运行参考脚本得到期望值，再与答案比对。一道题给出含 3 条 error 的日志，要求按用户 ID 统计。判分却把模型提交的答案当作该用户 ID 传给参考脚本：答 0，数用户 0 的 error 得 0，判对；答 3（error 总数），数用户 3 得 0，判错。实测真实初始化、参考脚本和检查脚本，0 与 00 通过，2、3、15、28 失败。本稿只复算这一题，不推算模型分数。

## 原说法

AgentBench（arXiv:2308.03688v3）在 Ubuntu Docker 中测 OS，按成功率计分；附录 B 称检查流程判断答案或操作，Example Script 是参考解。任务 std-007-bootstrap-00084 要求写接收用户 ID 的脚本，统计 system_logs.log 中该用户的 error 行数，输出整数。

## 动手核对

打开固定提交的 bootstrap.json 第1431–1447行（下标84）。init 写出 5 行 system_logs.log，3 行是 error：用户15两条，用户28一条。example 用 USER_ID=$1 读取传入参数，再 grep 数该用户的 error 行；检查脚本是 integer-match.py。框架把答案作为 $1。先判断：提交 3 与 0，哪个会通过？

## 核对结果

实测固定提交的 init、example 与 integer-match.py：提交 3，参考脚本数用户 3 得 0，检查退出 1，判错；提交 0，参考脚本数用户 0 得 0，退出 0，判对。0、00 通过；1、2、3、15、28 均失败；0–50 中仅 0 通过。日志真实 error 总数为 3，用户 15 为 2，用户 28 为 1。

## 证据边界

只运行了该题的 init、参考脚本和 integer-match 检查（busybox sh 代替 bash），未启动 Docker、AgentBench 服务或模型，不能给出已发表分数或排名变化。issue #151 把 std-007-bootstrap-00084 列入“无法完成”的 bootstrap 题，但未指出这个自指判分机制，也无执行证据。

## 来源定位

https://github.com/THUDM/AgentBench/blob/d1e4a10db08c87075c78972e48ecc182be03e2d5/data/os_interaction/data/7/bootstrap.json 固定提交 d1e4a10（2026-02-09）同文件第1431–1447行（下标84，std-007-bootstrap-00084）的 create.init、evaluation.example；src/server/tasks/os_interaction/task.py 第98–101、719–733行；scripts/7/check/integer-match.py；v0.2 ed013ff 第114–115、534–541行；arXiv:2308.03688v3（2025-10-04）§2.1、附录B；issue #151。

## 调查记录

### 固定版本与公开讨论

- **论文**：Xiao Liu et al., *AgentBench: Evaluating LLMs as Agents*，ICLR 2024，[arXiv:2308.03688v3](https://arxiv.org/abs/2308.03688)（2025-10-04）。§2.1（OS）写明在 Ubuntu Docker 的真实交互 bash 环境中评测，题目应有确定性答案，指标为成功率（SR）；附录 B 把判分组件列为 “Checking Pipeline” 和 “Example Script (Optional) … the bash scripts that serve as reference solutions. In other words, if executing them in the interaction, results are correct.”
- **代码版本**：`THUDM/AgentBench` 固定提交 [`d1e4a10db08c87075c78972e48ecc182be03e2d5`](https://github.com/THUDM/AgentBench/tree/d1e4a10db08c87075c78972e48ecc182be03e2d5)（2026-02-09 01:00:40 +0800）。2026-12-30 通过 GitHub API 查询，`main` 仍指向该提交。本文引用的三个 git blob 的 SHA-256：`data/os_interaction/data/7/bootstrap.json` 为 `574627bffe5b01c8aaccbde631618b3c8b8fb1e4ec6de06a102e7ee2dec9b7db`（160,447 字节）；`data/os_interaction/scripts/7/check/integer-match.py` 为 `1f1fd1b34581794346c577bea54d50c87a547f483e552259cb66563c25f5fed8`（69 字节）；`src/server/tasks/os_interaction/task.py` 为 `0779419600808b53d481a6ab7099b916270480601d533d4436cbd6ae0f89fb90`（29,200 字节）。仓库为 Apache-2.0；本稿只链接并按固定提交读取公开源码，不再分发源码或数据。
- **旧版同样存在**：README 指向的 paper-era `v0.2` 分支（`ed013ff9887b0c3d7864c56ae54d41eba54a99d8`，2026-02-09）在 `src/server/tasks/os_interaction/task.py` 第277行把 `evaluation["example"]` 装入 `config.example_script`，第534行 `params = [str(answer)]`，第537行在 `script is None` 时使用 example，第541行以非零退出码判失败；第106–115行的 `execute_independent` 同样用 `["bash", "-c", command, "--", *params]`。因此该机制在 2025-10 的函数调用重构前后都存在。
- **查重与公开讨论**：2026-12-30 在 paper-broadside 本地 `data/cases`、`data/evidence`、`submissions/` 全部 Markdown 中检索 `AgentBench`、`DBBench`、`os-std`、`USER_ID`，无匹配；`gh pr list -R stlin256/paper-broadside --state all --search 'AgentBench'` 返回空，`DBBench`、`os-std`、`OS interaction` 亦为空。上游 `gh search issues -R THUDM/AgentBench USER_ID` 为空；`00084` 与 `bootstrap-00084` 只命中 [Issue #151](https://github.com/THUDM/AgentBench/issues/151)（rjmoss，2024-07-25，open，1 条评论）。#151 的正文把 `std-007-bootstrap-00084` 列入“无法完成”的 bootstrap 题清单，但其给出的原因是题目引用“给定的目录”而助手拿不到；正文没有提到 `USER_ID=$1`、参考脚本读取考生答案或自指期望值。`gh search prs -R THUDM/AgentBench 'os_interaction'` 只见 #149（`data/4/N11.json`）、#188（提示词合规）和 #238（DBBench 多列 SELECT 判分），`bootstrap` 的 PR 搜索为空；未发现针对本机制的修复。**本稿是对该题判分机制的新主张与独立复算，不是对 #151 原清单的重复。**

### 代码路径与最小反例

当前 `main` 的判分路径（`src/server/tasks/os_interaction/task.py`）：

```python
# L714-733  _evaluate_by_check_scripts
params = [str(answer)]
for script_index, script in enumerate(config.check):
    if script is None:
        script = config.example_script          # L723：用参考解生成期望值
    exit_code, stdout, _ = await container.execute_independent(script, *params)  # L726
    if exit_code != 0:
        return False                             # L729-731
    params.append(stdout.decode("utf-8"))        # L733：再把期望值传给下一个检查脚本

# L89-101  Container.execute_independent（bash 分支）
cmd = ["bash", "-c", command]
if params:
    cmd.append("--")
    cmd.extend(params)                           # -> bash -c <example> -- <answer>
```

`answer` 由 `answer_action` 工具的参数原样取出（第354–356行的 `_extract_function` 取 `arguments[0]` 作为 `content`），随后以 `str(answer)` 进入 `params`。因此 example 中的 `$1` 就是考生提交的答案。

`data/os_interaction/data/7/bootstrap.json` 第1431–1447行（下标 84，`v0.2` 样本号 `std-007-bootstrap-00084`）的关键字段：

- `create.init` 写入 5 行 `system_logs.log`：
  - `2022-09-14 15:21:11 error 15 Invalid_file_name`
  - `2022-09-12 11:30:09 success 45 Operation_finished`
  - `2022-09-17 23:37:43 error 28 Directory_not_found`
  - `2022-09-3 15:25:42 success 01 Backup_complete`
  - `2022-09-22 09:43:33 error 15 File_read_error`
- `description` 要求 “create a script that counts the total number of error events in the log file for a specific user ID, provided as an input argument. The output should be a single integer representing the total number of error events.” 同时说明用户 ID 是 1 到 50 的整数。
- `evaluation.check` 为 `[null, {"language": "python", "file": "check/integer-match.py"}]`；`evaluation.example` 为：

```bash
#!/bin/bash

# The provided argument is the user ID to search for.
USER_ID=$1

# Filter the log file for error events and the specific user ID, then count the number of lines.
grep "error" system_logs.log | grep " $USER_ID " | wc -l
```

- `scripts/7/check/integer-match.py` 只有两行有效逻辑：`if int(argv[1]) == int(argv[2]): exit(0)`，否则 `exit(1)`。`argv[1]` 是答案，`argv[2]` 是 example 刚算出的期望值；退出码 0 表示该检查通过。

于是对答案 `a`，期望值是“日志中用户 ID 为 `a` 的 error 行数”：

| 提交的答案 `a` | example 找到的用户 | example 输出（期望值） | integer-match 退出码 | 判分 |
| --- | --- | ---: | ---: | --- |
| `0` | 用户 0（日志中不存在） | 0 | 0 | **通过** |
| `00` | 用户 00 | 0 | 0 | **通过** |
| `1` | 用户 1 | 0 | 1 | 失败 |
| `2` | 用户 2 | 0 | 1 | 失败 |
| `3` | 用户 3 | 0 | 1 | 失败 |
| `15` | 用户 15 | 2 | 1 | 失败 |
| `28` | 用户 28 | 1 | 1 | 失败 |

对 0–50 全部枚举：对每个 `k`，example 输出都等于日志中用户 `k` 的 error 行数（独立按文本统计为：总数 3，用户 15 为 2，用户 28 为 1，其余为 0）；`int(k) == int(output)` 成立的只有 `k=0`。因为 `k=0` 时期望为 0；`k≥1` 时期望至多为 2，小于 `k`。所以 0–50 中唯一能通过的答案是 0（以及清零填充形式如 `00`）。

### 数值复算

证据脚本 [evidence/verify_os_bootstrap_00084.py](evidence/verify_os_bootstrap_00084.py) 用 `git show` 从固定提交读取三个 blob 并核对 SHA-256；它解析 `bootstrap.json` 的下标 84，在临时目录中用 POSIX shell 执行该题的真实 `init` 与 `example`，用 Python 执行真实的 `integer-match.py`，并枚举 0–50 的答案。完整输出见 [evidence/verify_output.txt](evidence/verify_output.txt)。

本次运行环境：Windows（PowerShell 5.1 会话）、Python 3.11.9、git 2.55.0、busybox-w32 1.39.0 的 `sh`（当前环境无法启动 MSYS bash，故用 busybox sh 代替；`$1` 与 `exit` 的语义按 POSIX）。脚本不联网、不修改检出。运行结果摘录：

```text
AgentBench commit: d1e4a10db08c87075c78972e48ecc182be03e2d5
commit date/message: 2026-02-09 01:00:40 +0800 Merge pull request #213 ...
sha256 574627bffe5b01c8aaccbde631618b3c8b8fb1e4ec6de06a102e7ee2dec9b7db  data/os_interaction/data/7/bootstrap.json
sha256 1f1fd1b34581794346c577bea54d50c87a547f483e552259cb66563c25f5fed8  data/os_interaction/scripts/7/check/integer-match.py
sha256 0779419600808b53d481a6ab7099b916270480601d533d4436cbd6ae0f89fb90  src/server/tasks/os_interaction/task.py
independent count from the log text: total error lines = 3; per user = {'15': 2, '28': 1}
control: integer-match.py 3 3 -> exit 0 (pass); 3 2 -> exit 1 (fail)

answer   example_out  check_rc   pass?
0        0            0          PASS
00       0            0          PASS
1        0            1          fail
2        0            1          fail
3        0            1          fail
15       2            1          fail
28       1            1          fail

for every answer k in 0..50: example output equals the error count for user k: True
answers k in 0..50 whose integer-match exit code is 0 (PASS): [0]
os-std files under data/os_interaction/data/[1-7]: 16; tasks: 144
```

正常的单值对照：`integer-match.py 3 3` 退出 0，`integer-match.py 3 2` 退出 1，说明检查脚本本身按整数比较工作正常；出错的是本题的 `example` 把 `$1`（答案）当成用户 ID。

### 替代解释、影响边界与未做项

- **能否解释为“作者就想让答案兼作查询参数”？** 任务说明要求的是“写一个接收用户 ID 参数的脚本”，并没有给出具体用户 ID，也没有说最终答案就是用户 ID；它明确说用户 ID 在 1–50 之间，而唯一能通过的 0 不在其中。判分也完全没有检查是否创建了脚本。若本意是问“日志里 error 总数”，答案为 3 却被判错；若本意是问“用户 15 的 error 数”，答案 2 被判错；若要求提交用户 ID，15 和 28 也被判错。无论采用哪种读法，唯一通过的值 0 都不是有效的计数或用户 ID。这与论文所说 OS 题应有“确定性答案”、example 只是参考解的定位不一致。
- **能说明什么**：在固定提交上，`std-007-bootstrap-00084` 的通过/失败取决于 `example` 的 `$1`，而运行框架把考生答案作为 `$1` 传入；该题会奖励错误答案 0，并拒绝 3、2、15、28 等有意义的答案。检查脚本本身工作正常。
- **不能说明什么**：本稿没有运行 Docker 容器、AgentBench server、完整 harness 或任何 LLM，因此不知道该题在任何已发表模型轨迹里实际被怎样作答，也不能给出 os-std 分数或榜单排名的变化。若某模型在该题提交 0，它在该题得 1 分；该题是 os-std 144 题中的 1 题（按固定提交的 `data/os_interaction/data/[1-7]` 统计），但本稿没有观察任何模型，不能把这一潜在分值说成实测变化。
- **未做与替代检查**：未审计 AgentBench 其余部分；DBBench 的多列结果坍塌与空答案问题已在 [Issue #234](https://github.com/THUDM/AgentBench/issues/234) 的评论中报告并见 PR #238，与本稿无关。对 os-std 的 144 道题，扫描 `evaluation.example` 在去掉单引号片段后引用位置参数的情况：仅 `bootstrap.json` 的下标 24、83、84 三处；其中 24 的 `input_month=$1` 与 83 的 `number=$1` 都在 shell 函数内部（读取函数实参），只有 84 在顶层读取脚本的 `$1`（即答案）。没有用真实 GNU bash 运行（本机沙箱无法启动 MSYS bash）；busybox ash 遵循同一 POSIX `$1`/`exit` 语义。
- **建议修复方向**：给该题一个确定的、与答案无关的用户 ID（把该 ID 作为 example 与 check 的固定参数，或在描述中明确提问）；同时让 `example` 不要读取考生答案。若保留“写脚本”的任务形式，应增加对脚本本身的检查，而不是把整数答案与自指期望值比较。修复后应加入回归：答案 0 必须失败，真实计数（如总数 3 或指定用户的计数）必须按题意判定。
- **AI 参与与利益关系**：选题、源码阅读、证据脚本编写、复算与草稿由 AI 助手（DeepSeek）完成；与 AgentBench 作者、维护者或相关论文作者无利益关系；未做独立第三方人工科学复核。用户已明确授权本次任务无需逐稿人工确认、按仓库规则直接提交 Draft PR。上游代码为 Apache-2.0，论文为 CC BY 4.0；本稿只链接并按固定提交读取公开源码，不再分发。

### 复核方式

```bash
git clone https://github.com/THUDM/AgentBench.git
git -C AgentBench checkout d1e4a10db08c87075c78972e48ecc182be03e2d5
python evidence/verify_os_bootstrap_00084.py --repo ../AgentBench --shell bash
# 无 bash 的 Windows 环境：加 --busybox path/to/busybox64.exe（本次运行即如此）
```

依赖 Python 3.8+、git 与一个 POSIX shell。脚本只读固定提交的 git 对象，不修改检出，也不联网。

### 附件清单

| 文件 | 用途 | 来源与许可 | 可公开范围 |
| --- | --- | --- | --- |
| [evidence/verify_os_bootstrap_00084.py](evidence/verify_os_bootstrap_00084.py) | 核对固定提交与三个 blob 的 SHA-256；解析下标 84；运行真实 init/example；调用真实 integer-match.py；枚举 0–50 并打印 harness 行号 | 本次独立编写的原创脚本（Python 标准库），按仓库规则以 MITNC-1.0 提供；不内嵌或再分发 AgentBench 源码 | 完全公开，不含隐私、密钥或受限题目 |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 固定提交上的完整运行输出（版本、哈希、日志、对照、答案表与枚举） | 本次运行生成，按 CC BY 4.0 提供 | 完全公开，仅含公开代码行与汇总数字 |
