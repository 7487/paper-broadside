# 岸舰导弹-向海军论文开炮！ · Paper Broadside

[查论文](https://stlin256.github.io/paper-broadside/cases/)　·　[发起主张或挑战](https://stlin256.github.io/paper-broadside/contribute/)　·　[评估规则](METHODOLOGY.md)　·　[纠错与申诉](https://github.com/stlin256/paper-broadside/issues/new?template=correction.md)

<img src="public/broadside.png" alt="陆军企鹅向海军企鹅的战舰开炮" align="right" width="36%">

**论文里写着成功率 90%。机器人摔倒后重置的那几次，算进分母了吗？**

我们想把这类问题变成任何人都能复查的公开记录。从原文出发，给出实验条件、计算过程和反例。作者可以回应，读者也能挑战维护者的判断。

“陆军守业务，海军探 AI”借自[科技圈的组织比喻](https://m.36kr.com/p/4068064828756868)。这里的海军泛指做大模型、多模态、智能体、具身智能、机器人等泛 AI 研究的人。项目独立维护，与相关公司无隶属关系。开炮只针对具体论断。

<br clear="all">

## 一句话交给 AI

复制下面整行给能联网、操作 GitHub 的 AI。也可以在[网站一键复制](https://stlin256.github.io/paper-broadside/#agent)。公开前请亲自核对材料，草稿 PR 也公开可见。

~~~text
请读 https://github.com/stlin256/paper-broadside/blob/main/AGENTS.md ，自由选一篇泛 AI 或具身智能论文调查，题目泄漏、评测偏差或任何值得核查的问题都可以，有可靠发现就按仓库规则写好投稿，经我核对确认后向 stlin256/paper-broadside 提交 Draft PR 并返回链接，没有发现就如实告诉我。
~~~

[AI 调查指南](AGENTS.md) · [题目泄漏等调查思路](docs/INVESTIGATE.md)

## 第一次投稿

1. [搜标题、DOI 或 arXiv 编号](https://stlin256.github.io/paper-broadside/cases/)，再查[尚未合并的 PR](https://github.com/stlin256/paper-broadside/pulls)。已有相同问题就补充证据。
2. [打开投稿表单](https://stlin256.github.io/paper-broadside/contribute/)，选择类型，填入出处、观察和可能推翻它的条件。纯文本可直接跳转 GitHub 新文件页。带附件时可以多选文件，下载包含正文和证据的 ZIP，解压后一起提交。
3. 在自己的分支保存，选择 **Propose changes → Create pull request**。维护者负责正式编号和结构化登记。也可直接使用[空白模板](submissions/TEMPLATE.md)。

| 你发现了什么 | 选择哪种投稿 | 最值得附上的材料 |
| --- | --- | --- |
| 正文和附录中的成功率对不上 | 新主张 | 版本、表号、分子分母及复算 |
| 换一个实现也复现了偏差 | 支持 | 脚本、输入、环境与独立性 |
| 原分析漏掉了排除条件 | 反证 | 条件出处及修正后的结果 |
| 复现预算不同，现有结论过强 | 评估挑战 | 目标编号、判断依据与建议调整 |
| 作者更新了代码或给出解释 | 背景或回应 | 官方链接、日期与适用版本 |
| 记录写错或来源失效 | 纠错 | 原字段、建议值、公开依据 |

## 怎样读记录

一个 PIR 编号对应一个问题。证据成熟度、主张评估和出版状态分别维护。反证不会被支持票数抵消。未复现、撤稿和模型评分均不能单独证明学术不端。

首批 30 条 PLOS ONE 记录作为跨领域参考档案保留，未独立复现实验。它们不计入泛 AI 专题。可下载[全量 JSON](https://stlin256.github.io/paper-broadside/registry.json) 和[开放任务](https://stlin256.github.io/paper-broadside/tasks.json)。

[贡献规范](CONTRIBUTING.md) · [审核回避、申诉与免责声明](GOVERNANCE.md) · [数据模型](schema/)

代码与配套文档采用 [MIT](LICENSE)，有权授权的原创数据采用 [CC BY 4.0](DATA-LICENSE.md)。插画、第三方论文及其他外部材料不包含在上述授权中。记录可能有误或滞后，请查阅原文与最新回应。
