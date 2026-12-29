import { candidates, gather } from "./all.mjs";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { fileURLToPath } from "node:url";
const [name, id] = process.argv.slice(2);
if (!name) throw Error('review.mjs "姓名" [确认的作者编号]');
if (!id) {
  console.log(JSON.stringify(await candidates(name), null, 2));
} else {
  if (!/^(?:\d+|\d{4}-\d{4}-\d{4}-\d{3}[\dX])$/i.test(id))
    throw Error("编号格式错误");
  const arxiv = promisify(execFile)(
    "python3",
    [fileURLToPath(new URL("./arxiv.py", import.meta.url)), name],
    { maxBuffer: 64 * 1024 * 1024 },
  )
    .then((r) => JSON.parse(r.stdout))
    .catch((e) => {
      try {
        return JSON.parse(e.stdout);
      } catch {
        return { source: "arXiv", error: e.message, papers: [] };
      }
    });
  const reports = await gather({ name, id });
  reports.push(await arxiv);
  const rows = new Set(),
    keys = new Map();
  for (const r of reports)
    for (const p of r.papers) {
      const ids = [
        p.doi?.toLowerCase(),
        p.arxiv?.replace(/v\d+$/, ""),
        p.url,
      ].filter(Boolean);
      const matches = [...new Set(ids.map((k) => keys.get(k)).filter(Boolean))];
      const row = matches.shift() || { ...p, versions: [], sources: [] };
      for (const duplicate of matches) {
        rows.delete(duplicate);
        row.versions.push(...duplicate.versions);
        row.sources.push(...duplicate.sources);
        for (const [k, v] of keys) if (v === duplicate) keys.set(k, row);
      }
      row.sources = [...new Set([...row.sources, r.source])];
      row.versions.push({ ...p, source: r.source });
      row.needsIdentityCheck = row.sources.every((x) => x === "arXiv");
      rows.add(row);
      for (const k of ids) keys.set(k, row);
    }
  console.log(
    JSON.stringify(
      {
        name,
        id,
        source: "Paper Broadside",
        retrieved: new Date().toISOString(),
        sources: reports.map((r) => ({
          source: r.source,
          count: r.papers.length,
          error: r.error,
        })),
        papers: [...rows],
      },
      null,
      2,
    ),
  );
}
