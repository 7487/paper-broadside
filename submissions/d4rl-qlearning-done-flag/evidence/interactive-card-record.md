# 本地 GenUI 互动与遮蔽可读性复核

## 本地 Astro `/contribute/` 实测

- 页面入口：本地静态构建页面 `/paper-broadside/contribute/`（无头 Chromium 本地直连，未向外部上传）。
- 表单校验：`#readerError` 为空，`#preview` 正常展开，生成完整 GenUI 互动证据卡。
- 三步切换实测：依次点击 `原说法` → `动手核对` → `揭晓结果`，每步互斥切换为 `aria-pressed="true"`，依次展示 `terminate_on_end=True` 参数文档承诺、`verify_d4rl_qlearning_dataset.py` 核对步骤，以及 timeout 分支实测返回 `[False, False, False]` 的结果。
- 复制证据卡实测：点击 `复制证据卡` 后按钮文案更新为 `已复制完整证据`，读回独立分享文本共 997 字（原样保存在 `evidence/share-card.txt`）。

## 遮蔽论文名与方法名复核

已将分享文案中的论文名与仓库名遮蔽为“这套离线强化学习数据转换器”后脱离正文重读，读者仍可准确复述：“转换器的 `terminate_on_end=True` 参数文档承诺把轨迹末步设为 `done=True`，但固定代码遇到超时末步时保留了该样本却仍写入原始 `terminals=False`，实测返回 `[False, False, False]` 而非 `[False, False, True]`；正常终止与 `terminate_on_end=False` 跳过分支表现正常；未外推论文表格分数。”
