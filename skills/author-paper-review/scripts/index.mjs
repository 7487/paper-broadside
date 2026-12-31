import {
  arxivFromDoi,
  arxivVersion,
  doiUrl,
  normalizeDoi,
  safeUrl,
} from "./identity.mjs";

const orcid = "https://pub.orcid.org/v3.0/",
  s2 = "https://api.semanticscholar.org/graph/v1/author/";
const isNode = typeof window === "undefined" && typeof process !== "undefined";

export function requestHeaders(url, extra = {}) {
  const headers = { ...extra };
  if (isNode) {
    headers["User-Agent"] =
      "paper-broadside-author-review/1.0 (+https://github.com/stlin256/paper-broadside)";
    if (
      url.startsWith("https://api.semanticscholar.org/") &&
      process.env?.S2_API_KEY
    ) {
      headers["x-api-key"] = process.env.S2_API_KEY;
    }
  }
  return headers;
}

async function get(url) {
  const r = await fetch(url, {
    headers: requestHeaders(url, { Accept: "application/json" }),
    signal: AbortSignal.timeout(30000),
  });
  if (!r.ok)
    throw Error(
      r.status === 429
        ? "来源限流，请稍后再试或切换来源"
        : "请求失败 " + r.status,
    );
  return r.json();
}
const oid = /^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/i;
const s2AuthorUrl =
  /^https?:\/\/(?:www\.)?semanticscholar\.org\/author\/(?:[^/?#]+\/)?(\d+)\/?(?:[?#].*)?$/i;

export function parseAuthorId(value) {
  if (typeof value !== "string") return null;
  const trimmed = value.trim();
  const s2Match = trimmed.match(s2AuthorUrl);
  if (s2Match) return { kind: "s2", id: s2Match[1] };
  if (/^\d+$/.test(trimmed)) return { kind: "s2", id: trimmed };
  const cleaned = trimmed
    .replace(/^https?:\/\/(?:www\.)?orcid\.org\//i, "")
    .replace(/[?#].*$/, "")
    .replace(/\/+$/, "");
  if (oid.test(cleaned)) return { kind: "orcid", id: cleaned.toUpperCase() };
  return null;
}

export async function personName(id) {
  try {
    const r = await get(orcid + id + "/person");
    const n = r.name;
    return (
      n?.["credit-name"]?.value ||
      [n?.["given-names"]?.value, n?.["family-name"]?.value]
        .filter(Boolean)
        .join(" ")
    );
  } catch {
    return "";
  }
}
export async function search(q, source = "orcid") {
  const direct = parseAuthorId(q);
  if (direct?.kind === "orcid") {
    return [
      { id: direct.id, name: (await personName(direct.id)) || direct.id },
    ];
  }
  if (direct?.kind === "s2") {
    return [{ id: direct.id, name: direct.id }];
  }
  q = q.trim();
  if (!q) throw Error("请输入姓名或作者 ID");
  if (source === "s2") {
    const r = await get(
      s2 +
        "search?fields=name,affiliations,paperCount&limit=20&query=" +
        encodeURIComponent(q),
    );
    return (r.data ?? []).map((a) => ({
      name: a.name,
      id: a.authorId,
      info: [...(a.affiliations || []), a.paperCount + " 篇"].join(" · "),
    }));
  }
  const r = await get(
    orcid +
      "expanded-search/?rows=20&q=" +
      encodeURIComponent('"' + q.replace(/["\\]/g, "") + '"'),
  );
  return (r["expanded-result"] || []).map((a) => ({
    id: a["orcid-id"],
    name:
      a["credit-name"] ||
      [a["given-names"], a["family-names"]].filter(Boolean).join(" ") ||
      a["orcid-id"],
    info: (a["institution-name"] || []).slice(0, 3).join(" · "),
  }));
}
export function paper(title, year, doi, arxiv, fallback) {
  doi = normalizeDoi(doi) || normalizeDoi(fallback);
  arxiv = arxivVersion(arxiv) || arxivVersion(fallback) || arxivFromDoi(doi);
  return {
    title: title || "未提供标题",
    year,
    doi,
    arxiv,
    url:
      safeUrl(fallback) ||
      doiUrl(doi) ||
      (arxiv ? "https://arxiv.org/abs/" + arxiv : undefined),
  };
}
export async function collect(id, progress = () => {}) {
  const rows = [];
  const add = (p) => rows.push(p);
  let error = "";
  if (oid.test(id)) {
    const normId = id.toUpperCase();
    const r = await get(orcid + normId + "/works");
    for (const g of r.group || []) {
      const summaries = g["work-summary"] || [];
      const w = summaries[0];
      if (!w) continue;
      const ids = [
        ...(g["external-ids"]?.["external-id"] ?? []),
        ...summaries.flatMap((s) => s["external-ids"]?.["external-id"] ?? []),
      ];
      const findId = (k, normalize) => {
        for (const x of ids) {
          if (
            String(x["external-id-type"] || "").toLowerCase() !== k ||
            x["external-id-relationship"] === "part-of"
          )
            continue;
          const v = normalize(x["external-id-value"]);
          if (v) return v;
        }
      };
      const title = summaries.find((s) => s.title?.title?.value)?.title?.title
        ?.value;
      const year = summaries.find((s) => s["publication-date"]?.year?.value)?.[
        "publication-date"
      ]?.year?.value;
      add(
        paper(
          title,
          year,
          findId("doi", normalizeDoi),
          findId("arxiv", arxivVersion),
          "https://orcid.org/" + normId + "/work/" + w["put-code"],
        ),
      );
    }
  } else if (/^\d+$/.test(id)) {
    let offset = 0;
    do {
      try {
        const r = await get(
          s2 +
            id +
            "/papers?fields=title,year,externalIds,url&limit=100&offset=" +
            offset,
        );
        for (const w of r.data || [])
          add(
            paper(
              w.title,
              w.year,
              w.externalIds?.DOI,
              w.externalIds?.ArXiv,
              safeUrl(w.url) ||
                (w.paperId
                  ? "https://www.semanticscholar.org/paper/" + w.paperId
                  : undefined),
            ),
          );
        progress(rows.length);
        if (r.next == null) break;
        if (r.next <= offset) throw Error("分页未推进");
        offset = r.next;
        await new Promise((resolve) => setTimeout(resolve, 1100));
      } catch (e) {
        if (!rows.length) throw e;
        error = e.message;
        break;
      }
    } while (true);
  } else throw Error("无效的作者编号");
  return {
    id: oid.test(id) ? id.toUpperCase() : id,
    source: oid.test(id) ? "ORCID" : "Semantic Scholar",
    retrieved: new Date().toISOString(),
    error,
    papers: rows.sort((a, b) => (b.year || 0) - (a.year || 0)),
  };
}
export async function crossref(id, progress = () => {}) {
  if (!oid.test(id)) throw Error("请提供 ORCID");
  const normId = id.toUpperCase();
  const papers = [];
  const seen = new Set();
  let cursor = "*",
    error = "";
  try {
    while (cursor) {
      if (seen.has(cursor)) throw Error("分页停滞");
      seen.add(cursor);
      const query = new URLSearchParams({
        filter: "orcid:" + normId,
        rows: "200",
        cursor,
        select: "DOI,title,published",
      });
      const { message: m } = await get(
        "https://api.crossref.org/works?" + query,
      );
      const items = m?.items || [];
      for (const w of items)
        papers.push(
          paper(w.title?.[0], w.published?.["date-parts"]?.[0]?.[0], w.DOI),
        );
      progress(papers.length);
      if (
        items.length < 200 ||
        (typeof m?.["total-results"] === "number" &&
          papers.length >= m["total-results"])
      )
        break;
      cursor = m?.["next-cursor"];
      if (!cursor) throw Error("缺少下一页游标");
    }
  } catch (e) {
    if (!papers.length) throw e;
    error = e.message;
  }
  return { source: "Crossref", id: normId, error, papers };
}
