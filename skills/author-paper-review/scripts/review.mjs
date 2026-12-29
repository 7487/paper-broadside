import { candidates, gather } from "./all.mjs";
import { mergeReports } from "./merge.mjs";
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
        papers: mergeReports(reports),
      },
      null,
      2,
    ),
  );
}
