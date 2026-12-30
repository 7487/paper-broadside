import { readers } from "../scripts/readers.mjs";
import guides from "../data/explanations.json" with { type: "json" };
import topics from "../data/archive-topics.json" with { type: "json" };
export function explain(c, evidence) {
  if (guides[c.id]) return guides[c.id];
  const lead = evidence.map((e) => readers[e.id]).find(Boolean);
  if (lead)
    return {
      headline: lead.一句话标题,
      summary: lead.一分钟读懂,
      limit: lead.证据边界,
    };
  if (!topics[c.id] || c.journal !== "PLOS ONE" || c.status !== "撤稿")
    return null;
  const batch = c.claim.includes("批次");
  const figure = c.claim.match(/^图 (\S+) 所示/);
  return {
    headline:
      topics[c.id] +
      " · " +
      (batch
        ? "期刊对这批投稿提出疑问，哪些涉及本文？"
        : figure
          ? "图 " + figure[1] + " 的结果能从原始数据中核实吗？"
          : c.claim),
    summary: evidence.map((e) => e.description).join(""),
    limit:
      "这里转述 PLOS ONE 撤稿公告，本站没有独立核查原始数据。" +
      (batch
        ? "核查单篇时还需找到针对本文的材料。"
        : "具体争议范围请对照公告和论文原文。"),
  };
}
