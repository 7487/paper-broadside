// Read committed objects only. Never check out or execute submission files.
import { execFileSync } from "node:child_process";
import { parseArgs } from "node:util";
import { posix } from "node:path";
import { existsSync, realpathSync } from "node:fs";
import { material, registryPaths } from "./audit-registrations.mjs";
import { parseFigures } from "../src/figures.mjs";
import { parseSubmission } from "../src/submission.mjs";

export function auditReaders(root, ref = "HEAD") {
  const git = (...args) =>
    execFileSync("git", ["-C", root, ...args], {
      encoding: "utf8",
      maxBuffer: 32 * 1024 * 1024,
      stdio: ["ignore", "pipe", "pipe"],
      env: { ...process.env, GIT_NO_LAZY_FETCH: "1" },
    });
  const head = git(
    "rev-parse",
    "--verify",
    "--end-of-options",
    ref + "^{commit}",
  ).trim();
  const read = (path) => JSON.parse(git("cat-file", "blob", head + ":" + path));
  const paths = git(
    "ls-tree",
    "-r",
    "--name-only",
    "-z",
    head,
    "--",
    "data/evidence",
  ).split("\0");
  const evidence = new Map();
  for (const e of registryPaths(paths, "evidence").flatMap(read)) {
    if (evidence.has(e.id)) throw Error("重复证据编号 " + e.id);
    evidence.set(e.id, e);
  }
  const mapping = read("data/reader-sources.json");
  if (!mapping || typeof mapping !== "object" || Array.isArray(mapping))
    throw Error("无效的读者卡映射");
  const rows = Object.entries(mapping).map(([id, path]) => {
    const e = evidence.get(id);
    const pinned = material(e?.materials);
    const row = {
      id,
      caseId: e?.caseId,
      path,
      pinned: pinned?.oid,
      changes: [],
    };
    const unknown = (reason) => ({ ...row, status: "uncertain", reason });
    if (!pinned) return unknown("缺少可定位的固定提交");
    if (pinned.path !== path) return unknown("映射与材料路径不一致");
    const doc = (revision) => git("cat-file", "blob", revision + ":" + path);
    let before, after;
    try {
      before = doc(pinned.oid);
    } catch {
      return unknown("无法读取固定版本正文");
    }
    try {
      after = doc(head);
    } catch {
      return unknown("无法读取当前正文");
    }
    let oldImages, newImages;
    try {
      // Identical snapshots may both predate the current reader contract.
      const a = parseSubmission(before);
      oldImages = parseFigures(before);
      newImages = before === after ? oldImages : parseFigures(after);
      if (before !== after) {
        const b = parseSubmission(after);
        for (const k of Object.keys(a)) if (a[k] !== b[k]) row.changes.push(k);
        if (JSON.stringify(oldImages) !== JSON.stringify(newImages))
          row.changes.push("配图说明、步骤或路径");
        if (!row.changes.length) row.changes.push("其他 Markdown 差异");
      }
    } catch {
      return unknown("无法按当前规约解析正文或配图");
    }
    // A figure can be replaced without a single byte changing in Markdown.
    const oldPaths = new Set(oldImages.map((f) => f.path));
    const newPaths = new Set(newImages.map((f) => f.path));
    for (const picture of new Set([...oldPaths, ...newPaths])) {
      const file = posix.join(posix.dirname(path), picture);
      const imageId = (revision) => {
        const line = git(
          "--literal-pathspecs",
          "ls-tree",
          "-z",
          revision,
          "--",
          file,
        );
        return /^100(?:644|755) blob ([a-f0-9]+)\t/.exec(line)?.[1];
      };
      const a = oldPaths.has(picture) && imageId(pinned.oid),
        b = newPaths.has(picture) && imageId(head);
      if (a === undefined || b === undefined)
        return unknown("配图缺失或不是普通文件 " + picture);
      if (a && b && a !== b) row.changes.push("配图内容 " + picture);
    }
    return { ...row, status: row.changes.length ? "changed" : "same" };
  });
  const counts = { same: 0, changed: 0, uncertain: 0 };
  for (const r of rows) counts[r.status]++;
  return { snapshot: head, counts, rows };
}

if (
  import.meta.main ??
  (process.argv[1] &&
    existsSync(process.argv[1]) &&
    realpathSync(process.argv[1]) === realpathSync(import.meta.filename))
) {
  try {
    const { values } = parseArgs({
      options: { ref: { type: "string" }, json: { type: "boolean" } },
    });
    const report = auditReaders(
      realpathSync(import.meta.dirname + "/.."),
      values.ref,
    );
    if (values.json) console.log(JSON.stringify(report, null, 2));
    else {
      const { same, changed, uncertain } = report.counts;
      console.log(
        "快照",
        report.snapshot,
        "· 一致",
        same,
        "· 有变化",
        changed,
        "· 待确认",
        uncertain,
      );
      for (const r of report.rows)
        if (r.status !== "same")
          console.log(
            r.id,
            r.caseId,
            r.path,
            r.pinned ?? "—",
            r.reason ?? r.changes.join("、"),
          );
    }
  } catch (error) {
    console.error("读者卡对账失败", error.message);
    process.exitCode = 1;
  }
}
