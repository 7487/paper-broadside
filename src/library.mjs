import { paper } from "../skills/author-paper-review/scripts/index.mjs";
import { fillIdentifiers } from "../skills/author-paper-review/scripts/merge.mjs";

export function mergeLibrary(items, keys, r) {
  const from = [r.source, r.id, r.query].filter(Boolean).join(" ");
  for (const w of r.papers) {
    const url =
      typeof w.url === "string" && /^https?:\/\//i.test(w.url)
        ? w.url
        : undefined;
    const aid =
      w.arxiv ||
      url
        ?.match(/arxiv\.org\/(?:abs|pdf)\/([^?#]+)/i)?.[1]
        ?.replace(/\.pdf$/, "");
    const p = paper(
      String(w.title || ""),
      w.year,
      String(w.doi || ""),
      aid,
      url,
    );
    const ids = [p.doi, aid?.replace(/v\d+$/, ""), url, p.url].filter(Boolean);
    if (!ids.length && w.title)
      ids.push(
        "title:" +
          p.title.toLowerCase() +
          "|" +
          (p.year || "") +
          "|" +
          JSON.stringify(w.authors || []),
      );
    const matches = [...new Set(ids.map((k) => keys.get(k)).filter(Boolean))];
    let row = matches.shift();
    for (const other of matches) {
      fillIdentifiers(row, other);
      row.selected = row.selected && other.selected;
      row.sources = [...new Set([...row.sources, ...other.sources])];
      row.versions.push(...other.versions);
      items.splice(items.indexOf(other), 1);
      for (const [k, v] of keys) if (v === other) keys.set(k, row);
    }
    if (!row) {
      row = {
        ...p,
        authors: w.authors,
        selected: true,
        sources: [],
        versions: [],
      };
      items.push(row);
    }
    if (!row.sources.includes(from)) row.sources.push(from);
    row.versions.push({
      from,
      doi: p.doi,
      arxiv: aid,
      url,
      title: p.title,
      versions: w.versions,
    });
    fillIdentifiers(row, { ...p, arxiv: aid });
    for (const k of ids) keys.set(k, row);
  }
}
