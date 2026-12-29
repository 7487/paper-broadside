import { collect, crossref, paper, personName, search } from "./index.mjs";
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
async function json(url) {
  const r = await fetch(url, { signal: AbortSignal.timeout(15000) });
  if (!r.ok) throw Error("HTTP " + r.status);
  return r.json();
}
export async function candidates(q) {
  const direct = /^(?:\d+|(?:https?:\/\/(?:www\.)?orcid\.org\/)?\d{4}-)/.test(
    q.trim(),
  );
  const out = await Promise.allSettled(
    (direct ? ["orcid"] : ["orcid", "s2"]).map((k) => search(q, k)),
  );
  return {
    people: out.flatMap((r) => r.value || []),
    errors: out.flatMap((r, i) =>
      r.reason
        ? [(i ? "Semantic Scholar" : "ORCID") + " " + r.reason.message]
        : [],
    ),
  };
}
async function paged(id, source) {
  const papers = [];
  let cursor = "*",
    error = "";
  const seen = new Set();
  try {
    while (cursor) {
      if (seen.has(cursor)) throw Error("分页停滞");
      seen.add(cursor);
      const mark = encodeURIComponent(cursor);
      if (source === "OpenAlex") {
        const r = await json(
          "https://api.openalex.org/works?filter=author.orcid:" +
            id +
            "&per_page=100&cursor=" +
            mark +
            "&select=id,title,publication_year,doi",
        );
        for (const w of r.results)
          papers.push(paper(w.title, w.publication_year, w.doi, null, w.id));
        cursor = r.results.length ? r.meta.next_cursor : null;
      } else {
        const r = await json(
          "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=AUTHORID:" +
            id +
            "&format=json&pageSize=100&cursorMark=" +
            mark,
        );
        for (const w of r.resultList.result)
          papers.push(
            paper(
              w.title,
              w.pubYear,
              w.doi,
              null,
              "https://europepmc.org/article/" + w.source + "/" + w.id,
            ),
          );
        cursor = papers.length >= r.hitCount ? null : r.nextCursorMark;
      }
    }
  } catch (e) {
    error = e.message;
  }
  return { id, source, papers, error };
}
export async function gather(person, update = () => {}) {
  const id = person.id,
    oid = id.includes("-");
  if (oid && (!person.name || person.name === id)) {
    const name = await personName(id);
    if (name) person = { ...person, name };
  }
  const tasks = new Map();
  const launch = (name, fn) => {
    const task = Promise.resolve()
      .then(fn)
      .catch((e) => ({ source: name, id, papers: [], error: e.message }));
    tasks.set(name, task);
    task.then((r) => update(name, r.papers.length, r.error, r));
    return task;
  };
  launch(oid ? "ORCID" : "Semantic Scholar", () => collect(id));
  let orcid = oid ? id : null;
  if (!oid) {
    try {
      const a = await json(
        "https://api.semanticscholar.org/graph/v1/author/" +
          id +
          "?fields=externalIds",
      );
      orcid = [a.externalIds?.ORCID]
        .flat()
        .find((x) => /^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/i.test(x));
    } catch {}
  }
  if (orcid) {
    launch("Crossref", () => crossref(orcid));
    for (const k of ["OpenAlex", "Europe PMC"])
      launch(k, () => paged(orcid, k));
    if (oid)
      launch("Semantic Scholar", async () => {
        const name = person.name;
        if (!name || name === id) throw Error("缺少可核对的姓名");
        const r = await json(
          "https://api.semanticscholar.org/graph/v1/author/search?fields=name,externalIds&limit=20&query=" +
            encodeURIComponent(name),
        );
        const match = r.data.filter((a) =>
          [a.externalIds?.ORCID].flat().includes(id),
        );
        if (match.length !== 1) throw Error("无唯一 ORCID 匹配");
        await pause(1100);
        return collect(match[0].authorId);
      });
  } else
    launch("ORCID 关联来源", () => {
      throw Error("未找到已验证的 ORCID");
    });
  return Promise.all(tasks.values());
}
