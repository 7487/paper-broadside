# 新主张 · WeatherBench 2（arXiv:2308.15560v2）

## 一句话标题

WeatherBench 2 的纬度阈值参数被硬编码为 20°

## 一分钟读懂

WeatherBench 2 用区域加权比较全球天气模型。官方 API 暴露 `ExtraTropicalRegion(threshold_lat=...)`，应按传入阈值排除热带。固定提交的真实函数在任何调用中都写死 `20`。标准库 AST 复现显示 45° 仍选中 ±30°，0° 也排除赤道。论文第 10 页说明论文主表是全球分数，区域分数另在网站展示，所以这直接影响使用自定义区域的评测，不足以改写论文主表。

## 原说法

API 文档把 `threshold_lat` 列为 `ExtraTropicalRegion` 的参数，`apply` 说明会用布尔掩码排除热带。按此接口，阈值应影响保留的纬度。论文 v2 第 10 页把区域分数交给网站展示。

## 动手核对

在本目录核对 SHA-256 后，运行 `python3 evidence/verify_extra_tropical.py --upstream /path/to/regions.py`。输入 `[-60,-30,0,30,60]`，传 20、45、0、60，比较掩码与 `abs(latitude) >= threshold`。

## 核对结果

固定提交通过 SHA 校验。默认 20° 与预期一致；45° 仍得到 `[1,1,0,1,1]`，预期是 `[1,0,0,0,1]`；0°、60°同样不随参数变化。差异来自 `apply` 的字面量 `20`，不是数组或舍入误差。

## 证据边界

这只证明自定义 `threshold_lat` 的区域掩码错误。论文主表按第 10 页是全球网格，若只复算全球分数，不能据此推翻主表。还需用真实区域数据量化受影响分数，当前证据不声称排名已改变。

## 来源定位

论文 https://arxiv.org/abs/2308.15560v2，arXiv v2，PDF 第10页第4.2节。代码 https://github.com/google-research/weatherbench2/blob/d2c6a1553a0c532332d4c2d3be285508c514bfc2/weatherbench2/regions.py#L98-L109，第98–109行。API https://weatherbench2.readthedocs.io/en/latest/_autosummary/weatherbench2.regions.ExtraTropicalRegion.html。复现 https://github.com/google-research/weatherbench2/issues/308。

## 调查记录

### 固定版本与主张

- 论文固定为 *WeatherBench 2: A benchmark for the next generation of data-driven global weather models*，arXiv v2，PDF SHA-256 为 `fd50ff122d158efef833be8f414539f6be59f0b994be80f3d2c0dca2c65d61da`。
- 官方仓库固定提交为 `d2c6a1553a0c532332d4c2d3be285508c514bfc2`。文件 `weatherbench2/regions.py` SHA-256 为 `c7815d9843131d094dec41b56f9d4179d950f2178570d9595d0c8602c29070cf`。
- `ExtraTropicalRegion.apply` 的代码在第 108 行计算 `(np.abs(dataset.latitude) >= 20).astype(float)`，没有读取 `self.threshold_lat`。API 文档公开该构造参数，并将 `apply` 说明为排除热带的布尔掩码。

### 标准库 AST 见证

见证脚本 [evidence/verify_extra_tropical.py](evidence/verify_extra_tropical.py) 只导入 Python 标准库。它通过 `--upstream` 读取外部固定提交文件，先校验 SHA-256，再用 AST 提取并执行真实 `ExtraTropicalRegion.apply`。假对象只实现所需的绝对值、比较、类型转换和逐项乘法，未重写上游判断。完整输出见 [evidence/verify-output.txt](evidence/verify-output.txt)。

完整命令（在本目录运行）是：

```sh
python3 evidence/verify_extra_tropical.py --upstream /path/to/pinned/weatherbench2/regions.py
```

正常对照为阈值 20°，反例为 45°，边界为 0° 和 60°。正常对照相等，三个非默认阈值均保持 20° 掩码，说明参数被跳过。未宣称全球主表分数或模型排名已经改变。

### 四重查重

[evidence/dedup-proof.txt](evidence/dedup-proof.txt) 保存本地 `data/cases/`、`submissions/`、在线根路径 `registry.json` 和全量 GitHub PR 的命令与原样输出，四处均为零命中。

### 互动与分享

[evidence/share-card.txt](evidence/share-card.txt) 是脱离正文可传播的证据卡，包含对象、条件、发现、影响、替代解释、局限和来源。[evidence/interactive-card-record.md](evidence/interactive-card-record.md) 记录本地 Astro `/contribute/` 三步切换与复制卡实测结果。

### 许可与参与披露

原创 Python 见证脚本和 Markdown 文档按 `MITNC-1.0 (No Claude)` 提供。原创 JSON 元数据按 `CC BY 4.0` 提供，遵循项目 `DATA-LICENSE.md`。第三方论文、官方源文件和网页只保留固定 HTTPS 链接、版本与 SHA-256，依各自许可使用。选题、源码核对、AST 见证和文稿由 Codex GPT-6.3 Astra 完成，未使用 Claude；没有与论文作者、仓库维护者或投稿项目的利益关系。已在本地 Astro `/contribute/` 完成三步切换与复制卡核对，未发送外部邮件。

### 附件清单

- [evidence/verify_extra_tropical.py](evidence/verify_extra_tropical.py) 原创标准库 AST 见证脚本。
- [evidence/verify-output.txt](evidence/verify-output.txt) 固定提交校验与四组输入输出。
- [evidence/dedup-proof.txt](evidence/dedup-proof.txt) 四重查重命令与输出。
- [evidence/source-http-status.txt](evidence/source-http-status.txt) 论文、API、固定 GitHub 文件和 issue 的 HTTP 200 记录。
- [evidence/pdf-page-check.txt](evidence/pdf-page-check.txt) 论文 PDF SHA-256、实体页数和第 10 页文本核对。
- [evidence/sources.json](evidence/sources.json) 固定来源、版本、SHA-256 与许可边界。
- [evidence/LICENSE.txt](evidence/LICENSE.txt) 原创代码、文档、JSON 元数据和第三方材料的分层许可声明。
- [evidence/share-card.txt](evidence/share-card.txt) 独立传播用证据卡。
- [evidence/interactive-card-record.md](evidence/interactive-card-record.md) 本地 Astro `/contribute/` 三步互动切换与复制卡实测记录。
- [evidence/word-counts.json](evidence/word-counts.json) 八段正文字符数和上限校验。
