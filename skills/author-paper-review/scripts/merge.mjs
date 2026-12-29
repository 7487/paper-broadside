// Preserve identifiers on the exported row, not just in the transient key map.
export function fillIdentifiers(row, paper) {
  for (const key of ["doi", "arxiv", "url"])
    if (!row[key] && paper[key]) row[key] = paper[key];
}

export function mergeReports(reports) {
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
        fillIdentifiers(row, duplicate);
        rows.delete(duplicate);
        row.versions.push(...duplicate.versions);
        row.sources.push(...duplicate.sources);
        for (const [k, v] of keys) if (v === duplicate) keys.set(k, row);
      }
      fillIdentifiers(row, p);
      row.sources = [...new Set([...row.sources, r.source])];
      row.versions.push({ ...p, source: r.source });
      row.needsIdentityCheck = row.sources.every((x) => x === "arXiv");
      rows.add(row);
      for (const k of ids) keys.set(k, row);
    }
  return [...rows];
}
