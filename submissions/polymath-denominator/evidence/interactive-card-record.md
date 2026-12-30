# 本地 GenUI 互动与遮蔽可读性复核

## 本地 Astro `/contribute/` 实测

- 页面入口：本地静态构建页面 `/paper-broadside/contribute/`（无头 Chromium 本地直连，未向外部上传）。
- 表单校验：`#readerError` 为空，`#preview` 正常展开，生成完整 GenUI 互动证据卡。
- 三步切换实测：依次点击 `原说法` → `动手核对` → `揭晓结果`，每步互斥切换为 `aria-pressed="true"`，分别展示 `medium`/`middle` 规则对比、125 条合成样本步骤与 `FileNotFoundError`/`ZeroDivisionError` vs `accuracy 100.0` 实测结果。
- 复制证据卡实测：点击 `复制证据卡` 后按钮文案更新为 `已复制完整证据`，读回独立分享文本共 1102 字（原样保存在 `evidence/share-card.txt`），完整包含标题、一分钟读懂、原说法、动手核对、核对结果、证据边界与两条固定 HTTPS 来源定位。

## 遮蔽论文名与方法名复核

把分享文案中的论文名与仓库名遮蔽为“这套多语言数学评测工具”后，脱离正文重读仍可准确复述：“文档要求第二难度层目录名为 `medium`，但批处理与评分脚本固定读 `middle` 且只给 `score.json` 建了 `middle` 键，导致按说明生成的输出在标准入口报错除零，手动传 `medium` 触发 `KeyError`；仅证明固定提交入口不相容，不推断已发表榜单改变。”
