# 本地验收记录

- `PYTHONDONTWRITEBYTECODE=1 python3 submissions/physiowave-epn-subject-split/evidence/reproduce_split.py`：通过，标准库路径复算输出与 `results.json` 一致（15 条有效 `fist` 为 `10/5`，9 条有效 `fist` 为 `9/0`，15 条无效 `notProvided`/`label == 6` 为 `0/0`）。
- `PYTHONDONTWRITEBYTECODE=1 python3 submissions/physiowave-epn-subject-split/evidence/reproduce_split.py --upstream <fetched-epn_finetune.py>`：通过，原始文件 SHA-256 与上游固定提交 `3c8711f` 匹配，三组用例输出与标准库路径完全一致。
- `node scripts/check.mjs`、`npx astro build`、`node scripts/verify.mjs` 与 `git diff --check`：全部通过。
- 已移除随稿复制的上游源码文件，改为固定 HTTPS 链接与 SHA-256 校验，并明确原创代码/文档（`MITNC-1.0`）与原创数据（`CC BY 4.0`）许可范围。
