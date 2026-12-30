import { readdirSync, readFileSync, lstatSync } from "node:fs";
import { parseSubmission } from "../src/submission.mjs";
import legacy from "./legacy-readers.json" with { type: "json" };
import sources from "../data/reader-sources.json" with { type: "json" };
import { data } from "./check.mjs";
const entries = new Map();
const root = "submissions/";
for (const name of readdirSync(root, { recursive: true })) {
  const file = root + name;
  const stat = lstatSync(file);
  if (stat.isSymbolicLink()) throw Error("投稿不能使用符号链接 " + file);
  if (
    stat.isDirectory() ||
    name === "TEMPLATE.md" ||
    legacy.files.includes(file)
  )
    continue;
  const main = name.includes("/") ? name.split("/")[0] + "/README.md" : name;
  if (
    !/^(?:[^/]+\.md|[^/]+\/README\.md)$/.test(main) ||
    !lstatSync(root + main, { throwIfNoEntry: false })?.isFile()
  )
    throw Error(
      "请使用 submissions/短名.md 或 submissions/短名/README.md 并附证据 " +
        file,
    );
  if (name !== main) continue;
  try {
    entries.set(file, parseSubmission(readFileSync(file, "utf8")));
  } catch (e) {
    throw Error(file + " · " + e.message);
  }
}
export const readers = {};
for (const [id, file] of Object.entries(sources)) {
  if (!data.evidence.some((e) => e.id === id) || !entries.has(file))
    throw Error("读者卡未关联有效证据或新稿 " + id);
  readers[id] = entries.get(file);
}
for (const e of data.evidence) {
  if (!legacy.evidence.includes(e.id) && !readers[e.id])
    throw Error(e.id + " 缺少 data/reader-sources.json 的投稿正文映射");
}
