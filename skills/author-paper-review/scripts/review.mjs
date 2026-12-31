import { candidates, gather } from "./all.mjs";
import { parseAuthorId } from "./index.mjs";
import { mergeReports } from "./merge.mjs";
import { execFile } from "node:child_process";
import { existsSync, realpathSync } from "node:fs";
import { promisify } from "node:util";
import { fileURLToPath } from "node:url";

const execFileAsync = promisify(execFile);

export function pythonCandidates(platform = process.platform) {
  return platform === "win32"
    ? [
        ["py", ["-3"]],
        ["python", []],
        ["python3", []],
      ]
    : [
        ["python3", []],
        ["python", []],
      ];
}

export function normalizeReviewId(raw) {
  const parsed = parseAuthorId(raw);
  if (!parsed) throw Error("编号格式错误");
  return parsed.id;
}

export async function runArxivScript(
  name,
  {
    scriptPath = fileURLToPath(new URL("./arxiv.py", import.meta.url)),
    platform = process.platform,
    runner = execFileAsync,
  } = {},
) {
  let lastError = "未找到可用的 Python 3 解释器";
  for (const [cmd, prefix] of pythonCandidates(platform)) {
    try {
      const res = await runner(cmd, [...prefix, scriptPath, name], {
        maxBuffer: 64 * 1024 * 1024,
      });
      return JSON.parse(res.stdout);
    } catch (e) {
      if (typeof e?.stdout === "string" && e.stdout.trim()) {
        try {
          return JSON.parse(e.stdout);
        } catch {}
      }
      lastError = e?.message || String(e);
      if (e?.code === "ENOENT" || !e?.stdout) continue;
      break;
    }
  }
  return { source: "arXiv", error: lastError, papers: [] };
}

async function main() {
  const [name, rawId] = process.argv.slice(2);
  if (!name) throw Error('review.mjs "姓名" [确认的作者编号]');
  if (!rawId) {
    console.log(JSON.stringify(await candidates(name), null, 2));
    return;
  }
  const id = normalizeReviewId(rawId);
  const arxiv = runArxivScript(name);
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

// Older Node releases may lack import.meta.main. Compare physical paths there.
if (
  import.meta.main ??
  (process.argv[1] &&
    existsSync(process.argv[1]) &&
    realpathSync(process.argv[1]) === realpathSync(import.meta.filename))
) {
  await main();
}
