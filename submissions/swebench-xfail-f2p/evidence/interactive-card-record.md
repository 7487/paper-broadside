# 本地 GenUI 互动与遮蔽可读性复核

## 本地 Astro `/contribute/` 实测

- 页面入口：本地静态构建页面 `/paper-broadside/contribute/`（无头 Chromium 本地直连，未向外部上传）。
- 表单校验：`#readerError` 为空，`#preview` 正常展开，生成完整 GenUI 互动证据卡。
- 三步切换实测：依次点击 `原说法` → `动手核对` → `揭晓结果`，每步互斥切换为 `aria-pressed="true"`，分别展示 resolved/FAIL_TO_PASS 定义、投稿根目录复跑命令以及“F2P XFAIL 计入 success 报 RESOLVED_FULL、SKIPPED/FAILED/ERROR/缺失计入 failure、P2P XFAIL 保留维护成功”实测结果。
- 复制证据卡实测：点击 `复制证据卡` 后按钮文案更新为 `已复制完整证据`，读回独立分享文本共 1150 字（原样保存在 `evidence/share-card.txt`），完整包含标题、一分钟读懂、原说法、动手核对、核对结果、证据边界与固定 HTTPS 来源定位。

## 遮蔽论文名与方法名复核

把分享文案中的论文名与仓库名遮蔽为“这套代码修复评测框架”后，脱离正文重读仍可准确复述：“验证补丁是否修好问题的核心测试若被标记为未运行的 XFAIL，固定评分器仍将其算作通过并给出完全解决，而改为 SKIP 则判未解决；仅证明固定评分路径接受未执行 XFAIL，不推出历史榜单普遍受影响。”
