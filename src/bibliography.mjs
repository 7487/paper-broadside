import { validateProgress } from "./review-export.mjs";
import { Cite, plugins } from "@citation-js/core";
import "@citation-js/plugin-bibtex";
import "@citation-js/plugin-ris";
import { arxivVersion } from "../skills/author-paper-review/scripts/identity.mjs";

// Citation.js drops eprint when converting BibTeX entries to CSL. Match by
// position and citation key so duplicate labels cannot share an identifier.
function arxivFields(entry, key) {
  if (!entry || entry.label !== key) return {};
  const { archiveprefix, eprinttype, eprint } = entry.properties;
  const tags = [archiveprefix, eprinttype].filter(Boolean);
  if (!tags.length || !tags.every((tag) => /^arxiv$/i.test(String(tag).trim())))
    return {};
  const arxiv = arxivVersion(eprint);
  return arxiv ? { arxiv } : {};
}

export function readFile(text, name) {
  if (typeof name === "string" && name.toLowerCase().endsWith(".json")) {
    const r = JSON.parse(text);
    validateProgress(r);
    if (r && typeof r === "object" && Array.isArray(r.papers)) return r;
    throw Error("请选择本站或 Skill 导出的 JSON");
  }
  const entries =
    plugins.input.type(text) === "@biblatex/text"
      ? plugins.input.chainLink(text)
      : null;
  const data = new Cite(entries ?? text).data;
  return {
    source: name,
    papers: data.map((w, i) => ({
      title: w.title,
      doi: w.DOI,
      ...arxivFields(entries?.[i], w["citation-key"]),
      url: w.URL,
      year: w.issued?.["date-parts"]?.[0]?.[0],
      authors: w.author?.map(
        (a) => a.literal || [a.given, a.family].filter(Boolean).join(" "),
      ),
    })),
  };
}
