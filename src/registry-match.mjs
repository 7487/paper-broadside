import {
  identities,
  publisherDois,
} from "../skills/author-paper-review/scripts/identity.mjs";

// Classify the candidates already returned by matchRegistryCases. A shared
// title or URL must not obscure incompatible publication identifiers.
export function registryMatchLabel(paper, record) {
  const a = identities(paper);
  const b = identities({ doi: record.doi, url: record.paperUrl });
  const left = publisherDois(a.doi, a.arxiv);
  const right = publisherDois(b.doi, b.arxiv);
  const conflicts = [];
  if (new Set([...left, ...right]).size > 1) conflicts.push("DOI");
  if (new Set([...a.arxiv, ...b.arxiv]).size > 1) conflicts.push("arXiv");
  if (conflicts.length) return conflicts.join("、") + " 不一致，待核对";
  if (paper.identityConflicts?.length) return "书目标识有冲突，待核对";
  if (left.size && right.size) return "DOI 匹配";
  if (a.arxiv.length && b.arxiv.length) return "arXiv 匹配";
  if (paper.url && paper.url === record.paperUrl) return "链接匹配";
  return "仅标题相同，待核对";
}
