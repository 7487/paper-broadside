import {
  doiUrl,
  identities,
  normalizeDoi,
  publisherDois,
} from "../skills/author-paper-review/scripts/identity.mjs";

export function independentCount(evidence) {
  return new Set(
    evidence
      .filter((e) => e.replicated && e.position === "支持")
      .map((e) => e.group),
  ).size;
}

export function compareCases(a, b) {
  return b.updated.localeCompare(a.updated) || b.id.localeCompare(a.id);
}

export function otherCasesForPaper(cases, current) {
  const curIds = identities({ doi: current.doi, url: current.paperUrl });
  const curPubDois = publisherDois(curIds.doi, curIds.arxiv);
  const curArxiv = new Set(curIds.arxiv);
  return cases.filter((c) => {
    if (c.id === current.id) return false;
    const ids = identities({ doi: c.doi, url: c.paperUrl });
    const pubDois = publisherDois(ids.doi, ids.arxiv);
    if (curPubDois.size && pubDois.size)
      return [...curPubDois].some((d) => pubDois.has(d));
    if (curArxiv.size && ids.arxiv.length)
      return ids.arxiv.some((a) => curArxiv.has(a));
    return Boolean(current.paperUrl) && current.paperUrl === c.paperUrl;
  });
}

export function primaryPaperUrl(c) {
  return (
    c.paperUrl || (c.doi ? doiUrl(c.doi) || "https://doi.org/" + c.doi : "")
  );
}

export function paperLinks(c) {
  const links = [];
  const normDoi = c.doi ? normalizeDoi(c.doi) : undefined;
  const doiHref = c.doi
    ? doiUrl(c.doi) || "https://doi.org/" + c.doi
    : undefined;
  const sameAsDoi = Boolean(
    normDoi && c.paperUrl && normalizeDoi(c.paperUrl) === normDoi,
  );
  if (c.paperUrl && !sameAsDoi) {
    links.push({ href: c.paperUrl, label: "论文原文" });
  }
  if (doiHref) {
    links.push({ href: doiHref, label: "DOI " + c.doi });
  }
  return links;
}

export function correctionIssueUrl(repoUrl, caseId) {
  const base = repoUrl + "/issues/new?template=correction.md";
  return typeof caseId === "string" && /^PIR-\d{4}-\d{6}$/.test(caseId)
    ? base + "&title=" + encodeURIComponent("[纠错] " + caseId)
    : base;
}

export function buildCases(data, explain = () => undefined) {
  return data.cases
    .map((c) => {
      const evidence = data.evidence.filter((e) => e.caseId === c.id);
      const events = data.events
        .filter((e) => e.caseId === c.id)
        .sort((a, b) => a.date.localeCompare(b.date));
      const open = c.questions.filter((q) => !q.resolved);
      return {
        ...c,
        explanation: explain(c, evidence),
        evidence,
        events,
        open,
        independent: independentCount(evidence),
        response: evidence.some((e) => e.response) ? "有回应" : "未登记回应",
      };
    })
    .sort(compareCases);
}
