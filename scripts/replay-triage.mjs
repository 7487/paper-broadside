import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { posix, join } from "node:path";
import { pathToFileURL } from "node:url";
import { parseSubmission } from "../src/submission.mjs";
import { parseFigures } from "../src/figures.mjs";

const repo = "stlin256/paper-broadside";
const fields =
  "number,url,title,createdAt,updatedAt,author,headRefOid,baseRefName,isDraft,body,comments,reviews,files,changedFiles,statusCheckRollup,reviewDecision";
const run = (cmd, args, input) =>
  execFileSync(cmd, args, {
    input,
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  });
const gh = (...args) => JSON.parse(run("gh", args));
const list = (keys) =>
  gh(
    "pr",
    "list",
    "-R",
    repo,
    "--state",
    "open",
    "--limit",
    "1000",
    "--json",
    keys,
  );
const mainPath = /^submissions\/(?:[^/]+\.md|[^/]+\/README\.md)$/;
const isPaper = (f) =>
  f.path.startsWith("submissions/") && f.path !== "submissions/TEMPLATE.md";
const shaIn = (s, sha) =>
  [...s.matchAll(/\b[a-f\d]{7,40}\b/gi)].some((m) =>
    sha.startsWith(m[0].toLowerCase()),
  );
export function batches(prs) {
  const byId = new Map(prs.map((p) => [p.number, p])),
    out = new Map();
  for (const p of prs)
    for (const c of p.comments) {
      if (!/确认/.test(c.body)) continue;
      for (const m of c.body.matchAll(/#(\d+)\s+([a-f\d]{7,40})\b/gi)) {
        const q = byId.get(+m[1]);
        if (
          !q ||
          !p.author?.login ||
          q.author?.login !== p.author.login ||
          !q.headRefOid.startsWith(m[2])
        )
          continue;
        const section = c.body
          .slice(0, m.index)
          .split(/\*\*第.{1,4}组\*\*/)
          .at(-1);
        out.set(q.number, {
          source: c.url,
          authorReply: c.author.login === q.author.login,
          partial: /原有确认不必重做/.test(section),
        });
      }
    }
  return out;
}
export function inspect(md, path, tree, legacy) {
  const errors = [],
    notes = [];
  if (!md.trim()) return { errors: ["正文为空"], notes };
  try {
    parseSubmission(md);
    parseFigures(md);
  } catch (e) {
    (legacy ? notes : errors).push((legacy ? "旧稿待适配 · " : "") + e.message);
  }
  for (const m of md
    .replace(/^```[^]*?^```/gm, "")
    .matchAll(/\]\(<?((?:\.\/)?evidence\/[^\s)>]+)>?\)/g)) {
    let target;
    try {
      target = decodeURIComponent(m[1].split(/[?#]/)[0]);
    } catch {
      notes.push("链接编码待核");
      continue;
    }
    const dest = posix.join(posix.dirname(path), target);
    if (!dest.startsWith(posix.dirname(path) + "/evidence/"))
      notes.push("越界引用待核");
    else if (!tree.has(dest)) notes.push("本地附件链接未匹配");
  }
  return { errors, notes };
}
function paperKeys(s) {
  return [
    ...new Set(
      [
        ...s.matchAll(
          /(?:arxiv(?:\.org\/(?:abs|pdf)\/|\s*[:：]\s*))(\d{4}\.\d{4,5})|\b(10\.\d{4,9}\/[-a-z0-9._;/]+)/gi,
        ),
      ].map((m) => (m[1] || m[2]).toLowerCase().replace(/[.;]+$/, "")),
    ),
  ];
}
export function assess(p, tree, read, batch) {
  const sha = p.headRefOid,
    legacy = p.createdAt < "2026-12-30T06:53:48Z";
  const files = p.files.filter(isPaper),
    mains = files.filter((f) => mainPath.test(f.path));
  // Registry ran pull_request builds before the workflow split in e94dfa8.
  const check =
    p.statusCheckRollup.find(
      (c) => c.name === "build" && c.workflowName === "PR Check",
    ) ??
    p.statusCheckRollup.find(
      (c) =>
        c.name === "build" &&
        c.workflowName === "Registry" &&
        p.statusCheckRollup.some(
          (d) =>
            d.name === "deploy" &&
            d.workflowName === "Registry" &&
            d.conclusion === "SKIPPED",
        ),
    );
  const r = {
    number: p.number,
    sha,
    draft: p.isDraft,
    legacy,
    errors: [],
    notes: [],
    keys: [],
    matches: [],
    batch,
    workflow: check?.workflowName,
    build: check?.conclusion || "UNKNOWN",
  };
  const done = (state) => ({ ...r, state });
  if (
    p.changedFiles !== p.files.length ||
    p.comments.length >= 100 ||
    p.reviews.length >= 100
  )
    return done("数据不全");
  if (!files.length) return done("非投稿");
  if (!p.author?.login) return done("人工分流");
  if (
    !mains.length ||
    files.length !== p.files.length ||
    files.some((f) => f.changeType !== "ADDED") ||
    p.baseRefName !== "main"
  )
    return done("人工分流");
  if (!tree) return done("数据不全");
  let text = "";
  for (const f of files) {
    const obj = tree.get(f.path);
    if (!obj) return done("数据不全");
    if (!/^100(644|755)$/.test(obj.mode)) {
      r.errors.push("非常规文件");
      continue;
    }
    if (!mainPath.test(f.path)) {
      if (!obj.size) r.notes.push("零字节附件");
      continue;
    }
    if (obj.size > 2 ** 20) return done("人工分流");
    const md = read(obj.oid);
    const { errors, notes } = inspect(md, f.path, tree, legacy);
    r.errors.push(...errors);
    r.notes.push(...notes);
    text += md + "\n";
    const src = md.split(/^## 来源定位\s*$/m)[1]?.split(/^## /m)[0] || md;
    r.keys.push(...paperKeys(src));
  }
  r.attachments = files.length - mains.length;
  const own = [
    p,
    ...p.comments.filter((c) => c.author.login === p.author.login),
  ];
  const cleaned = own.map((c) => ({
    ...c,
    body: c.body
      .replace(/<!--[\s\S]*?-->/g, "")
      .replace(/^\s*- \[ \].*$/gm, "")
      .replace(/^>.*$/gm, ""),
  }));
  const declaration = cleaned.map((c) => c.body).join("\n");
  r.binding = declaration.includes(sha)
    ? "完整 SHA"
    : shaIn(declaration, sha)
      ? "短 SHA"
      : "未匹配";
  r.model =
    /GPT[- ]?\d|Gemini\s*\d|DeepSeek(?:[- ]?[VR]\d|（DeepSeek Harness）)|Qwen[- ]?\d|未使用\s*AI/i.test(
      declaration + text,
    );
  if (!r.model) r.notes.push("模型名称待核");
  const other = p.comments.filter((c) => c.author.login !== p.author.login);
  r.hint = other.findLast((c) =>
    /本人|操作者|待确认|请.{0,25}确认|补充.{0,25}确认/.test(c.body),
  )?.url;
  r.attestation = cleaned.findLast(
    (c) =>
      shaIn(c.body, sha) &&
      /(本人|操作者|投稿人).{0,50}核对/.test(c.body) &&
      /同意公开|同意上述授权/.test(c.body),
  )?.url;
  const last = p.comments.at(-1);
  if (
    last &&
    last.author.login === p.author.login &&
    shaIn(last.body, sha) &&
    /核对范围|核对稿一致|已核对/.test(last.body)
  )
    r.followup = last.url;
  const explicit = cleaned.some(
    (c) =>
      shaIn(c.body, sha) &&
      ["正文", "附件", "互动", "分享", "利益", "MITNC", "CC BY", "脱敏"].every(
        (k) => c.body.includes(k),
      ) &&
      /(?:本人|投稿人|操作者).{0,35}已(?:亲自)?核对/.test(c.body) &&
      /同意.{0,30}授权/.test(c.body) &&
      /公开/.test(c.body),
  );
  const pending =
    /尚未提供|待.{0,14}(本人|操作者)确认|待本人核对|未完成.{0,10}确认|保持 Draft|保留 Draft|撤回授权/.test(
      declaration,
    );
  if (r.errors.length) return done("待修复");
  if (legacy && r.notes.some((n) => n.includes("旧稿")))
    return done("旧稿待适配");
  if (r.build !== "SUCCESS") return done("等待系统");
  if (
    r.followup ||
    batch?.authorReply ||
    p.reviewDecision === "CHANGES_REQUESTED" ||
    p.reviews.some((c) => c.state === "CHANGES_REQUESTED") ||
    mains.length > 1 ||
    r.notes.some((n) => !n.includes("模型"))
  )
    return done("人工分流");
  if (
    explicit &&
    !pending &&
    r.model &&
    !batch &&
    !other.some((c) => /暂缓合并|请修订|请补充|需要修改/.test(c.body))
  )
    return done("独立核查候选");
  if (
    pending ||
    batch ||
    (r.hint &&
      !explicit &&
      !r.attestation &&
      own.at(-1).createdAt <= other.at(-1).createdAt)
  )
    return done("待确认核对");
  return done("人工分流");
}
function replay(prs, dir) {
  const git = (...args) => run("git", ["-C", dir, ...args]);
  const groups = batches(prs);
  const rows = prs.map((p) => {
    let tree;
    if (
      p.files.some(isPaper) &&
      git("rev-parse", "refs/replay/" + p.number).trim() === p.headRefOid
    ) {
      tree = new Map(
        git(
          "--literal-pathspecs",
          "ls-tree",
          "-rlz",
          p.headRefOid,
          "--",
          ...p.files.filter(isPaper).map((f) => f.path),
        )
          .split("\0")
          .filter(Boolean)
          .map((line) => {
            const [mode, , oid, size] = line
              .slice(0, line.indexOf("\t"))
              .split(/ +/);
            return [
              line.slice(line.indexOf("\t") + 1),
              { mode, oid, size: Number(size) },
            ];
          }),
      );
    }
    return assess(
      p,
      tree,
      (oid) => git("cat-file", "blob", oid),
      groups.get(p.number),
    );
  });
  const index = new Map();
  function add(id, keys) {
    for (const k of keys) {
      if (!index.has(k)) index.set(k, new Set());
      index.get(k).add(id);
    }
  }
  for (const file of readdirSync("data/cases").filter((f) =>
    f.endsWith(".json"),
  ))
    for (const c of [JSON.parse(readFileSync("data/cases/" + file))].flat())
      add(c.id, paperKeys([c.doi, c.paperUrl].join(" ")));
  for (const r of rows) add("#" + r.number, r.keys);
  for (const r of rows)
    r.matches = [...new Set(r.keys.flatMap((k) => [...index.get(k)]))].filter(
      (x) => x !== "#" + r.number,
    );
  return rows;
}
export function markdown(rows) {
  const groups = Object.groupBy(rows, (r) => r.state);
  console.log("# 开放 PR 只读分流\n");
  console.log(
    "共 " +
      rows.length +
      " 条，Draft " +
      rows.filter((r) => r.draft).length +
      " 条。仅供核对。候选需人工查验，提示和标识符命中都不代表已确认或重复。\n",
  );
  for (const [state, list] of Object.entries(groups))
    console.log("- " + state + " " + list.length);
  for (const [state, list] of Object.entries(groups)) {
    console.log(
      "\n## " +
        state +
        "\n\n| PR | head | build | 投稿人声明 | 线索 |\n|---|---|---|---|---|",
    );
    for (const r of list) {
      const links = [
        ...new Set(
          [r.batch?.source, r.hint, r.attestation, r.followup].filter(Boolean),
        ),
      ]
        .filter((u) => u.startsWith("https://github.com/" + repo + "/pull/"))
        .map((u) => "[讨论](" + u + ")");
      const notes = [
        ...r.errors,
        ...r.notes,
        ...links,
        r.followup ? "优先核对最新回复" : r.attestation ? "有版本确认线索" : "",
        r.batch?.partial ? "批次已有部分确认" : r.batch ? "批次记录" : "",
        ...r.matches,
      ];
      console.log(
        "| [#" +
          r.number +
          "](https://github.com/" +
          repo +
          "/pull/" +
          r.number +
          ") " +
          (r.draft ? "D" : "") +
          " | " +
          r.sha.slice(0, 9) +
          " | " +
          r.build +
          " | " +
          (r.binding || "—") +
          " | " +
          notes.filter(Boolean).join(" · ") +
          " |",
      );
    }
  }
}
function main() {
  const offline = process.argv.includes("--offline");
  const dir = offline
    ? "outputs/triage/objects.git"
    : mkdtempSync(join(tmpdir(), "pb-replay-"));
  try {
    const prs = offline
      ? JSON.parse(readFileSync("outputs/triage/open.json"))
      : list(fields);
    if (
      prs.length >= 1000 ||
      new Set(prs.map((p) => p.number)).size !== prs.length
    )
      throw Error("列表可能不完整");
    if (!offline) {
      for (const p of prs)
        if (p.files.length !== p.changedFiles)
          p.files = gh(
            "api",
            "--paginate",
            "--slurp",
            "repos/" + repo + "/pulls/" + p.number + "/files?per_page=100",
          )
            .flat()
            .map((f) => ({
              path: f.filename,
              changeType: f.status.toUpperCase(),
            }));
      run("git", ["init", "--bare", "-q", dir]);
      const papers = prs.filter((p) => p.files.some(isPaper));
      if (papers.length)
        run(
          "git",
          [
            "-C",
            dir,
            "fetch",
            "--quiet",
            "--no-tags",
            "--depth=1",
            "https://github.com/" + repo + ".git",
            "--stdin",
          ],
          papers
            .map(
              (p) => "refs/pull/" + p.number + "/head:refs/replay/" + p.number,
            )
            .join("\n") + "\n",
        );
    }
    const rows = replay(prs, dir);
    if (!offline) {
      const end = list("number,headRefOid,updatedAt");
      for (const row of rows) {
        const current = end.find((q) => q.number === row.number);
        const initial = prs.find((p) => p.number === row.number);
        if (
          !current ||
          current.headRefOid !== row.sha ||
          current.updatedAt !== initial.updatedAt
        )
          row.state = "快照变化待重跑";
      }
      if (
        end.length >= 1000 ||
        end.some((q) => !prs.some((p) => p.number === q.number))
      )
        console.error("回放期间有新增 PR，本报告只覆盖开始时的快照");
    }
    if (process.argv.includes("--json"))
      console.log(JSON.stringify(rows, null, 2));
    else markdown(rows);
  } finally {
    if (!offline) rmSync(dir, { recursive: true, force: true });
  }
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href)
  main();
