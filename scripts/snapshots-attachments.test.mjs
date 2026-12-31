import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { data } from "./check.mjs";
import { decodeTextBytes, describe, fileType } from "../src/attachments.mjs";
import { highlight } from "../src/highlight.mjs";
import { readText } from "../src/preview.mjs";
import { loadSnapshots, snapshotRef, snapshots } from "../src/snapshots.mjs";

test("附件类型识别覆盖无后缀 arXiv PDF、sha256 与 ipynb，并支持 UTF-16 文本解码", async () => {
  const arxivPdf = describe("https://arxiv.org/pdf/2406.01574v6#page=14");
  assert.equal(arxivPdf.kind, "pdf");
  assert.equal(arxivPdf.ext, "pdf");
  assert.equal(
    describe("https://export.arxiv.org/pdf/hep-th/9901001v1").kind,
    "pdf",
  );
  assert.equal(describe("https://arxiv.org/abs/2406.01574v6").kind, "link");
  assert.deepEqual(fileType("manifest.sha256"), {
    ext: "sha256",
    kind: "text",
  });
  assert.deepEqual(fileType("mvbench.ipynb"), { ext: "ipynb", kind: "text" });
  assert.match(highlight('{"cells": []}', "ipynb"), /class="hljs-/);

  const utf16le = new Uint8Array([
    0xff, 0xfe, 0x4f, 0x00, 0x4b, 0x00, 0x2d, 0x4e,
  ]);
  assert.equal(decodeTextBytes(utf16le), "OK中");
  const utf16be = new Uint8Array([
    0xfe, 0xff, 0x00, 0x4f, 0x00, 0x4b, 0x4e, 0x2d,
  ]);
  assert.equal(decodeTextBytes(utf16be), "OK中");
  const utf8Bom = new Uint8Array([0xef, 0xbb, 0xbf, 0x68, 0x69]);
  assert.equal(decodeTextBytes(utf8Bom), "hi");
  assert.throws(() => decodeTextBytes(new Uint8Array([0xff, 0x00])));
  assert.equal(
    typeof decodeTextBytes(new Uint8Array([0xff, 0x00]), { fatal: false }),
    "string",
  );

  // Local and streamed remote UTF-16LE files decode without NUL bytes.
  assert.equal(
    await readText({ local: new File([utf16le], "verify_output.txt") }),
    "OK中",
  );
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () =>
    new Response(utf16le, {
      status: 200,
      headers: { "content-type": "text/plain" },
    });
  try {
    assert.equal(
      await readText({ raw: "https://example.org/verify_output.txt" }),
      "OK中",
    );
  } finally {
    globalThis.fetch = originalFetch;
  }

  const readerSrc = readFileSync("src/reader.ts", "utf8");
  assert(readerSrc.includes('"image/jpeg"'));
});

test("附件快照批处理解析边界、支持 UTF-16LE/sha256 并兼容分批预算", () => {
  const sha = "A".repeat(40);
  assert.equal(
    snapshotRef(
      "https://github.com/stlin256/Paper-Broadside/blob/" +
        sha +
        "/submissions/demo/check.py#L1-L5",
    ),
    "a".repeat(40) + ":submissions/demo/check.py",
  );
  for (const bad of [
    "https://github.com/other/paper-broadside/blob/" +
      sha +
      "/submissions/a.md",
    "https://user:pass@github.com/stlin256/paper-broadside/blob/" +
      sha +
      "/submissions/a.md",
    "https://github.com/stlin256/paper-broadside/blob/" + sha + "/src/lib.ts",
    "https://github.com/stlin256/paper-broadside/blob/" +
      sha +
      "/submissions/../README.md",
    "https://github.com/stlin256/paper-broadside/blob/" +
      sha +
      "/submissions/a%0Ab.md",
  ]) {
    assert.equal(snapshotRef(bad), undefined, bad);
  }

  const sampleIds = new Set([
    "EVID-000168",
    "EVID-000173",
    "EVID-000191",
    "EVID-000208",
    "EVID-000087",
  ]);
  const subset = data.evidence.filter((e) => sampleIds.has(e.id));
  const batched = loadSnapshots(subset);
  const chunked = loadSnapshots(subset, { batchByteBudget: 1024 });
  assert.deepEqual([...chunked.entries()], [...batched.entries()]);

  // All three UTF-16LE verify_output.txt files and manifest.sha256 now produce clean snapshots.
  const decodedUrls = [...batched.keys()];
  assert(
    decodedUrls.some((u) =>
      u.endsWith("maniskill-liftpeg-upright/evidence/verify_output.txt"),
    ),
  );
  assert(
    decodedUrls.some((u) =>
      u.endsWith(
        "infinitebench-readme-score-mismatch/evidence/verify_output.txt",
      ),
    ),
  );
  assert(
    decodedUrls.some((u) =>
      u.endsWith(
        "rlbench-removecups-condition-carryover/evidence/verify_output.txt",
      ),
    ),
  );
  assert(
    decodedUrls.some((u) =>
      u.endsWith("d4rl-qlearning-done-flag/evidence/manifest.sha256"),
    ),
  );
  for (const [url, entry] of batched) {
    assert(!entry.text.includes("\u0000"), url + " 不应包含 NUL 字节");
  }
  // Oversized 2.5 MB CSV remains excluded.
  assert(
    !decodedUrls.some((u) => u.endsWith("hf_test_index.csv")),
    "超过 1 MB 的附件不应打包进快照",
  );
  assert(snapshots instanceof Map);
  assert(snapshots.size >= 582);
});
