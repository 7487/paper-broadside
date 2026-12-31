import test from "node:test";
import assert from "node:assert/strict";
import { progressRows, progressFeed } from "../src/progress.mjs";

const base = "https://example.org/paper-broadside/";
const first = {
  id: "EVT-000001",
  date: "2025-12-12",
  status: "更正",
  description: "A & B < C",
};
const second = { ...first, id: "EVT-000002", status: undefined };
const reply = {
  id: "EVID-000003",
  date: "2026-01-01",
  description: "原始回应",
  position: "反证",
  response: true,
};
const paper = {
  id: "PIR-2026-000001",
  claim: "A < B",
  updated: "2026-12-31",
  events: [first, second],
  evidence: [reply],
  open: [{}],
};
test("按案件更新时间排序，保留早期出版事件和双重标签，不改原数据", () => {
  const old = {
    ...paper,
    id: "PIR-2026-000002",
    updated: "2026-12-30",
    events: [],
    evidence: [],
    open: [],
  };
  const rows = progressRows([old, paper]);
  assert.equal(rows[0].c, paper);
  assert.deepEqual(rows[0].flags, [
    "open",
    "response",
    "counter",
    "publication",
    "followup",
  ]);
  assert.deepEqual(rows[1].flags, []);
  assert.equal(rows[0].events[0], second);
  assert.equal(paper.events[0], first);
  assert.equal(rows[0].replies.length, 1);
});
test("订阅按材料日期排序，每条动态只发一次，保留站点子路径和 XML 转义", () => {
  const feed = progressFeed(progressRows([paper]), base);
  assert.equal(feed.match(/<item>/g).length, 3);
  assert(
    feed.includes(
      "<guid>" + base + "cases/" + paper.id + "/#" + reply.id + "</guid>",
    ),
  );
  assert(feed.indexOf(reply.id) < feed.indexOf(second.id));
  assert(feed.includes("A &amp; B &lt; C"));
  assert(feed.includes("A &lt; B"));
  assert(feed.includes("Thu, 01 Jan 2026 00:00:00 GMT"));
});
test("空订阅和同日超过 50 条记录，按编号稳定截取", () => {
  assert(!progressFeed([], base).includes("<item>"));
  const events = Array.from({ length: 55 }, (_, i) => ({
    ...first,
    id: "EVT-" + String(i).padStart(6, "0"),
  }));
  const feed = progressFeed(
    progressRows([{ ...paper, events, evidence: [] }]),
    base,
  );
  assert.equal(feed.match(/<item>/g).length, 50);
  assert(feed.includes("EVT-000054"));
  assert(!feed.includes("EVT-000004"));
});
