import assert from "node:assert/strict";
import test from "node:test";
import { indexRegistryCases, matchRegistryCases } from "../src/library.mjs";

test("书目查重复用索引，多键命中只返回一次，保留同篇多案及登记顺序", () => {
  const cases = [
    { id: "A", title: " Example " },
    { id: "B", paperUrl: "https://arxiv.org/abs/2311.07911v1" },
    { id: "C", doi: "10.1234/abc", title: "Example" },
    { id: "D", doi: "10.1234/abc" },
  ];
  const index = indexRegistryCases(cases);
  const paper = {
    title: "example",
    url: "https://arxiv.org/pdf/2311.07911v2.pdf",
    doi: "https://doi.org/10.1234/ABC",
  };
  assert.deepEqual(matchRegistryCases(index, paper), cases);
  assert.deepEqual(
    matchRegistryCases(index, { doi: paper.doi }),
    cases.slice(2),
  );
  assert.deepEqual(matchRegistryCases(index, { title: " " }), []);
});

test("普通链接精确匹配，不跨字段命中，不复用其他登记快照", () => {
  const url = "https://example.org/article";
  const cases = [{ paperUrl: url }, { title: url }];
  const index = indexRegistryCases(cases);
  assert.deepEqual(matchRegistryCases(index, { url }), [cases[0]]);
  assert.deepEqual(matchRegistryCases(index, { url: url + "/" }), []);
  assert.deepEqual(matchRegistryCases(indexRegistryCases([]), { url }), []);
});

test("索引按数值顺序返回跨键命中，别名不增加重复结果", () => {
  const cases = Array.from({ length: 12 }, (_, i) => ({
    id: i,
    title: "paper " + i,
  }));
  cases[10].doi = "10.48550/arXiv.2311.07911";
  cases[11].paperUrl = "https://arxiv.org/html/2311.07911v3";
  const paper = {
    title: "paper 2",
    arxiv: "2311.07911",
    url: cases[11].paperUrl,
  };
  assert.deepEqual(matchRegistryCases(indexRegistryCases(cases), paper), [
    cases[2],
    cases[10],
    cases[11],
  ]);
});
