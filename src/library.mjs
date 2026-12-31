import { identities } from "../skills/author-paper-review/scripts/identity.mjs";
import { mergeReports } from "../skills/author-paper-review/scripts/merge.mjs";

function registryKeys(paper) {
  const ids = identities(paper);
  const keys = [
    ...ids.doi.map((d) => "doi:" + d),
    ...ids.arxiv.map((a) => "arxiv:" + a),
  ];
  if (paper.url) keys.push("url:" + paper.url);
  const title = paper.title?.trim().toLowerCase();
  if (title) keys.push("title:" + title);
  return keys;
}

// Build once per registry snapshot, shared by all imports and source updates.
export function indexRegistryCases(cases) {
  const byKey = new Map();
  cases.forEach(({ doi, paperUrl, title }, i) => {
    for (const key of registryKeys({ doi, url: paperUrl, title })) {
      if (!byKey.has(key)) byKey.set(key, []);
      byKey.get(key).push(i);
    }
  });
  return { cases, byKey };
}

export function matchRegistryCases(registry, paper) {
  const { cases, byKey } = Array.isArray(registry)
    ? indexRegistryCases(registry)
    : registry;
  const matches = new Set();
  for (const key of registryKeys(paper))
    for (const i of byKey.get(key) ?? []) matches.add(i);
  // A case can match multiple keys. Preserve the original registry order.
  return [...matches].sort((a, b) => a - b).map((i) => cases[i]);
}

export function mergeLibrary(items, r) {
  // Revisit all observations so a late conflicting record can invalidate
  // a provisional match. No transient keys are required after a JSON reload.
  const rows = mergeReports([{ papers: items }, r], { library: true });
  items.length = 0;
  for (const row of rows) items.push(row);
}

export function mergeCoverage(sources, r) {
  const seen = new Set(sources.map((s) => JSON.stringify(s)));
  const add = (s) => {
    const entry = {
      from: s.from || s.source || "",
      count: s.count,
      error: s.error || "",
      ...(s.retrieved ? { retrieved: s.retrieved } : {}),
    };
    const key = JSON.stringify(entry);
    if (!seen.has(key)) {
      seen.add(key);
      sources.push(entry);
    }
  };
  const upstream =
    Array.isArray(r.sources) && r.sources.length ? r.sources : null;
  if (!upstream) {
    add({
      ...r,
      from: [r.source, r.id, r.query].filter(Boolean).join(" "),
      count: r.papers.length,
    });
    return;
  }
  const stack = upstream.slice().reverse();
  while (stack.length) {
    const s = stack.pop();
    if (!s || typeof s !== "object") continue;
    if (Array.isArray(s.upstream) && s.upstream.length) {
      for (let i = s.upstream.length - 1; i >= 0; i--)
        stack.push(s.upstream[i]);
    } else add(s);
  }
}
