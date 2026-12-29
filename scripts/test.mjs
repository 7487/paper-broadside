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
import { mergeReports } from "../skills/author-paper-review/scripts/merge.mjs";
for (const [field, first, second] of [
  [
    "doi",
    { arxiv: "2401.01234v1" },
    { arxiv: "2401.01234v2", doi: "10.1234/example" },
  ],
  [
    "arxiv",
    { doi: "10.1234/example" },
    { doi: "10.1234/example", arxiv: "2401.01234v2" },
  ],
  [
    "url",
    { doi: "10.1234/example" },
    { doi: "10.1234/example", url: "https://example.org/paper" },
  ],
]) {
  test("review merge retains a later " + field, () => {
    const reports = [
      { source: "ORCID", papers: [{ title: "Example", ...first }] },
      { source: "arXiv", papers: [{ title: "Example", ...second }] },
    ];
    const before = structuredClone(reports);
    const [row, extra] = mergeReports(reports);
    assert.equal(extra, undefined);
    assert.equal(row[field], second[field]);
    assert.equal(row.versions.length, 2);
    assert.deepEqual(row.sources, ["ORCID", "arXiv"]);
    assert.equal(row.needsIdentityCheck, false);
    assert.deepEqual(reports, before);
  });
}
test("review merge preserves identifiers and aliases across a late bridge", () => {
  const reports = [
    { source: "arXiv", papers: [{ arxiv: "2401.01234v1" }] },
    {
      source: "Crossref",
      papers: [{ doi: "10.1234/example", url: "https://example.org/paper" }],
    },
    {
      source: "ORCID",
      papers: [{ arxiv: "2401.01234v2", url: "https://example.org/paper" }],
    },
    { source: "OpenAlex", papers: [{ doi: "10.1234/example" }] },
    { source: "arXiv", papers: [{ arxiv: "2401.01234v3" }] },
  ];
  const before = structuredClone(reports);
  const rows = mergeReports(reports);
  assert.equal(rows.length, 1);
  assert.equal(rows[0].doi, "10.1234/example");
  assert.equal(rows[0].arxiv, "2401.01234v1");
  assert.equal(rows[0].url, "https://example.org/paper");
  assert.equal(rows[0].versions.length, 5);
  assert.deepEqual(rows[0].sources, ["arXiv", "Crossref", "ORCID", "OpenAlex"]);
  assert.equal(rows[0].needsIdentityCheck, false);
  assert.deepEqual(reports, before);
});
test("review merge keeps DOI case and arXiv version matching", () => {
  const rows = mergeReports([
    { source: "ORCID", papers: [{ doi: "10.1234/EXAMPLE" }] },
    {
      source: "Crossref",
      papers: [{ doi: "10.1234/example", arxiv: "2401.01234v1" }],
    },
    { source: "arXiv", papers: [{ arxiv: "2401.01234v2" }] },
  ]);
  assert.equal(rows.length, 1);
  assert.equal(rows[0].doi, "10.1234/EXAMPLE");
  assert.equal(rows[0].arxiv, "2401.01234v1");
  assert.equal(rows[0].versions.length, 3);
});
test("review merge does not identify papers by title alone", () => {
  const rows = mergeReports([
    {
      source: "arXiv",
      papers: [
        { title: "Example", arxiv: "2401.01234v1" },
        { title: "Example", arxiv: "2401.01235v1" },
        { title: "Example" },
      ],
    },
    {
      source: "Crossref",
      papers: [
        { title: "Example", doi: "10.1234/example" },
        { title: "Example" },
      ],
    },
  ]);
  assert.equal(rows.length, 5);
  assert.deepEqual(
    rows.map((row) => row.needsIdentityCheck),
    [true, true, true, false, false],
  );
});
test("review merge accepts empty and unavailable sources", () => {
  assert.deepEqual(mergeReports([]), []);
  assert.deepEqual(
    mergeReports([{ source: "Crossref", papers: [], error: "HTTP 503" }]),
    [],
  );
});
import { mergeLibrary } from "../src/library.mjs";
const bridgePapers = [
  {
    title: "Example",
    doi: "10.1234/example",
    url: "https://doi.org/10.1234/example",
  },
  { title: "Example", arxiv: "2401.01234", url: "https://example.org/paper" },
  {
    title: "Example",
    doi: "10.1234/example",
    url: "https://example.org/paper",
  },
];
test("library merge retains bridge identifiers in every source order", () => {
  for (const order of [
    [0, 1, 2],
    [0, 2, 1],
    [1, 0, 2],
    [1, 2, 0],
    [2, 0, 1],
    [2, 1, 0],
  ]) {
    const items = [],
      keys = new Map();
    for (const i of order)
      mergeLibrary(items, keys, {
        source: "source" + i,
        papers: [bridgePapers[i]],
      });
    assert.equal(items.length, 1, String(order));
    assert.equal(items[0].doi, "10.1234/example", String(order));
    assert.equal(items[0].arxiv, "2401.01234", String(order));
    assert.equal(items[0].versions.length, 3);
    assert.equal(items[0].sources.length, 3);
    // Only serialized records survive a download and fresh import, not the key map.
    const fresh = [],
      freshKeys = new Map();
    mergeLibrary(
      fresh,
      freshKeys,
      JSON.parse(JSON.stringify({ source: "Paper Broadside", papers: items })),
    );
    mergeLibrary(fresh, freshKeys, {
      source: "arXiv",
      papers: [
        {
          title: "Example",
          arxiv: "2401.01234",
          url: "https://arxiv.org/abs/2401.01234",
        },
      ],
    });
    assert.equal(fresh.length, 1, "roundtrip " + order);
  }
});
test("CLI output remains deduplicated after importing into the library", () => {
  const reports = [
    { source: "ORCID", papers: [{ title: "Example", doi: "10.1234/example" }] },
    {
      source: "arXiv",
      papers: [
        { title: "Example", doi: "10.1234/example", arxiv: "2401.01234" },
      ],
    },
  ];
  const items = [],
    keys = new Map();
  mergeLibrary(
    items,
    keys,
    JSON.parse(
      JSON.stringify({
        source: "Paper Broadside",
        papers: mergeReports(reports),
      }),
    ),
  );
  mergeLibrary(items, keys, {
    source: "arXiv",
    papers: [{ title: "Example", arxiv: "2401.01234" }],
  });
  assert.equal(items.length, 1);
});
test("library bridge preserves exclusions and redirects old keys", () => {
  for (const excluded of [0, 1]) {
    const items = [],
      keys = new Map();
    for (const p of bridgePapers.slice(0, 2))
      mergeLibrary(items, keys, { source: "Example", papers: [p] });
    items[excluded].selected = false;
    mergeLibrary(items, keys, { source: "bridge", papers: [bridgePapers[2]] });
    mergeLibrary(items, keys, {
      source: "arXiv",
      papers: [{ arxiv: "2401.01234v2" }],
    });
    assert.equal(items.length, 1);
    assert.equal(items[0].selected, false);
    assert.equal(items[0].arxiv, "2401.01234");
    assert.equal(items[0].versions.length, 4);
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
