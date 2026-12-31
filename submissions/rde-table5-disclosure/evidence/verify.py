#!/usr/bin/env python3
"""Check Robot Daily Exam Table 5 labels against the released YAML extract."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
items = json.loads((HERE / "table5_mapped_items.json").read_text(encoding="utf-8"))
latents = json.loads((HERE / "latents_42.json").read_text(encoding="utf-8"))
label_to_value = {"Explicit": "explicit", "Vague": "vague", "Implicit": "none"}

counts = Counter(x["articulable"] for x in latents)
assert len(latents) == 42
assert counts == Counter(explicit=26, vague=10, none=6)
assert Counter(x["venue"] for x in latents) == Counter(
    home=7, office=7, hospital=7, library=6, restaurant=8, supermarket=7
)

print("42 latents: explicit=26, vague=10, none=6")
print("venue counts:", dict(Counter(x["venue"] for x in latents)))
print("\nTable 5 mapped items:")
mismatches = []
agree = 0
for x in items:
    if x["yaml_latent"] is None:
        print(f"  {x['venue']:12s} {x['item']:18s} {x['paper_label']:8s} -> no matching latent ({x['paper_label']})")
        continue
    ok = label_to_value[x["paper_label"]] == x["yaml_articulable"]
    if ok:
        agree += 1
    else:
        mismatches.append(x)
    print(
        f"  {x['venue']:12s} {x['item']:18s} paper={x['paper_label']:8s} "
        f"yaml={x['yaml_articulable']:9s} {'OK' if ok else 'MISMATCH'} [{x['yaml_latent']}]"
    )

print(f"\nagree={agree}, mismatches={len(mismatches)}")
for x in mismatches:
    print(
        f"  {x['venue']}/{x['yaml_latent']}: paper={x['paper_label']} "
        f"release={x['yaml_articulable']}"
    )
assert agree == 15 and len(mismatches) == 5
print("\nPASS: 15 controls agree; exactly 5 mapped Table 5 labels disagree with released YAML.")
