import { search, collect } from "./index.mjs";
const [mode, q, source] = process.argv.slice(2);
if (!q || !["search", "list"].includes(mode))
  throw Error('search "姓名" [orcid|s2] 或 list 作者ID');
const result = mode === "search" ? await search(q, source) : await collect(q);
console.log(JSON.stringify(result, null, 2));
if (result.error) process.exitCode = 2;
