import test from "node:test";
import assert from "node:assert/strict";
import { assess, batches, inspect } from "./replay-triage.mjs";
import { fields } from "../src/submission.mjs";
const path = "submissions/test/README.md";
const tree = new Map([[path, { mode: "100644", size: 12 }]]);
const md = fields
  .map(
    ([k]) =>
      "## " +
      k +
      "\n" +
      (k === "来源定位" ? "https://example.org v1 p3" : k + "内容"),
  )
  .join("\n");
const p = {
  number: 2,
  headRefOid: "a".repeat(40),
  createdAt: "2026-12-31",
  baseRefName: "main",
  author: { login: "a" },
  comments: [],
  reviews: [],
  body: "",
  changedFiles: 1,
  files: [{ path, changeType: "ADDED" }],
  statusCheckRollup: [
    { name: "build", workflowName: "PR Check", conclusion: "SUCCESS" },
  ],
};
test("空白稿只报根因，旧稿不按新模板退回", () => {
  assert.deepEqual(assess(p, tree, () => "\n").errors, ["正文为空"]);
  assert.equal(
    assess({ ...p, createdAt: "2026-12-29" }, tree, () => "旧正文").state,
    "旧稿待适配",
  );
  assert.equal(assess(p, tree, () => "旧正文").state, "待修复");
  assert.equal(
    inspect(md + " [证据](evidence/a)", path, tree, false).notes.length,
    1,
  );
});
test("批量记录按投稿人、编号和版本关联", () => {
  const c = {
    body: "**第二组** 原有确认不必重做 #2 aaaaaaaa",
    author: { login: "x" },
    url: "test",
  };
  const src = { ...p, number: 3, comments: [c] };
  assert.ok(batches([src, p]).get(2).partial);
  assert.equal(batches([src, { ...p, headRefOid: "b".repeat(40) }]).size, 0);
  assert.equal(batches([src, { ...p, author: { login: "other" } }]).size, 0);
});
test("声明只给候选，Draft 不自动拦截，缺数据和明确保留不进入候选", () => {
  const q = {
    ...p,
    isDraft: true,
    body:
      p.headRefOid +
      " 投稿人已核对正文附件互动分享，利益关系无，同意公开并授权 MITNC CC BY，已脱敏 GPT-6",
  };
  const route = (x) => assess({ ...q, ...x }, tree, () => md).state;
  assert.equal(route({}), "独立核查候选");
  assert.equal(route({ changedFiles: 2 }), "数据不全");
  assert.equal(route({ body: q.body + " 保留 Draft" }), "待确认核对");
  assert.equal(
    route({ body: q.body.replace(p.headRefOid, "bbbbbbb") }),
    "人工分流",
  );
  assert.equal(route({ statusCheckRollup: [] }), "等待系统");
  assert.equal(route({ files: [{ path: "src/test.js" }] }), "非投稿");
});
test("评论中的代填模板、他人声明或已撤回的授权不可放行", () => {
  const body =
    p.headRefOid +
    " 投稿人已核对正文附件互动分享，利益关系无，同意公开并授权 MITNC CC BY，已脱敏 GPT-6";
  for (const change of [
    { body: "<!-- " + body + " -->" },
    { body: "> " + body },
    { comments: [{ author: { login: "b" }, body }] },
    { body: body + "撤回授权" },
    { body, reviewDecision: "CHANGES_REQUESTED" },
  ]) {
    assert.notEqual(
      assess({ ...p, ...change }, tree, () => md).state,
      "独立核查候选",
    );
  }
});
test("附件异常、工程混改和孤立附件需要人工判断", () => {
  const attachment = {
    path: "submissions/test/evidence/a",
    changeType: "ADDED",
  };
  const q = { ...p, changedFiles: 2, files: [...p.files, attachment] };
  const t = new Map(tree).set(attachment.path, { size: 0, mode: "100644" });
  assert.equal(assess(q, t, () => md).state, "人工分流");
  assert.equal(
    assess({ ...p, files: [attachment] }, t, () => md).state,
    "人工分流",
  );
  assert.equal(
    assess({ ...q, files: [...p.files, { path: "src/a.js" }] }, t, () => md)
      .state,
    "人工分流",
  );
});
test("历史 Registry 的 PR 构建可识别，当前检查优先", () => {
  const old = [
    { name: "build", workflowName: "Registry", conclusion: "SUCCESS" },
    { name: "deploy", workflowName: "Registry", conclusion: "SKIPPED" },
  ];
  const check = (checks) =>
    assess({ ...p, statusCheckRollup: checks }, tree, () => md).build;
  assert.equal(check(old), "SUCCESS");
  assert.equal(check(old.slice(0, 1)), "UNKNOWN");
  assert.equal(
    check([
      ...old,
      { name: "build", workflowName: "PR Check", conclusion: "FAILURE" },
    ]),
    "FAILURE",
  );
});
