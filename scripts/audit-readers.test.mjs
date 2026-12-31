import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { auditReaders } from "./audit-readers.mjs";
import { fields } from "../src/submission.mjs";

function fixture(t) {
  const dir = mkdtempSync(join(tmpdir(), "reader-audit-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const git = (...args) =>
    execFileSync("git", ["-C", dir, ...args], { encoding: "utf8" }).trim();
  git("init", "-q");
  const commit = () => {
    git("add", ".");
    git(
      "-c",
      "user.name=Test",
      "-c",
      "user.email=test@example.org",
      "-c",
      "commit.gpgsign=false",
      "commit",
      "-qm",
      "snapshot",
    );
    return git("rev-parse", "HEAD");
  };
  const doc = "submissions/example/README.md",
    image = "submissions/example/evidence/a.png";
  mkdirSync(join(dir, "submissions/example/evidence"), { recursive: true });
  mkdirSync(join(dir, "data/evidence"), { recursive: true });
  const write = (file, value) => writeFileSync(join(dir, file), value);
  const md =
    fields
      .map(
        ([k]) =>
          "## " +
          k +
          "\n\n" +
          (k === "来源定位" ? "https://example.org/ 表一" : k + "内容"),
      )
      .join("\n\n") + "\n\n## 互动配图\n\n![原说法 · 图一](evidence/a.png)";
  write(doc, md);
  write(image, "one");
  const pinned = commit();
  const register = (sha, path = doc) => {
    const materials =
      "https://github.com/stlin256/paper-broadside/blob/" + sha + "/" + doc;
    write(
      "data/evidence/example.json",
      JSON.stringify({
        id: "EVID-000001",
        caseId: "PIR-2026-000001",
        materials,
      }),
    );
    write("data/reader-sources.json", JSON.stringify({ "EVID-000001": path }));
    return commit();
  };
  const initial = register(pinned);
  return { dir, doc, md, image, initial, pinned, write, commit, register };
}
test("只读取提交，正文未改也发现同路径图片被替换，旧 ref 可重查", (t) => {
  const { dir, image, initial, write, commit } = fixture(t);
  write(image, "two");
  assert.equal(auditReaders(dir).counts.same, 1);
  commit();
  assert.deepEqual(auditReaders(dir).rows[0].changes, [
    "配图内容 evidence/a.png",
  ]);
  assert.equal(auditReaders(dir, initial).counts.same, 1);
});
test("拆分正文、来源和配图说明的改动，缺图转为待确认", (t) => {
  const { dir, doc, md, write, commit } = fixture(t);
  write(
    doc,
    md
      .replace("原说法内容", "修订说明")
      .replace("表一", "表二")
      .replace("图一", "图二"),
  );
  commit();
  assert.deepEqual(auditReaders(dir).rows[0].changes, [
    "原说法",
    "来源定位",
    "配图说明、步骤或路径",
  ]);
  write(doc, md.replace("a.png", "b.png"));
  commit();
  assert.match(auditReaders(dir).rows[0].reason, /配图缺失/);
});
test("缺少固定历史和映射错位不标成一致，错误 ref 直接失败", (t) => {
  const { dir, pinned, register } = fixture(t);
  register("a".repeat(40));
  assert.equal(auditReaders(dir).counts.uncertain, 1);
  register(pinned, "submissions/another.md");
  assert.match(auditReaders(dir).rows[0].reason, /路径/);
  assert.throws(() => auditReaders(dir, "unknown-ref"));
});
test("固定版与当前版正文相同但缺少必填区块时仍待确认", (t) => {
  const { dir, doc, md, write, commit, register } = fixture(t);
  write(doc, md.replace("## 动手核对", "## 旧版操作说明"));
  register(commit());
  const [row] = auditReaders(dir).rows;
  assert.equal(row.status, "uncertain");
  assert.match(row.reason, /无法按当前规约解析/);
});
