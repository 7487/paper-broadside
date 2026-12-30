# 新主张 · OSWorld（xlang-ai/OSWorld，arXiv:2404.07972）

## 一句话标题

OSWorld Impress：标题位置和字号未受检，合成复算错误排版得 1.0

## 一分钟读懂

OSWorld 用真实办公软件任务测试电脑智能体，Impress 是其中的幻灯片软件。固定提交里有一题：把第二页标题改成“Online Shopping”，颜色、位置和字号都要与第一页标题相同。但该题的评分开关关掉了位置与字号检查。复算用两份合成的演示文稿：一份正确；一份标题更小（18 对 44 磅）、更靠下、字体也不同。调用该题真实评分函数，错误那份在任务配置下仍得 1.0，用默认选项得 0。未取得原始演示文稿，不能据此推断真实模型成绩或榜单变化。

## 原说法

OSWorld 任务 b8adbc24 的指令要求：转到第二页，把标题命名为“Online Shopping”，并使其颜色、位置和字号都与上一个标题相同。该任务第72–78行却把 examine_shape、examine_font_size、examine_font_name 等设为 false，用 compare_pptx_files 评分。

## 动手核对

取两份合成 PPTX：第一页标题为红色、44 磅 Arial、距顶 1 英寸；第二页标题“Online Shopping”同为红色、不加粗，但改为 18 磅 Calibri、距顶 5.5 英寸。打开固定提交 slides.py 第859–863行与第1094–1106行，看位置和字号比较何时执行。猜一猜：按该任务 options 和按默认选项，第二份各得几分？

## 核对结果

实测固定提交的 compare_pptx_files：错误排版的结果在任务 options 下得 1，同一对文件用默认选项得 0。两者第二页标题的 top 为 5.5 与 1 英寸（5029200 与 914400 EMU），字号 18 与 44 磅，字体 Calibri 与 Arial；文字、颜色一致。脚本用 git show 读取固定提交，不依赖工作树。

## 证据边界

未下载 HuggingFace 上的 189_4.pptx 与 189_4_Gold.pptx，只用合成文件调用真实评分函数，因此不知道原稿第二页标题的初始颜色、字体，也不能说只改文字就能满分或推算榜单变化。效果仅限这一题；选项可能是有意放宽格式差异，但指令明确要求位置和字号，评分至少未检验这两项。

## 来源定位

https://github.com/xlang-ai/OSWorld/blob/d8fa07996d58e6d0b88932502716d91b6feb3f6a/evaluation_examples/examples/libreoffice_impress/b8adbc24-cef2-4b15-99d5-ecbe7ff445eb.json#L4 固定提交 d8fa07996d58e6d0b88932502716d91b6feb3f6a（2026-12-27T19:12:48Z；2026-12-30 查询 main 未变）第4行指令、第61行 compare_pptx_files、第72–78行 options；同提交 desktop_env/evaluators/metrics/slides.py 第657、725–739、859–863、1094–1106行。

## 调查记录

### 固定版本与公开讨论

- **对象**：OSWorld 评测仓库 `xlang-ai/OSWorld`，任务 `libreoffice_impress/b8adbc24-cef2-4b15-99d5-ecbe7ff445eb`。固定提交 `d8fa07996d58e6d0b88932502716d91b6feb3f6a`（2026-12-27T19:12:48Z，提交说明 `feat(e2b): add E2B sandbox provider (#564)`）；2026-12-30 用 `git rev-parse origin/main` 和 GitHub API `repos/xlang-ai/OSWorld/commits/main` 查询，`main` 仍指向该提交。任务 JSON 的 `source` 字段指向 [arXiv:2311.01767](https://arxiv.org/abs/2311.01767)（PPTC Benchmark 论文，v2）；本稿核查的是 OSWorld 仓库中的任务指令、配置和评分函数，不引用该论文的实验数字。OSWorld 论文为 [arXiv:2404.07972](https://arxiv.org/abs/2404.07972)，见仓库 README 的 Paper 链接。
- **代码版本**：以下行号均来自固定提交。任务 JSON 的 `instruction` 在第4行，`evaluator.func` 在第61行，`evaluator.options` 在第72–78行；评分函数在 `desktop_env/evaluators/metrics/slides.py` 第657–1278行。Git blob（`git show` 原始字节）的 SHA-256：任务 JSON `a93c3b7cdea2f5aec211d0ed3b983e9437d8b9b28c806a2339883aed4a3702f3`；`slides.py` `b7f4f1cb358b83f2092451749ebaec1a3af894d61e3f66c6120dbcd833c2c296`；`desktop_env/evaluators/color_utils.py` `568f5b7ce35b6175a11d90b18a09bbcda23841bba962d38716f2222e52b54fcf`。仓库许可为 Apache-2.0；本稿只链接并按固定提交读取公开源码，不把第三方源码复制进附件。
- **上游沿革（重要）**：
  - [PR #226](https://github.com/xlang-ai/OSWorld/pull/226)（2025-07-04，提交 `1b40a458de3a`）把选项设为 `examine_alignment`、`examine_font_name`、`examine_shape` 为 false，并把指令从 “Create one more slide” 改成 “Go to the second slide”。
  - [PR #247](https://github.com/xlang-ai/OSWorld/pull/247)（2025-07-09，提交 `29caebb765f9`，标题 “Impress check and fix (all font compare issue)”）追加 `examine_font_size: false`。
  - [PR #439](https://github.com/xlang-ai/OSWorld/pull/439)（2026-02-27 合并，提交 `216730d15c42`）把指令改成现在的 “with the same color, position and font size as the previous title”。PR 说明称 gold 文件被做成与第一页标题在所有被比较属性上一致；该 PR 只改指令，没有改选项。可是位置与字号检查在 #226/#247 时已经关闭，所以合并后的指令要求了评分不检查的属性。这是本任务此前公开的指令/评分争议：当时讨论的是“指令没要求位置和字号、评分却按 gold 比较”；本稿记录的是此后仍存在的反向不一致，不把它当作首次发现。
  - [PR #443](https://github.com/xlang-ai/OSWorld/pull/443)（2026-03-05 合并，提交 `afa08762625d`）加入 `examine_run_count: false`。
  - [PR #744](https://github.com/xlang-ai/OSWorld/pull/744)（2026-12-10 合并）修复 `examine_run_count` 的读取，并在说明里用本任务的真实文件做例子；它讨论的是 run 切分导致的假阴性，与本稿的位置/字号放宽无关。
- **查重**：2026-12-30 在 paper-broadside 运行 `gh pr list -R stlin256/paper-broadside --state all --search 'OSWorld'`、同样搜索 `b8adbc24` 和 `Impress`，均无结果；对已跟踪内容运行 `git grep -n -i -E 'osworld|b8adbc24|examine_font_size|Online Shopping'` 无匹配；本地 `submissions/` 也无 OSWorld 稿件。上游运行 `gh search issues --repo xlang-ai/OSWorld` 搜索 `b8adbc24`、`"Online Shopping"`、`examine_font_size`、`same color position font size` 均返回空；`gh pr list --state all --search 'Online Shopping'` 只返回 #744 与 #439，均不是本稿报告的当前问题。本稿没有向上游提交 issue 或 PR。

### 代码路径与最小反例

`compare_pptx_files`（`slides.py` 第657行）从 options 读取开关：第725行 `examine_shape`、第728行 `examine_font_name`、第729行 `examine_font_size`、第736行 `examine_alignment`、第739行 `examine_run_count`，默认值均为 True。形状几何（left/top/width/height）的比较在第859–863行，只有 `... and examine_shape` 为真才返回 0；字体名比较在第1094行，字号比较在第1101行，分别受 `examine_font_name` 和 `examine_font_size` 控制。任务 options 把这五项全部设为 false。文字比较（第1023、1064行）和字体颜色比较（第1128行）不受这些开关影响，仍然开启；`examine_title_bottom_position`、`examine_top_position` 等选项没有被任务设置，默认 false（第737、741行），所以没有别的几何检查兜底。评分分发 `desktop_env/desktop_env.py` 第736–750行对单指标调用 `self.metric(result_state, expected_state, **self.metric_options)`（第746行），即任务 JSON 的 options 会传给该函数。

证据脚本 [evidence/verify_osworld_impress.py](evidence/verify_osworld_impress.py) 用 `git show` 从固定提交读取任务 JSON、`slides.py` 和 `color_utils.py`，核对三个 blob 的 SHA-256，然后在内存中执行固定提交的 `slides.py`（不导入仓库的包 `__init__`、不读工作树），调用真实的 `compare_pptx_files`。它在当前目录下的临时子目录生成两份主合成稿（gold 与 wrong）以及两份对照稿（错文字、错颜色），运行后清理。四份文件的设置与得分如下（result 在前、gold 在后；任务 options 为 `{"examine_alignment": false, "examine_font_name": false, "examine_font_size": false, "examine_run_count": false, "examine_shape": false}`）：

| 结果文件（result） | 与 gold 的差异 | 任务 options | 默认 options |
| --- | --- | ---: | ---: |
| `synthetic_gold.pptx` | 无 | 1 | 1 |
| `synthetic_wrong_result.pptx` | 第2页标题 top 5.5in（gold 1.0in）、18pt（gold 44pt）、Calibri（gold Arial）；文字与颜色相同 | **1** | **0** |
| `control_wrong_text.pptx` | 第2页标题文字为 “Online Shop” | 0 | 0 |
| `control_wrong_color.pptx` | 第2页标题颜色为 #0000C0 | 0 | 0 |

合成稿的两页标题都用 Title Only 版式：第1页标题文字为 “Previous Title”，第2页为 “Online Shopping”；gold 第2页与第1页的几何（left 1.0in、top 1.0in、width 8.0in、height 1.2in）、字号 44pt、字体 Arial、颜色 #C00000、bold/italic/underline 全为 False 均一致。wrong 只把第2页标题改成 top 5.5in、18pt、Calibri，文字与颜色保持不变。任务真实 gold 文件与原始 189_4.pptx 没有下载；这里的 gold 是按指令构造的对照输出，不代表上游真实 gold 文件的全部属性。

完整运行输出见 [evidence/verify_output.txt](evidence/verify_output.txt)：2026-12-30T23:33:04+08:00 在 Windows 11、Python 3.12.14、python-pptx 1.0.2、lxml 6.1.3、Pillow 12.3.0 下运行，退出码 0，输出包含 commit、三个 blob 的 SHA-256、指令与 options、两页标题属性、任务/默认得分和对照结果。

### 替代解释、反证与未做项

- **可能的意图解释**：PR #226（“Impress eval fix”）和 PR #247（“all font compare issue”）的标题显示，这些开关可能是有意放宽 LibreOffice 字体替换和格式差异导致的假阴性。若作者本意只检查文字与颜色，那么应当把指令改回只要求颜色；若本意确实要求位置和字号，那么评分配置就与指令不一致。无论哪种，固定提交上指令和评分不一致这一事实不变。wrong 结果仍保持正确的文字和颜色，错文字、错颜色两个对照在任务 options 下都得 0，说明并非“任意错误都通过”。
- **不能说明什么**：本稿没有下载 `189_4.pptx` / `189_4_Gold.pptx`，没有运行 OSWorld 虚拟机、桌面环境或真实模型轨迹；因此不知道真实初始第二页标题的颜色、字体是否已与 gold 一致，也不能说“只改文字”就能拿满分，不能推算任何模型分数、平均分或榜单变化。结论限于这一个任务在固定提交上的评分函数行为；是否影响其他任务未逐项审计。
- **反证检查**：已阅读该函数中所有相关开关和几何检查，任务 options 之外的相关几何检查都是 false；真实执行显示任务 options 得 1、默认选项得 0且错文字/错颜色得 0。没有发现其他会拦截 top 或字号差异的检查。上游 #439 只改指令，不能消除当前指令要求与选项关闭之间的不一致。
- **修好的判定条件**：若上游把 `examine_shape` / `examine_font_size` 恢复为真，或把指令中“position and font size”删掉，本稿指出的不一致就消失；若在此之前真实 gold 或原始文件还有别的未建模差异，可能改变“某个具体动作能否拿 1 分”的判断，但不改变固定提交的合成对照结果。建议的最小回归测试正是本稿的 wrong 对照：按指令它应当得 0；以及错文字、错颜色两个应得 0 的对照。
- **未做项**：没有在 OSWorld 虚拟机中运行任务；没有下载 HuggingFace 资产；没有测试真实 LibreOffice 保存过程产生的字体替换或其他格式差异；没有审计其他任务；没有修复上游代码；没有独立第三方人工科学复核。

### 复核方式

```bash
git clone https://github.com/xlang-ai/OSWorld.git
git -C OSWorld checkout d8fa07996d58e6d0b88932502716d91b6feb3f6a
python evidence/verify_osworld_impress.py --repo ../OSWorld --output evidence/verify_output.txt
```

依赖 Python 3.9+、`git`、`python-pptx`、`lxml` 和 `Pillow`。脚本只读 git 对象，不修改检出，也不联网。本次运行环境为 Windows 11 / Python 3.12.14 / python-pptx 1.0.2 / lxml 6.1.3 / Pillow 12.3.0；输出文件为 UTF-8，退出码 0。

### 附件清单

| 文件 | 用途 | 来源与许可 | 可公开范围 |
| --- | --- | --- | --- |
| [evidence/verify_osworld_impress.py](evidence/verify_osworld_impress.py) | 用 `git show` 从固定提交加载任务配置和真实评分函数；核对 blob SHA-256；生成固定合成 PPTX 并复算任务/默认/错文字/错颜色结果 | 本次独立编写的原创脚本（Python 标准库 + python-pptx），按仓库规则以 MITNC-1.0 提供；不内嵌或再分发 OSWorld 源码 | 完全公开，不含隐私、密钥或受限题目 |
| [evidence/verify_output.txt](evidence/verify_output.txt) | 2026-12-30 的完整运行输出，含版本、commit、blob SHA-256、合成稿属性、得分与对照 | 本次运行生成，按 CC BY 4.0 提供 | 完全公开，仅含公开源码位置和合成数据 |

### AI 参与与利益关系

本调查的选题、源码阅读、脚本编写、复算与初稿撰写由 AI 助手（DeepSeek，运行于 DeepSeek Harness）完成；与 OSWorld 作者、维护者或相关论文作者无利益关系。用户已明确授权无需逐稿人工确认、直接提交 Draft PR；本稿尚未经过独立第三方人工科学复核，作者或维护者的结论未知。上游 `xlang-ai/OSWorld` 代码为 Apache-2.0；本稿只链接并按固定提交读取公开源码，不再分发。
