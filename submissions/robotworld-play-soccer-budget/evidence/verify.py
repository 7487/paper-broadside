#!/usr/bin/env python3
"""Compare the RobotWorld play-soccer budget in the paper, site snapshot, and package."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
paper = json.loads((HERE / "paper_table11_limits.json").read_text(encoding="utf-8"))
runs = json.loads((HERE / "site_play_soccer_runs.json").read_text(encoding="utf-8"))
pkg = json.loads((HERE / "current_package.json").read_text(encoding="utf-8"))
packages = json.loads((HERE / "package_horizons_84.json").read_text(encoding="utf-8"))

assert len(paper) == 84
soccer = next(row for row in paper if row["task"] == "play-soccer")
print(f"paper Table 11: {len(paper)} tasks; play-soccer id={soccer['id']} limit={soccer['limit']}")
assert soccer["id"] == "46" and soccer["limit"] == 300

norm = lambda value: re.sub(r"[^a-z0-9]", "", str(value).lower())
lookup = {}
for package in packages:
    lookup[norm(package["dir"])] = package
    lookup[norm(package["task"])] = package
misses = []
for row in paper:
    package = lookup.get(norm(row["task"]))
    if package is None or package["horizon"] != row["limit"]:
        misses.append((row["task"], row["limit"], None if package is None else package["horizon"]))
print(f"paper rows vs package horizons: {len(paper)} compared; mismatches={misses}")
assert len(packages) == 84 and len(misses) == 1
assert misses[0] == ("play-soccer", 300, 1000)

print(f"retained site records: {len(runs)}")
for run in runs:
    print(f"  {run['model']:6s} limit={run['limit']} steps={run['steps']} stop={run['stop']!r} score={run['score']}")
assert len(runs) == 5
assert all(r["limit"] == 300 and r["steps"] == 300 for r in runs)

print(
    f"current package: horizon={pkg['horizon']} native_steps={pkg['native_steps']} "
    f"tests horizon={pkg['tests_task_horizon']}"
)
print(f"scoring doc: step_limit={pkg['scoring_doc_step_limit']}")
print(f"override reason: {pkg['budget_override_reason']}")
print(f"validation evidence: {pkg['validation_evidence']}")
print(f"instruction: {pkg['instruction_budget_line']}")
print(f"simulator: --sim-time {pkg['docker_compose_sim_time_s']} s at 50 Hz = "
      f"{int(pkg['docker_compose_sim_time_s'] * 50)} steps")

assert pkg["horizon"] == 1000 and pkg["tests_task_horizon"] == 1000
assert pkg["scoring_doc_step_limit"] == 300
assert pkg["native_steps"] == 300
assert pkg["docker_compose_sim_time_s"] * 50 == pkg["horizon"]
assert pkg["horizon"] != soccer["limit"]
print("\nPASS: paper/site use 300; current Harbor package configures and announces 1000.")
