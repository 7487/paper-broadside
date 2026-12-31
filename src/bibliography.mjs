import { Cite } from "@citation-js/core";
import "@citation-js/plugin-bibtex";
import "@citation-js/plugin-ris";
export function readFile(text, name) {
  if (typeof name === "string" && name.toLowerCase().endsWith(".json")) {
    const r = JSON.parse(text);
    if (r && typeof r === "object" && Array.isArray(r.papers)) return r;
    throw Error("请选择本站或 Skill 导出的 JSON");
  }
  const data = new Cite(text).data;
  return {
    source: name,
    papers: data.map((w) => ({
      title: w.title,
      doi: w.DOI,
      url: w.URL,
      year: w.issued?.["date-parts"]?.[0]?.[0],
      authors: w.author?.map(
        (a) => a.literal || [a.given, a.family].filter(Boolean).join(" "),
      ),
    })),
  };
}
