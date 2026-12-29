# 参与登记

先搜索 DOI 和问题，再 [Fork 仓库](https://github.com/stlin256/paper-broadside/fork)。每个 PR 聚焦一个问题，数据文件可用单条 JSON 对象或数组。参考 data 各目录的 plos.json 和 schema 目录。无需修改页面。

1. **新增案件**　在 data/cases 新建文件，包含论文元数据、具体问题、三个评估维度及日期。至少附一条可公开核查的证据。草稿可用 PIR-YYYY-000000（YYYY 换为年份），维护者合并前分配正式编号并同步引用。不要改动其他案件编号。
2. **支持与独立复现**　在 data/evidence 添加记录，说明材料、方法、参数、对照、代码版本、局限与利益关系。提供独立性依据才能标记 replicated。复用同一模型和数据的记录共享 group。
3. **反证**　列出受挑战的 EVID 编号，填入 parents，给出原始数据、合理替代解释或误报复现实验。请保留已有证据。
4. **背景与回应**　给出公开声明或期刊链接，作者回应标记 response。外部导入标记 imported。出版状态变更须在 data/events 追加带日期、来源和状态的事件。
5. **纠错与更新**　补充事件记录新旧判断和具体原因，更新案件 updated。解决任务时填写 resolved 和 answer。所有编号全库唯一，使用六位数字后缀。

## 提交前

运行 npm ci 和 npm run build。提交 [Pull Request](https://github.com/stlin256/paper-broadside/compare)，选择类型并填完清单。未核实材料留在本地草稿，公开 PR 中不得包含隐私、无依据指控或未授权附件。通过自动检查后仍需维护者审核。

提交即确认有权按项目对应许可提供内容。代码与配套文档采用 MIT，原创数据采用 CC BY 4.0。第三方材料请链接原出处，注明署名及使用条件。
