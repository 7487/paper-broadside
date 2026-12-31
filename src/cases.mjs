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

export function paperIdentity(c) {
  const ids = identities({ doi: c.doi, url: c.paperUrl });
  const pubDois = publisherDois(ids.doi, ids.arxiv);
  return {
    conflicted: pubDois.size > 1 || ids.arxiv.length > 1,
    pubDoi: pubDois.size === 1 ? [...pubDois][0] : undefined,
    arxiv: ids.arxiv.length === 1 ? ids.arxiv[0] : undefined,
  };
}

export function otherCasesForPaper(cases, current) {
  const cur = paperIdentity(current);
  if (cur.conflicted) return [];
  return cases.filter((c) => {
    if (c.id === current.id) return false;
    const other = paperIdentity(c);
    if (other.conflicted) return false;
    if (cur.pubDoi && other.pubDoi) {
      if (cur.pubDoi !== other.pubDoi) return false;
      if (cur.arxiv && other.arxiv && cur.arxiv !== other.arxiv) return false;
      return true;
    }
    if (cur.arxiv && other.arxiv) return cur.arxiv === other.arxiv;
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
