"""Read a public arXiv Atom search, respecting the delay between pages."""
import json
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

name = sys.argv[1].replace('"', '').strip()
if not name:
    sys.exit("Provide a name")
report = dict(source="arXiv", query=name, papers=[], error="")
offset = 0
seen = set()
try:
    while True:
        args = urllib.parse.urlencode(dict(search_query=f'au:"{name}"', start=offset, max_results=100,
                                         sortBy='submittedDate', sortOrder='descending'))
        with urllib.request.urlopen('https://export.arxiv.org/api/query?' + args, timeout=45) as response:
            root = ET.parse(response)
        total = int(root.findtext('{*}totalResults'))
        entries = root.findall('{*}entry')
        prior = len(seen)
        for e in entries:
            aid = e.findtext('{*}id').split('/abs/')[-1]
            if aid in seen:
                continue
            seen.add(aid)
            report["papers"].append(dict(title=" ".join(e.findtext('{*}title').split()),
                year=e.findtext('{*}published')[:4], arxiv=aid, doi=e.findtext('{*}doi'),
                authors=[a.findtext('{*}name') for a in e.findall('{*}author')],
                url='https://arxiv.org/abs/'+aid))
        offset += len(entries)
        if offset >= total:
            break
        if len(seen) == prior:
            raise ValueError("No pagination progress")
        time.sleep(3.2)
except Exception as exc:
    report["error"] = str(exc)
print(json.dumps(report, ensure_ascii=False))
sys.exit(2 if report["error"] else 0)
