import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { gather } from "../skills/author-paper-review/scripts/all.mjs";
import { collect } from "../skills/author-paper-review/scripts/index.mjs";
import { mergeReports } from "../skills/author-paper-review/scripts/merge.mjs";
import {
  normalizeReviewId,
  pythonCandidates,
  runArxivScript,
} from "../skills/author-paper-review/scripts/review.mjs";

test("作者审查 Skill 跨平台 Python 调用、多摘要 ORCID、S2 节流与异常字段容错", async () => {
  // 1) review.mjs ID parsing accepts full ORCID & S2 URLs and cross-platform Python candidates.
  assert.equal(
    normalizeReviewId("https://orcid.org/0000-0002-1825-009x/?lang=en"),
    "0000-0002-1825-009X",
  );
  assert.equal(
    normalizeReviewId("https://www.semanticscholar.org/author/Ada/1741101"),
    "1741101",
  );
  assert.throws(() => normalizeReviewId("not-an-id"), /编号格式错误/);
  assert.deepEqual(
    pythonCandidates("win32").map(([cmd]) => cmd),
    ["py", "python", "python3"],
  );
  assert.deepEqual(
    pythonCandidates("linux").map(([cmd]) => cmd),
    ["python3", "python"],
  );

  const tried = [];
  const arxivRes = await runArxivScript("Ada", {
    platform: "win32",
    runner: async (cmd, args) => {
      tried.push(cmd);
      if (cmd === "py") {
        const err = new Error("spawn py ENOENT");
        err.code = "ENOENT";
        throw err;
      }
      assert.equal(args.at(-1), "Ada");
      return {
        stdout: JSON.stringify({
          source: "arXiv",
          query: "Ada",
          papers: [{ title: "T", arxiv: "2401.00001v1" }],
          error: "",
        }),
      };
    },
  });
  assert.deepEqual(tried, ["py", "python"]);
  assert.equal(arxivRes.error, "");
  assert.equal(arxivRes.papers.length, 1);

  // 2) ORCID collect reads across all work-summaries and skips malformed leading external IDs.
  const originalFetch = globalThis.fetch;
  try {
    globalThis.fetch = async (url) => {
      const u = String(url);
      if (u.includes("pub.orcid.org")) {
        return new Response(
          JSON.stringify({
            group: [
              {
                "external-ids": {
                  "external-id": [
                    {
                      "external-id-type": "DOI",
                      "external-id-value": "invalid-doi",
                      "external-id-relationship": "self",
                    },
                  ],
                },
                "work-summary": [
                  {
                    title: null,
                    "publication-date": null,
                    "put-code": 10,
                    "external-ids": { "external-id": [] },
                  },
                  {
                    title: { title: { value: "Recovered Title" } },
                    "publication-date": { year: { value: "2025" } },
                    "put-code": 11,
                    "external-ids": {
                      "external-id": [
                        {
                          "external-id-type": "doi",
                          "external-id-value": "10.1234/recovered",
                          "external-id-relationship": "self",
                        },
                        {
                          "external-id-type": "ARXIV",
                          "external-id-value": "2501.01234v2",
                          "external-id-relationship": "self",
                        },
                      ],
                    },
                  },
                ],
              },
            ],
          }),
          { status: 200 },
        );
      }
      throw new Error("unexpected " + u);
    };
    const orcidRes = await collect("0000-0002-1825-0097");
    assert.equal(orcidRes.papers.length, 1);
    assert.equal(orcidRes.papers[0].title, "Recovered Title");
    assert.equal(orcidRes.papers[0].year, "2025");
    assert.equal(orcidRes.papers[0].doi, "10.1234/recovered");
    assert.equal(orcidRes.papers[0].arxiv, "2501.01234v2");

    // 3) S2 collect uses w.url and avoids undefined paperId URL; gather paces S2 metadata before papers and guards missing Europe PMC fields.
    const s2Order = [];
    globalThis.fetch = async (url) => {
      const u = String(url);
      if (u.includes("/author/1741101?")) {
        s2Order.push("meta");
        return new Response(
          JSON.stringify({
            externalIds: { ORCID: "0000-0002-1825-0097" },
          }),
          { status: 200 },
        );
      }
      if (u.includes("/author/1741101/papers")) {
        s2Order.push("papers");
        return new Response(
          JSON.stringify({
            data: [
              {
                paperId: null,
                title: "Has URL Only",
                year: 2024,
                url: "https://example.org/p1",
                externalIds: {},
              },
              {
                paperId: null,
                title: "No ID No URL",
                year: 2023,
                externalIds: {},
              },
            ],
          }),
          { status: 200 },
        );
      }
      if (u.includes("api.crossref.org")) {
        return new Response(
          JSON.stringify({ message: { "total-results": 0, items: [] } }),
          { status: 200 },
        );
      }
      if (u.includes("api.openalex.org")) {
        return new Response(
          JSON.stringify({ results: [], meta: { next_cursor: null } }),
          { status: 200 },
        );
      }
      if (u.includes("europepmc")) {
        return new Response(
          JSON.stringify({
            hitCount: 1,
            resultList: {
              result: [{ title: "Missing Source ID", pubYear: "2024" }],
            },
          }),
          { status: 200 },
        );
      }
      throw new Error("unexpected " + u);
    };
    const gathered = await gather({ id: "1741101", name: "1741101" });
    assert.deepEqual(s2Order, ["meta", "papers"]);
    const s2Report = gathered.find((r) => r.source === "Semantic Scholar");
    assert.equal(s2Report.papers[0].url, "https://example.org/p1");
    assert.equal(s2Report.papers[1].url, undefined);
    const epmcReport = gathered.find((r) => r.source === "Europe PMC");
    assert.equal(epmcReport.papers[0].url, undefined);
  } finally {
    globalThis.fetch = originalFetch;
  }

  // 4) Python helper scripts parse arXiv error feeds, missing args, and S2 dedup safely.
  const py = pythonCandidates().find(
    ([cmd, prefix]) =>
      spawnSync(cmd, [...prefix, "-c", "import sys"], {
        stdio: "ignore",
      }).status === 0,
  );
  if (py) {
    const [cmd, prefix] = py;
    const pyCheck = spawnSync(
      cmd,
      [
        ...prefix,
        "-c",
        `
import io, importlib.util, types
def load(p):
    spec = importlib.util.spec_from_file_location("m", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
arxiv = load("skills/author-paper-review/scripts/arxiv.py")
err_xml = io.StringIO('''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
  <opensearch:totalResults>1</opensearch:totalResults>
  <entry>
    <id>https://arxiv.org/api/errors#incorrect_id_format</id>
    <title>Error</title>
    <summary>bad query</summary>
  </entry>
</feed>''')
try:
    arxiv.parse_feed(err_xml)
    raise AssertionError("expected ValueError")
except ValueError as e:
    assert "bad query" in str(e)
ok_xml = io.StringIO('''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
  <opensearch:totalResults>1</opensearch:totalResults>
  <entry>
    <id>http://arxiv.org/abs/2401.01234v2</id>
    <title>Schrödinger α–β Test</title>
    <published>2024-01-02T00:00:00Z</published>
    <author><name>Łukasz</name></author>
  </entry>
</feed>''')
total, count, papers = arxiv.parse_feed(ok_xml)
assert total == 1 and count == 1 and papers[0]["arxiv"] == "2401.01234v2"
sem = load("skills/author-paper-review/scripts/semantic.py")
rows = sem.collect_records([
    types.SimpleNamespace(paperId="p1", title="A", year=2024, externalIds={"DOI": "10.1000/dup"}, url=None),
    types.SimpleNamespace(paperId="p2", title="B", year=2024, externalIds={"DOI": "10.1000/dup"}, url=None),
    types.SimpleNamespace(paperId=None, title="C", year=2023, externalIds=None, url=None),
])
assert len(rows) == 3
def flaky():
    yield types.SimpleNamespace(paperId="p1", title="Partial", year=2024, externalIds={}, url=None)
    raise RuntimeError("429")
partial = []
try:
    sem.collect_records(flaky(), partial)
except RuntimeError:
    pass
assert len(partial) == 1 and partial[0]["title"] == "Partial"
`,
      ],
      { encoding: "utf8" },
    );
    assert.equal(pyCheck.status, 0, pyCheck.stderr);
  }
});

test("ORCID collect 按摘要保留冲突标识、兼容时跨摘要补全并跳过空项", async () => {
  const originalFetch = globalThis.fetch;
  try {
    globalThis.fetch = async (url) => {
      assert.match(String(url), /pub\.orcid\.org/);
      return new Response(
        JSON.stringify({
          group: [
            // 1) A !== B: summary 0 has DOI A, summary 1 has DOI B + arXiv X; must NOT produce A + X or drop B.
            {
              "external-ids": {
                "external-id": [
                  {
                    "external-id-type": "doi",
                    "external-id-value": "10.1000/a",
                    "external-id-relationship": "self",
                  },
                  {
                    "external-id-type": "doi",
                    "external-id-value": "10.1000/b",
                    "external-id-relationship": "self",
                  },
                  {
                    "external-id-type": "arxiv",
                    "external-id-value": "2401.00001v1",
                    "external-id-relationship": "self",
                  },
                ],
              },
              "work-summary": [
                {
                  title: { title: { value: "Paper A" } },
                  "publication-date": { year: { value: "2024" } },
                  "put-code": 101,
                  "external-ids": {
                    "external-id": [
                      {
                        "external-id-type": "doi",
                        "external-id-value": "10.1000/a",
                        "external-id-relationship": "self",
                      },
                    ],
                  },
                },
                {
                  title: { title: { value: "Paper B" } },
                  "publication-date": { year: { value: "2024" } },
                  "put-code": 102,
                  "external-ids": {
                    "external-id": [
                      {
                        "external-id-type": "doi",
                        "external-id-value": "10.1000/b",
                        "external-id-relationship": "self",
                      },
                      {
                        "external-id-type": "arxiv",
                        "external-id-value": "2401.00001v1",
                        "external-id-relationship": "self",
                      },
                    ],
                  },
                },
              ],
            },
            // 2) A === B (case-insensitive) + trailing null summary: cross-fills arXiv X and skips null.
            {
              "external-ids": { "external-id": [] },
              "work-summary": [
                {
                  title: { title: { value: "Same DOI Paper" } },
                  "publication-date": { year: { value: "2025" } },
                  "put-code": 201,
                  "external-ids": {
                    "external-id": [
                      null,
                      {
                        "external-id-type": "doi",
                        "external-id-value": "10.1000/same",
                        "external-id-relationship": "self",
                      },
                    ],
                  },
                },
                {
                  title: null,
                  "publication-date": null,
                  "put-code": 202,
                  "external-ids": {
                    "external-id": [
                      {
                        "external-id-type": "DOI",
                        "external-id-value": "10.1000/SAME",
                        "external-id-relationship": "self",
                      },
                      {
                        "external-id-type": "arxiv",
                        "external-id-value": "2502.00002v1",
                        "external-id-relationship": "self",
                      },
                    ],
                  },
                },
                null,
              ],
            },
            // 3) Null group and null-only work-summary are skipped cleanly.
            null,
            { "external-ids": null, "work-summary": [null] },
            // 4) Ambiguous 3-way group (arXiv X, DOI C, DOI D) does not arbitrarily pair X with C or D.
            {
              "external-ids": { "external-id": [] },
              "work-summary": [
                {
                  title: { title: { value: "Ambiguous ArXiv" } },
                  "publication-date": { year: { value: "2023" } },
                  "put-code": 301,
                  "external-ids": {
                    "external-id": [
                      {
                        "external-id-type": "arxiv",
                        "external-id-value": "2303.00003v1",
                        "external-id-relationship": "self",
                      },
                    ],
                  },
                },
                {
                  title: { title: { value: "Ambiguous C" } },
                  "publication-date": { year: { value: "2023" } },
                  "put-code": 302,
                  "external-ids": {
                    "external-id": [
                      {
                        "external-id-type": "doi",
                        "external-id-value": "10.1000/c",
                        "external-id-relationship": "self",
                      },
                    ],
                  },
                },
                {
                  title: { title: { value: "Ambiguous D" } },
                  "publication-date": { year: { value: "2023" } },
                  "put-code": 303,
                  "external-ids": {
                    "external-id": [
                      {
                        "external-id-type": "doi",
                        "external-id-value": "10.1000/d",
                        "external-id-relationship": "self",
                      },
                    ],
                  },
                },
              ],
            },
          ],
        }),
        { status: 200 },
      );
    };

    const orcidRes = await collect("0000-0002-1825-0097");
    const byTitle = new Map(orcidRes.papers.map((p) => [p.title, p]));

    // A !== B kept separate with exact put-code provenance; never A + X.
    assert.equal(byTitle.get("Paper A")?.doi, "10.1000/a");
    assert.equal(byTitle.get("Paper A")?.arxiv, undefined);
    assert.equal(
      byTitle.get("Paper A")?.url,
      "https://orcid.org/0000-0002-1825-0097/work/101",
    );
    assert.equal(byTitle.get("Paper B")?.doi, "10.1000/b");
    assert.equal(byTitle.get("Paper B")?.arxiv, "2401.00001v1");
    assert.equal(
      byTitle.get("Paper B")?.url,
      "https://orcid.org/0000-0002-1825-0097/work/102",
    );

    // Feeding ORCID + external (B + X) into mergeReports keeps A and B cleanly separated without conflict.
    const merged = mergeReports([
      {
        source: "ORCID",
        papers: [byTitle.get("Paper A"), byTitle.get("Paper B")],
      },
      {
        source: "Crossref",
        papers: [
          {
            title: "Paper B External",
            year: "2024",
            doi: "10.1000/b",
            arxiv: "2401.00001v1",
          },
        ],
      },
    ]);
    assert.equal(merged.length, 2);
    assert.ok(merged.every((m) => !m.identityConflicts));
    const mergedA = merged.find((m) => m.doi === "10.1000/a");
    const mergedB = merged.find((m) => m.doi === "10.1000/b");
    assert.equal(mergedA?.arxiv, undefined);
    assert.equal(mergedB?.arxiv, "2401.00001v1");
    assert.deepEqual(mergedB?.sources.sort(), ["Crossref", "ORCID"]);

    // A === B still cross-fills arXiv and survives trailing null summary.
    assert.equal(byTitle.get("Same DOI Paper")?.doi, "10.1000/same");
    assert.equal(byTitle.get("Same DOI Paper")?.arxiv, "2502.00002v1");

    // 3-way ambiguous group keeps all three unmixed.
    assert.equal(byTitle.get("Ambiguous ArXiv")?.doi, undefined);
    assert.equal(byTitle.get("Ambiguous ArXiv")?.arxiv, "2303.00003v1");
    assert.equal(byTitle.get("Ambiguous C")?.arxiv, undefined);
    assert.equal(byTitle.get("Ambiguous D")?.arxiv, undefined);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
