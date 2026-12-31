import { test } from "node:test";
import assert from "node:assert/strict";
import { mergeLibrary, mergeCoverage } from "../src/library.mjs";
import { readFile } from "../src/bibliography.mjs";
import { reviewExport } from "../src/review-export.mjs";

const sample = {
  source: "Test",
  papers: [
    { title: "A", doi: "10.1234/one" },
    { title: "B", arxiv: "2311.07911v1" },
  ],
};
function load(mode, excludeAll = false) {
  const items = [],
    sources = [];
  mergeLibrary(items, sample);
  mergeCoverage(sources, sample);
  items[1].selected = false;
  if (excludeAll) items[0].selected = false;
  return readFile(
    JSON.stringify(reviewExport(items, sources, mode)),
    "file.JSON",
  );
}

test("默认分享文件只含已选项，进度可保存全部取消的清单", () => {
  const shared = load();
  assert.deepEqual(
    shared.papers.map((p) => p.title),
    ["A"],
  );
  assert(!("reviewProgress" in shared));
  assert.equal(load("selected", true).papers.length, 0);
  assert.deepEqual(
    load("progress", true).papers.map((p) => p.selected),
    [false, false],
  );
});
test("恢复后补查别名或先补查再导入，均保留排除状态且覆盖记录不重复", () => {
  const saved = load("progress");
  const supplement = {
    source: "Other",
    papers: [{ doi: "10.48550/arXiv.2311.07911", title: "B2" }],
  };
  for (const order of [
    [saved, supplement, saved],
    [supplement, saved],
  ]) {
    const items = [],
      sources = [];
    for (const report of order) {
      mergeLibrary(items, report);
      mergeCoverage(sources, report);
    }
    assert.equal(items.length, 2);
    assert.equal(sources.length, 2);
    assert.equal(items.find((p) => p.arxiv).selected, false);
    assert.deepEqual(
      reviewExport(items, sources).papers.map((p) => p.title),
      ["A"],
    );
  }
});
test("旧书目兼容，未知进度版本和缺失的选择状态不可静默导入", () => {
  assert.deepEqual(readFile(JSON.stringify(sample), "old.json"), sample);
  for (const reviewProgress of [1, 2])
    assert.throws(
      () => readFile(JSON.stringify({ ...sample, reviewProgress }), "p.json"),
      /进度/,
    );
});
