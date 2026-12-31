// Only the explicit local-progress action includes excluded papers.
export function reviewExport(items, sources, mode = "selected") {
  const report = { source: "Paper Broadside", sources };
  if (mode === "progress")
    return { ...report, reviewProgress: 1, papers: items };
  return { ...report, papers: items.filter((p) => p.selected) };
}

export function validateProgress(report) {
  if (report?.reviewProgress === undefined) return;
  if (
    report.reviewProgress !== 1 ||
    !Array.isArray(report.papers) ||
    !report.papers.every((p) => typeof p?.selected === "boolean")
  ) {
    throw Error("进度文件版本或勾选状态无效，请检查文件");
  }
}
