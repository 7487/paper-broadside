# 本地验收记录

- `PYTHONDONTWRITEBYTECODE=1 python3 evidence/reproduce_split.py`：通过，输出与 `results.json` 一致。
- `node scripts/check.mjs`：通过。
- `npx astro build`：通过，生成 166 个页面。
- `node scripts/verify.mjs`：通过，验证 166 个页面和导出。
- `git diff --check`：通过，分支工作区干净。
- `npm test`：100 项通过，1 项失败。失败为仓库已有的 `scripts/audit-registrations.test.mjs` CLI 集成 fixture，在临时 Git 快照中解析空 JSON。用新鲜的 upstream/main 克隆单独运行同一测试，得到相同失败，因此不是本投稿引入。
