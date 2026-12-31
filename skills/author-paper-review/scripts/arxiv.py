"""Read a public arXiv Atom search, respecting the delay between pages."""
import json
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

USER_AGENT = (
    "paper-broadside-author-review/1.0 "
    "(+https://github.com/stlin256/paper-broadside)"
)


def parse_feed(source):
    root = ET.parse(source)
    entries = root.findall("{*}entry")
    total_text = root.findtext("{*}totalResults")
    for e in entries:
        entry_id = (e.findtext("{*}id") or "").strip()
        title = " ".join((e.findtext("{*}title") or "").split())
        if "/api/errors" in entry_id or (
            title.lower() == "error" and not e.findtext("{*}published")
        ):
            summary = " ".join((e.findtext("{*}summary") or "").split())
            raise ValueError(summary or "arXiv API returned an error")
    if total_text is None:
        raise ValueError("Missing totalResults in arXiv feed")
    total = int(total_text)
    papers = []
    for e in entries:
        entry_id = (e.findtext("{*}id") or "").strip()
        if "/abs/" not in entry_id:
            continue
        aid = entry_id.split("/abs/")[-1].strip()
        if not aid:
            continue
        published = (e.findtext("{*}published") or "").strip()
        title = " ".join((e.findtext("{*}title") or "").split())
        authors = [
            a.findtext("{*}name")
            for a in e.findall("{*}author")
            if a.findtext("{*}name")
        ]
        papers.append(
            dict(
                title=title or "未提供标题",
                year=published[:4] if len(published) >= 4 else None,
                arxiv=aid,
                doi=e.findtext("{*}doi"),
                authors=authors,
                url="https://arxiv.org/abs/" + aid,
            )
        )
    return total, len(entries), papers


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) < 2:
        sys.exit("Provide a name")
    name = argv[1].replace('"', "").strip()
    if not name:
        sys.exit("Provide a name")
    report = dict(source="arXiv", query=name, papers=[], error="")
    offset = 0
    seen = set()
    try:
        while True:
            args = urllib.parse.urlencode(
                dict(
                    search_query=f'au:"{name}"',
                    start=offset,
                    max_results=100,
                    sortBy="submittedDate",
                    sortOrder="descending",
                )
            )
            req = urllib.request.Request(
                "https://export.arxiv.org/api/query?" + args,
                headers={"User-Agent": USER_AGENT},
            )
            with urllib.request.urlopen(req, timeout=45) as response:
                total, entry_count, page_papers = parse_feed(response)
            prior = len(seen)
            for item in page_papers:
                if item["arxiv"] in seen:
                    continue
                seen.add(item["arxiv"])
                report["papers"].append(item)
            offset += entry_count
            if offset >= total:
                break
            if len(seen) == prior:
                raise ValueError("No pagination progress")
            time.sleep(3.2)
    except Exception as exc:
        report["error"] = str(exc)
    print(json.dumps(report, ensure_ascii=False))
    sys.exit(2 if report["error"] else 0)


if __name__ == "__main__":
    main(sys.argv)
