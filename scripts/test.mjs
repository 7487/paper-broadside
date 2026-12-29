import test from "node:test";
import assert from "node:assert/strict";
import { data, validate } from "./check.mjs";
test("registry", () => validate(data));
for (const [name, mutate] of Object.entries({
  duplicate: (d) => d.cases.push(d.cases[0]),
  claim: (d) => d.cases.push({ ...d.cases[0], id: "PIR-2000-000001" }),
  doi: (d) => (d.cases[0].doi = "x"),
  missing: (d) => delete d.evidence[0].source,
  unsafe: (d) => (d.evidence[0].source = "javascript:alert(1)"),
  orphan: (d) => (d.events[0].caseId = "PIR-2000-000001"),
  cycle: (d) => (d.evidence[0].parents = [d.evidence[0].id]),
  assessment: (d) => (d.cases[0].level = "E3"),
  status: (d) => (d.cases[0].status = "更正"),
  score: (d) => (d.evidence[0].detector = { score: 1 }),
})) {
  test(name, () => {
    const copy = structuredClone(data);
    mutate(copy);
    assert.throws(() => validate(copy));
  });
}

test("preprints may use stable URLs without a DOI", () => {
  const copy = structuredClone(data);
  const c = copy.cases[0];
  delete c.doi;
  delete c.paperUrl;
  assert.throws(() => validate(copy));
  c.paperUrl = "https://arxiv.org/abs/2405.00332v4";
  validate(copy);
});
import { manifest, markdown, pack } from "../src/bundle.mjs";
import { unzipSync, strFromU8 } from "fflate";
test("attachment bundle preserves contents, links and duplicate filenames", async () => {
  const items = manifest([
    new File(["test1"], "图 1.png"),
    new File(["test2"], "图 1.png"),
    new File(["test3"], "../file.csv"),
  ]);
  const md = markdown("记录", items);
  const zip = unzipSync(await pack("review-test", md, items));
  assert.equal(Object.keys(zip).length, 4);
  assert.equal(strFromU8(zip["submissions/review-test/README.md"]), md);
  for (const [i, item] of items.entries()) {
    assert.equal(
      strFromU8(zip["submissions/review-test/" + item.path]),
      "test" + (i + 1),
    );
    assert(!item.path.includes("../"));
    assert(md.includes(encodeURIComponent(item.path.slice(9))));
  }
});
test("optional evidence attachments", () => {
  const d = structuredClone(data);
  d.evidence[0].attachments = [
    { label: "复算", url: "https://example.org/table.csv" },
  ];
  validate(d);
  d.evidence[0].attachments[0].url = "file:///tmp/x";
  assert.throws(() => validate(d));
});
import { readFile } from "../src/bibliography.mjs";
test("Scholar BibTeX and RIS import", () => {
  for (const [text, file] of [
    ["@article{key,title={Example},doi={10.1234/example}}", "x.bib"],
    ["TY  - JOUR\nTI  - Example\nDO  - 10.1234/example\nER  - ", "x.ris"],
  ]) {
    const [p] = readFile(text, file).papers;
    assert.equal(p.doi, "10.1234/example");
  }
});
import { search } from "../skills/author-paper-review/scripts/index.mjs";
test("direct ORCID lookup resolves the public author name", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async (url) => {
    assert.match(String(url), /\/person$/);
    return new Response(
      JSON.stringify({
        name: {
          "given-names": { value: "Ada" },
          "family-name": { value: "Lovelace" },
          "credit-name": null,
        },
      }),
      { status: 200, headers: { "content-type": "application/json" } },
    );
  };
  try {
    const [person] = await search("https://www.orcid.org/0000-0002-1825-0097");
    assert.equal(person.id, "0000-0002-1825-0097");
    assert.equal(person.name, "Ada Lovelace");
  } finally {
    globalThis.fetch = original;
  }
});
test("direct ORCID lookup falls back to the ID when the name is unavailable", async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response("", { status: 503 });
  try {
    const [person] = await search("0000-0002-1825-0097");
    assert.equal(person.id, "0000-0002-1825-0097");
    assert.equal(person.name, "0000-0002-1825-0097");
  } finally {
    globalThis.fetch = original;
  }
});
