# 新主张 · SWE-bench Multimodal（arXiv:2410.03859v1）

## 一句话标题

SWE-bench Multimodal：OpenLayers 新增渲染测试全失败，仍可判修复成功

## 一分钟读懂

SWE-bench 用真实开源仓库的修 bug 任务考编程智能体。OpenLayers 的题目 13069 修的是读取 GeoTIFF 影像时的统计归一化，测试补丁新加 `cog-math`、`cog-stats` 两个渲染测试。但通过条件只列了无关的图标透明度测试 `icon-opacity`；两个新测试需要的 `.tif` 输入又没有随二进制附件提供。结果，新测试即使全部报错，只要图标测试通过，判分仍写 `resolved=True`。这影响该题能否验证真正修复的代码。

## 原说法

SWE-bench 要求补丁通过 fail-to-pass（F2P）和 pass-to-pass 测试才算 resolved。实例 `openlayers__openlayers-13069` 修 `GeoTIFF.js`，测试补丁新增两个 GeoTIFF 渲染测试，但 `FAIL_TO_PASS` 只列 `icon-opacity`，P2P 为空。

## 动手核对

看该实例新增哪两个 case、`FAIL_TO_PASS` 列了谁。用固定提交的 `parse_log_openlayers` 解析最小日志：`icon-opacity` 为 `ok`，两个新测试为 `mismatch`，退出码 1。再调用真实 `get_eval_report(..., eval_type='fail_only')`：新测试都失败时，整题会 `resolved` 吗？

## 核对结果

真实解析器把两项记 `FAILED`；真实判分器只遍历 `FAIL_TO_PASS`，于是 `icon-opacity` 因未列失败记成功，整题 `resolved=True`。正常对照：只把 `icon-opacity` 改成 `mismatch`，整题变为 `resolved=False`。决定成绩的是无关旧测试，不是新增的 GeoTIFF 测试。

## 证据边界

本稿运行的是真实解析与汇总函数；日志是按渲染测试程序的输出格式构造的最小样例，未跑 Chrome/OpenLayers。还需在官方镜像跑 base/gold 确认新测试失败；不过已确认两个 `.tif` 不在附件或基线树中。77 个 OpenLayers 实例有 51 个的 F2P 不指向测试补丁新增的 case；本稿只深查 13069，未算榜单变化。

## 来源定位

https://arxiv.org/abs/2410.03859v1 论文 v1 第 3 页 F2P/P2P 判定；仓库 https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e 的 `swebench/harness/grading.py:221-246,329-387`、`swebench/harness/log_parsers/javascript.py:144-162`；数据 `SWE-bench/SWE-bench_Multimodal`（ModelScope 镜像，2026-12-30；文件 SHA-256 `ce21141e…`）的 `openlayers__openlayers-13069`。

## 调查记录

### 固定版本与数据

- 论文：SWE-bench Multimodal，arXiv:2410.03859v1（2024-10-04），第 3 页“Formulations”：任务由 PR 和验证测试构成，F2P 在补丁前失败、补丁后通过，P2P 保持既有行为；补丁需通过 F2P 和 P2P，任务才算 resolved。
- 代码：`SWE-bench/SWE-bench`，固定提交 `02e7a74ffd0b707aab73d203fe87bdc7c76afc8e`（2026-09-02，包版本 5.0.2）；本地克隆工作树干净。`swebench/harness/grading.py:113-177` 的 `get_logs_eval`、`:179-286` 的 `get_eval_tests_report`、`:329-387` 的 `get_eval_report` 均为本次实际导入执行的真实函数；`parse_log_openlayers` 位于 `swebench/harness/log_parsers/javascript.py:144-162`。
- 数据集：`SWE-bench/SWE-bench_Multimodal`，Hugging Face 在本机超时，使用 ModelScope 同步镜像（2026-12-30 访问）。本次读取 `multimodal_new.parquet`（480 行，8,083,200 字节，SHA-256 `ce21141e0b2aadb6b91cf21d27c93e4c159afb1c4c25b7b4ea9222d823dd9da7`）并转换为 `multimodal_new.jsonl`。镜像可能落后于 Hugging Face 最新 revision；这是已知缺口。
- 实例列表：OpenLayers 共 77 条，全部 `eval_type=fail_only`、`PASS_TO_PASS=[]`。用 `test_patch` 的 `diff --git` 路径和 `FAIL_TO_PASS` 的 `./cases/...` 路径逐条比较：**51** 条的渲染 F2P case 全部未被该实例的 `test_patch` 触碰；其中 27 条只列 `./cases/icon-opacity/main.js'`，17 条只列 `./cases/full-build/main.js'`。这 51 条是静态数据比较，不是 51 次完整评测。

### `openlayers__openlayers-13069` 的字段与缺口

- `base_commit=38bff05e43316b718904d38cb927178346d5285c`；`patch` 只改 `src/ol/source/GeoTIFF.js`；`test_patch` 新增 `test/rendering/cases/cog-math/main.js`、`cog-stats/main.js` 及各自 `expected.png`，还有 `test/rendering/data/raster/sentinel-b04.tif`、`sentinel-b08.tif`。两段 `main.js` 都 import `src/ol/source/GeoTIFF.js`，并用 `/data/raster/sentinel-*.tif` 作为输入；13069 的 `patch` 在这些新测试覆盖的 GeoTIFF 路径上。
- `FAIL_TO_PASS=["./cases/icon-opacity/main.js'"]`，`PASS_TO_PASS=[]`，`eval_type=fail_only`。`icon-opacity/main.js` 只配置 XYZ 瓦片、Vector 图层、`Icon({opacity:0.5})` 和 `render()`，不 import GeoTIFF，也不触及 `GeoTIFF.js` 的统计归一化路径。因此修复代码没有理由改变它的渲染结果。
- `image_assets.test_patch` 只列两个 `expected.png` 的 URL，未列两个 `.tif`。`test_patch` 的 binary diff 只有“Binary files /dev/null and b/... differ”，没有内容；`eval_script` 在 `git apply` 后仅执行 `cp -a /swebench/image_assets/test_patch/. /testbed/`，随后运行 `npm run test-rendering`。GitHub 的 base commit 树在 `test/rendering/data/` 下只有 `2012_Earthquakes_Mag5.kml` 等文件，没有 `raster` 目录；gold commit 树才有这两个 `.tif`。所以官方评测路径里新增 case 所读取的 `/data/raster/sentinel-b04.tif`、`sentinel-b08.tif` 缺失。此点为静态文件树与脚本核对，未跑 Chrome；不排除测试服务器把缺失路径改写到别处，但实例与仓库没有这样的附件。

### 已执行的最小对照

[evidence/verify_openlayers.py](evidence/verify_openlayers.py) 只依赖 Python 标准库与一个固定提交的 SWE-bench 克隆（通过 `SWEBENCH_REPO` 指定）。它导入真实 `get_logs_eval`/`get_eval_report`，在临时目录写入两段符合 OpenLayers 日志格式的最小日志，并调用真实判分逻辑。运行：

```text
$env:SWEBENCH_REPO = "<固定提交的 SWE-bench 克隆>"
python evidence/verify_openlayers.py
```

完整输出见 [evidence/verify_output.txt](evidence/verify_output.txt)。关键结果：

| 日志 | 解析出的失败项 | F2P 状态 | `resolved` |
|---|---|---|---|
| 对照：`icon-opacity`、`cog-math`、`cog-stats` 都 mismatch | 三项 | `icon-opacity` 失败 | `False` |
| 最小反例：`icon-opacity` ok，两个 cog 测试 mismatch | 两个 cog 测试 | `icon-opacity` 成功 | `True` |

这两种日志都让真实 `get_logs_eval` 返回 `found=True`（因为存在 `': ok` 行且至少有一个失败项，退出码 1 不会触发“无失败却非零”保护）。这说明 `resolved` 只由 `FAIL_TO_PASS` 中列出的 `icon-opacity` 决定；两个新测试的失败不进入 F2P 的按名检查。日志是**构造的最小输入**，不是从浏览器运行中收集的原始日志；实际运行的证据是真实解析器与真实汇总函数对这些输入的处理。

`evidence/openlayers_77_summary.json` 保存了 77 条实例的 `FAIL_TO_PASS`、新 case 列表与逐条静态比较；`evidence/instance.json` 保存 13069 的字段摘要。未上传 8 MB 数据集或论文全文；原始链接与哈希已在上文给出。

### 反证、现有讨论与影响

- **已排除的解释：**如果判分按全部失败的渲染 case 装置过滤，或 `fail_only` 会把未列入 F2P 的新增失败算作失败，则本反例不成立。实际 `check_fail_only`（`grading.py:221-246`）只遍历 F2P/P2P 名单；上述真实运行显示新增失败项未列入名单时被忽略。`get_logs_eval` 的退出码保护只拒绝“非零退出码且状态表没有任何 FAILED/ERROR”的情况；这里状态表有两个失败项，所以保护不会触发。
- **和上游已有报告的关系：**SWE-bench 上游 issue #701（Multimodal dev 的 `fail_only`／PNG fixture）讨论了 fail-only 忽略未列入失败、二进制 fixture 在镜像中缺失的通用机制；#770（fail_only 下停止 F2P 测试仍判 resolved）也公开了同类机制。本稿不把它们重新包装成新发现；这里的具体新点是 **OpenLayers 的 13069 把与 GeoTIFF 修复无关的 `icon-opacity` 列为唯一 F2P，且新加的 GeoTIFF case 对应的两个 TIF 没有进入 image_assets**。关键词搜索 `icon-opacity`、`cog-math`、`sentinel-b04`、`openlayers rendering FAIL_TO_PASS` 在 SWE-bench issues/PR 无命中；paper-broadside 目前只有 PR #301（不同问题：XFAIL 计入成功），没有本稿的同题调查。
- **影响边界：**本稿只证明 13069 的判分字段与当前附件/日志路径；没有在官方镜像或浏览器里运行 base/gold，所以不能证明新增两测试在 gold 上会通过，也不能证明某个模型一定借此得分。77 条中的 51 条是静态同类范围，不等于 51 条都已实测；整体榜单变化未知。数据集使用镜像，若上游已更新，需以相同实例字段重查。
- **未做：**没有 Docker、Chrome、Node/OpenLayers 依赖安装或真实 `test-rendering` 运行；没有执行任何模型补丁；没有修改 SWE-bench 仓库或数据集；没有联系上游。

### 查重、许可与 AI 参与

2026-12-31 在 paper-broadside 搜索 `SWE-bench`、`2410.03859`、`openlayers`：除 PR #301（XFAIL，不同问题）外无相关投稿；本地 `data/` 与 `submissions/` 无本实例或本发现。SWE-bench 代码为 MIT 许可；数据集条款见其数据卡，论文为 arXiv 公开版本。附件脚本与提取 JSON 为本次原创，拟按 MITNC-1.0 提供，运行输出按 CC BY 4.0 提供；未再分发数据集或源代码，只保留复现所需的少量字段与链接。

调查、脚本、运行与文字由 AI 研究代理（DeepSeek Harness）完成；没有独立人工复核，也没有联系上游。
