# 新主张 · SWE-bench（arXiv:2310.06770）

## 一句话标题
SWE-bench 把未运行的 XFAIL 修复测试计入成功

## 一分钟读懂
SWE-bench 想测补丁是否真的修好 GitHub 问题。上游 Issue #654 记录固定 Verified 实例 `scikit-learn__scikit-learn-14141` 的 FAIL_TO_PASS 测试被 `xfail(run=False)` 标记后，pytest 报 XFAIL，测试体没有运行；评分器却把 XFAIL 当作通过，连同两个正常通过项给出 RESOLVED_FULL。换成 SKIP，同一补丁变为未解决。本文实测评分路径，不重算模型分数。

## 原说法
论文把 resolved 定义为补丁应用且关联测试通过，并用 FAIL_TO_PASS 测试验证问题已修复。按这个定义，未执行的测试不应证明补丁解决了问题。

## 动手核对
在投稿包根目录，把 `--upstream` 指向固定提交 `02e7a74f`，运行 `python3 evidence/verify_swebench_xfail_f2p.py --upstream <checkout> --output-dir evidence/run-output`，覆盖 F2P 六状态与 P2P 对照。

## 核对结果
脚本直接加载上游 `get_eval_tests_report`。XFAIL 与 PASSED 都进入 F2P success，结果为 RESOLVED_FULL；SKIPPED、FAILED、ERROR 和缺失进入 failure。P2P 的 XFAIL 仍保留为维护成功。导入桩只覆盖未调用的解析器，状态变体使用真实测试名，不是完整 pytest 运行。

## 证据边界
这证明固定评分器接受“未执行但报告 XFAIL”的 F2P 状态，不能推出所有 SWE-bench 任务或历史榜单都受影响。P2P 的 XFAIL 有不同语义，修复应只收紧 F2P。要量化影响，还需逐实例核对日志和数据版本。

## 来源定位
https://arxiv.org/abs/2310.06770 §2.1–§2.3、附录 A（任务解析与测试通过定义）。 https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e/swebench/harness/grading.py 固定提交，`test_passed` 第85–91行、`test_failed` 第101–109行、报告分支第208–247行。 https://github.com/SWE-bench/SWE-bench/issues/654 真实复现与角色限定修复讨论。

## 调查记录
运行目录是投稿包根目录。先执行 `git clone https://github.com/SWE-bench/SWE-bench.git ../SWE-bench` 和 `git -C ../SWE-bench checkout 02e7a74ffd0b707aab73d203fe87bdc7c76afc8e`，再新建 `evidence/run-output` 并按上段命令运行。固定上游 `SWE-bench/SWE-bench@02e7a74ffd0b707aab73d203fe87bdc7c76afc8e` 的 `swebench/harness/grading.py` SHA-256 为 `a095273010175001a6779e365b3b77abb8657c7ac2e4f80b4bc360faa6f09483`。Verified 数据固定提交为 `78f471bf655a3137b2e8a75af1501690ec009ec3`，实例 `scikit-learn__scikit-learn-14141` 的真实字段是一个 F2P：`sklearn/utils/tests/test_show_versions.py::test_get_deps_info`，以及两个 P2P：`test_get_sys_info`、`test_show_versions_with_blas`。上游 Issue #654 记录同一实例的 `2 passed, 1 xfailed` 被报告为 resolved，而把标记改为 skip 后为 false。见证脚本只用 Python 标准库，校验 SHA-256 后通过轻量导入桩直接加载上游报告函数，没有复制上游源码，也没有运行 Docker、pytest 或模型。`evidence/results.json` 和 `evidence/upstream-run.log` 保留十个分支的实跑结果，含正常、XFAIL、SKIPPED、FAILED、ERROR、缺失、P2P 维护和 FAIL_ONLY 边界；`evidence/dedup-proof.txt` 是四重零命中记录；`evidence/sources.json` 记录链接、版本、位置、HTTP 200 与哈希；`evidence/share-card.txt` 是脱离正文可传播的证据卡；`evidence/interactive-card-record.md` 记录本地 Astro `/contribute/` 三步切换、独立复制卡与遮蔽论文名可读性复核。本稿原创代码与文档按 MITNC-1.0（No Claude），原创结构化数据与元数据按 DATA-LICENSE.md 的 CC BY 4.0；第三方材料仅链接和哈希，不重新授权。AI（当前 Codex GPT-6.3 Astra）参与选题、检索、脚本、运行和起草，无与作者或维护者的利益关系，未提交 PR。
