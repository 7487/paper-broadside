# Paper Broadside · 岸舰导弹-向海军论文开炮！

[打开网站](https://stlin256.github.io/paper-broadside/) · [案件库](https://stlin256.github.io/paper-broadside/cases/) · [认领调查](https://stlin256.github.io/paper-broadside/queue/) · [全量 JSON](https://stlin256.github.io/paper-broadside/registry.json) · [任务 JSON](https://stlin256.github.io/paper-broadside/tasks.json)

一篇论文可以有多个问题，每个问题都有独立编号。用 DOI 查找原文，阅读支持证据、反证和作者回应，沿出处回到原始材料。

Paper Broadside is an open research integrity registry. Each claim can be challenged. Publication actions and scientific assessments are tracked separately. Inclusion does not establish misconduct.

## 第一批记录

30 条记录来自 PLOS ONE 2024 年的公开撤稿公告。经自动辅助核对 Europe PMC 索引与期刊公告，并未独立复现实验。所有初始科学主张均为未评估。查看 [方法与取样限制](METHODOLOGY.md)。请勿据此评价个人或推算总体发生率。

## 本地运行

使用 Node.js 24 LTS（nvm use），在仓库根目录运行以下命令。

~~~sh
npm ci
npm run dev
~~~

打开 http://localhost:4321/paper-broadside/ 。npm test 校验数据并运行反例测试。npm run build 另构建静态站点至 dist/ 并检查链接及导出。无需账号、API 密钥或数据库。

## 协作与部署

- [贡献指南](CONTRIBUTING.md) · [治理、申诉和免责声明](GOVERNANCE.md) · [数据模型](schema/)
- data/cases、data/evidence、data/events 是唯一数据源。新增文件示例见各目录的 plos.json。修改模型后用 node scripts/model.mjs 同步生成 Schema。
- Astro、TypeScript、Tailwind CSS。静态搜索支持 DOI 精确匹配与全文子串查询。任务认领通过 GitHub Issues 协调，公开队列以已合并数据为准。
- PR 运行校验和构建。main 合并后 GitHub Actions 发布到 Pages。Fork 自建站点请修改 astro.config.mjs、src/lib.ts、scripts/verify.mjs 和文档中的站点与仓库地址，并在 Pages 设置中选择 GitHub Actions。

## 许可与免责

[MIT](LICENSE) 适用于代码及配套文档。[CC BY 4.0](DATA-LICENSE.md) 适用于有权授权的原创数据。第三方材料沿用其原许可。信息按现状提供，可能有误或过时。登记与撤稿均不构成对学术不端的认定。请阅读[完整声明](GOVERNANCE.md)并核对最新原始来源。
