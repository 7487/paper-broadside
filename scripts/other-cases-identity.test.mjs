import test from "node:test";
import assert from "node:assert/strict";
import { otherCasesForPaper } from "../src/cases.mjs";

test("同篇调查支持 arXiv 跨版本、DataCite arXiv DOI 与归一化 DOI 链接互链", () => {
  const v1 = { id: "P1", paperUrl: "https://arxiv.org/abs/2311.07911v1" };
  const v2 = { id: "P2", paperUrl: "https://arxiv.org/pdf/2311.07911v2.pdf" };
  const datacite = { id: "P3", doi: "10.48550/arXiv.2311.07911" };
  const pubWithArxiv = {
    id: "P4",
    doi: "10.18653/v1/2023.emnlp-main.20",
    paperUrl: "https://arxiv.org/abs/2311.07911v3",
  };
  const encodedDoiUrl = {
    id: "P5",
    paperUrl: "https://doi.org/10.18653/v1%2F2023.emnlp-main.20",
  };
  const otherArxiv = {
    id: "P6",
    doi: "10.48550/arXiv.9999.99999",
    paperUrl: "https://example.org/shared",
  };
  const conflictPub = {
    id: "P7",
    doi: "10.1000/different",
    paperUrl: "https://arxiv.org/abs/2311.07911v1",
  };
  const pool = [
    v1,
    v2,
    datacite,
    pubWithArxiv,
    encodedDoiUrl,
    otherArxiv,
    conflictPub,
  ];

  assert.deepEqual(
    otherCasesForPaper(pool, v1).map((c) => c.id),
    ["P2", "P3", "P4", "P7"],
  );
  assert.deepEqual(
    otherCasesForPaper(pool, datacite).map((c) => c.id),
    ["P1", "P2", "P4", "P7"],
  );
  // Conflicting publisher DOIs never match even with same arXiv paperUrl; encoded DOI URL matches publisher DOI.
  assert.deepEqual(
    otherCasesForPaper(pool, pubWithArxiv).map((c) => c.id),
    ["P1", "P2", "P3", "P5"],
  );
  // Different arXiv IDs never match even with shared fallback URL.
  assert.deepEqual(
    otherCasesForPaper(
      [
        {
          id: "X",
          doi: "10.48550/arXiv.2311.07911",
          paperUrl: "https://example.org/shared",
        },
        otherArxiv,
      ],
      otherArxiv,
    ),
    [],
  );
  // Same arXiv via DataCite DOI + arXiv URL (different version) is consistent, not conflicted.
  const sameArxivBoth = {
    id: "P8",
    doi: "10.48550/arXiv.2311.07911",
    paperUrl: "https://arxiv.org/abs/2311.07911v4",
  };
  assert.deepEqual(
    otherCasesForPaper([v1, sameArxivBoth], sameArxivBoth).map((c) => c.id),
    ["P1"],
  );
});

test("单条记录含相互冲突的出版商 DOI 或多 arXiv 编号时双向均不互链且不回退 URL", () => {
  // 1) Self-conflicting publisher DOIs (doi vs doi.org paperUrl).
  const conflictDoi = {
    id: "A1",
    doi: "10.1000/a",
    paperUrl: "https://doi.org/10.1000/b",
  };
  const targetDoi = { id: "B1", doi: "10.1000/b" };
  const sameDoiUrl = { id: "B2", paperUrl: "https://doi.org/10.1000/b" };
  assert.deepEqual(
    otherCasesForPaper([conflictDoi, targetDoi, sameDoiUrl], conflictDoi),
    [],
  );
  assert.deepEqual(otherCasesForPaper([conflictDoi, targetDoi], targetDoi), []);
  assert.deepEqual(
    otherCasesForPaper([conflictDoi, sameDoiUrl], sameDoiUrl),
    [],
  );

  // 2) Self-conflicting arXiv IDs (DataCite arXiv DOI vs different arXiv paperUrl).
  const conflictArxiv = {
    id: "A2",
    doi: "10.48550/arXiv.2311.07911",
    paperUrl: "https://arxiv.org/abs/2401.00001v1",
  };
  const targetArxivDoi = { id: "C1", doi: "10.48550/arXiv.2401.00001" };
  const sameArxivUrl = {
    id: "C2",
    paperUrl: "https://arxiv.org/abs/2401.00001v1",
  };
  assert.deepEqual(
    otherCasesForPaper(
      [conflictArxiv, targetArxivDoi, sameArxivUrl],
      conflictArxiv,
    ),
    [],
  );
  assert.deepEqual(
    otherCasesForPaper([conflictArxiv, targetArxivDoi], targetArxivDoi),
    [],
  );
  assert.deepEqual(
    otherCasesForPaper([conflictArxiv, sameArxivUrl], sameArxivUrl),
    [],
  );

  // 3) Same publisher DOI paired with conflicting arXiv works does not link.
  const sharedDoiA = {
    id: "D1",
    doi: "10.1000/proceedings",
    paperUrl: "https://arxiv.org/abs/2311.07911v1",
  };
  const sharedDoiB = {
    id: "D2",
    doi: "10.1000/proceedings",
    paperUrl: "https://arxiv.org/abs/2401.00001v1",
  };
  assert.deepEqual(
    otherCasesForPaper([sharedDoiA, sharedDoiB], sharedDoiA),
    [],
  );
  assert.deepEqual(
    otherCasesForPaper([sharedDoiA, sharedDoiB], sharedDoiB),
    [],
  );
});
