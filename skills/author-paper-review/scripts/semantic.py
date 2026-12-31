"""MIT client https://github.com/danielnsilva/semanticscholar, version 0.12.0."""
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def collect_records(papers, rows=None):
    if rows is None:
        rows = []
    seen = set()
    for p in papers:
        ids = p.externalIds or {}
        paper_id = getattr(p, "paperId", None)
        if isinstance(paper_id, str) and paper_id:
            key = paper_id.lower()
            if key in seen:
                continue
            seen.add(key)
        rows.append(
            dict(
                title=p.title,
                year=p.year,
                doi=ids.get("DOI"),
                arxiv=ids.get("ArXiv"),
                url=p.url,
            )
        )
    return rows


def main(argv):
    if len(argv) < 2 or not argv[1].strip():
        sys.exit("Provide a name or author ID")
    from semanticscholar import SemanticScholar

    client = SemanticScholar(
        api_key=os.getenv("S2_API_KEY"), retry=False, timeout=25
    )
    query = argv[1].strip()
    if not query.isdigit():
        try:
            results = client.search_author(
                query, fields=["name", "affiliations", "paperCount"], limit=20
            )
        except Exception as exc:
            sys.exit(
                type(exc).__name__ + "：查询失败，请检查接口额度或切换来源"
            )
        print(
            json.dumps([a.raw_data for a in results.items], ensure_ascii=False)
        )
    else:
        report = dict(id=query, source="Semantic Scholar", papers=[], error="")
        try:
            collect_records(
                client.get_author_papers(
                    query, fields=["title", "year", "externalIds", "url"]
                ),
                report["papers"],
            )
        except Exception as exc:
            report["error"] = (
                type(exc).__name__ + "：未完整取得列表，请检查额度或连接"
            )
        print(json.dumps(report, ensure_ascii=False))
        sys.exit(2 if report["error"] else 0)


if __name__ == "__main__":
    main(sys.argv)
