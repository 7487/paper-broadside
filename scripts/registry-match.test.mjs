import { test } from "node:test";
import assert from "node:assert/strict";
import { matchRegistryCases } from "../src/library.mjs";
import { registryMatchLabel } from "../src/registry-match.mjs";

const paper = { title: "Example", doi: "10.1234/a", arxiv: "2311.07911v2" };
const arxiv = "https://arxiv.org/abs/2311.07911v1";
function labels(p, records) {
  return matchRegistryCases(records, p).map((c) => registryMatchLabel(p, c));
}
test("同标题候选可核对，出版 DOI 冲突优先于相同标题或 arXiv", () => {
  assert.deepEqual(
    labels(paper, [
      { title: " example ", doi: "10.1234/b" },
      { paperUrl: arxiv, doi: "10.1234/b" },
      { title: "Example" },
      { title: "Other", doi: "10.1234/b" },
      { doi: "10.1234/A" },
    ]),
    [
      "DOI 不一致，待核对",
      "DOI 不一致，待核对",
      "仅标题相同，待核对",
      "DOI 匹配",
    ],
  );
});
test("同 DOI 不掩盖不同预印本，跨版本与 DataCite 别名不误报", () => {
  assert.deepEqual(
    labels(paper, [
      { doi: paper.doi, paperUrl: "https://arxiv.org/abs/2311.00001" },
      { doi: "10.48550/arXiv.2311.07911" },
      { paperUrl: arxiv },
      { paperUrl: "https://doi.org/10.1234%2Fa" },
    ]),
    ["arXiv 不一致，待核对", "arXiv 匹配", "arXiv 匹配", "DOI 匹配"],
  );
});
test("普通链接和合并书目的冲突提示分开处理", () => {
  const url = "https://example.org/paper";
  assert.deepEqual(labels({ url }, [{ paperUrl: url }]), ["链接匹配"]);
  assert.deepEqual(
    labels({ ...paper, identityConflicts: ["doi"] }, [{ doi: paper.doi }]),
    ["书目标识有冲突，待核对"],
  );
});
