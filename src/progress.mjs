import { compareCases } from "./cases.mjs";

export const filters = [
  ["open", "有开放问题"],
  ["response", "有作者回应"],
  ["counter", "有反证"],
  ["publication", "有出版事件"],
  ["followup", "有后续记录"],
];

function newest(a, b) {
  return b.date.localeCompare(a.date) || b.id.localeCompare(a.id);
}

// Keep dated source events separate from the case's registry update date.
export function progressRows(cases) {
  return [...cases].sort(compareCases).map((c) => {
    const events = [...c.events].sort(newest);
    const replies = c.evidence
      .filter((e) => e.response || e.position === "反证")
      .sort(newest);
    const flags = {
      open: c.open.length > 0,
      response: replies.some((e) => e.response),
      counter: replies.some((e) => e.position === "反证"),
      publication: events.some((e) => e.status),
      followup: events.length > 1,
    };
    return {
      c,
      events,
      replies,
      flags: Object.keys(flags).filter((k) => flags[k]),
    };
  });
}

export function progressLabel(entry) {
  const tags = [
    entry.response && "作者回应",
    entry.position === "反证" && "反证",
  ];
  return tags.filter(Boolean).join(" · ") || entry.status || "登记事件";
}

// XML 1.0 Char. Unicode mode matches lone surrogates but preserves valid pairs.
const xml = (value) =>
  value
    .replace(
      /[^\t\n\r\x20-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/gu,
      "\ufffd",
    )
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");

export function progressFeed(rows, root) {
  const entries = rows
    .flatMap(({ c, events, replies }) =>
      [...events, ...replies].map((entry) => ({ c, entry })),
    )
    .sort((a, b) => newest(a.entry, b.entry))
    .slice(0, 50);
  const items = entries.map(({ c, entry }) => {
    const url = new URL("cases/" + c.id + "/#" + entry.id, root).href;
    const label = progressLabel(entry);
    const title =
      label + " · " + c.id + " · " + (c.explanation?.headline ?? c.claim);
    return (
      "<item><title>" +
      xml(title) +
      "</title><link>" +
      xml(url) +
      "</link><guid>" +
      xml(url) +
      "</guid><description>" +
      xml(entry.description) +
      "</description><pubDate>" +
      new Date(entry.date + "T00:00:00Z").toUTCString() +
      "</pubDate></item>"
    );
  });
  return (
    '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>岸舰导弹 · 核查进展</title><link>' +
    xml(new URL("progress/", root).href) +
    "</link><description>按材料日期列出最近 50 条登记事件、回应和反证。登记不等于认定学术不端。</description>" +
    items.join("") +
    "</channel></rss>"
  );
}
