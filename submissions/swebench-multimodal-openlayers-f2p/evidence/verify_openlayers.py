#!/usr/bin/env python3
"""Run the real SWE-bench OpenLayers parser and fail-only grader on a minimal log."""
import json
import os
import pathlib
import sys
import tempfile
import types

HERE = pathlib.Path(__file__).resolve().parent
REPO = pathlib.Path(os.environ.get("SWEBENCH_REPO", HERE / "SWE-bench")).expanduser().resolve()


def stub(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


# Import-only stubs for heavy optional dependencies; grading itself uses none of these.
stub("docker", DockerClient=object)
stub("docker.models")
stub("docker.models.containers", Container=object)
stub("docker.errors", ImageNotFound=Exception, APIError=Exception, NotFound=Exception)
stub("datasets", Dataset=object, load_dataset=lambda *a, **k: None, load_from_disk=lambda *a, **k: None)
stub("dotenv", load_dotenv=lambda *a, **k: None)
stub("tqdm", tqdm=lambda x, *a, **k: x)
modal = stub("modal")


class Any:
    def __init__(self, *a, **k):
        pass

    def __getattr__(self, name):
        return Any()

    def __call__(self, *a, **k):
        return Any()


modal.App = Any
modal.Image = Any()
modal.Sandbox = type("Sandbox", (), {})
modal.exception = types.SimpleNamespace(SandboxTimeoutError=Exception)
modal.enable_output = lambda *a, **k: None
stub("modal.container_process")
stub("modal.io_streams")
tenacity = stub("tenacity", retry=lambda *a, **k: (lambda f: f))
tenacity.stop_after_attempt = lambda *a, **k: None
tenacity.wait_exponential = lambda *a, **k: None
stub("unidiff", PatchSet=object)

sys.path.insert(0, str(REPO))
from swebench.harness.grading import get_eval_report, get_logs_eval
from swebench.types import TestSpec

instance = json.loads((HERE / "instance.json").read_text(encoding="utf-8"))
summary = json.loads((HERE / "openlayers_77_summary.json").read_text(encoding="utf-8"))

spec = TestSpec(
    instance_id=instance["instance_id"],
    image="unused-by-grading",
    eval_script_list=["true"],
    repo=instance["repo"],
    version=instance["version"],
    FAIL_TO_PASS=instance["FAIL_TO_PASS"],
    PASS_TO_PASS=instance["PASS_TO_PASS"],
    log_parser=instance["log_parser"],
    eval_type=instance["eval_type"],
    image_assets=instance["image_assets"],
)

print("instance:", instance["instance_id"])
print("FAIL_TO_PASS:", instance["FAIL_TO_PASS"])
print("PASS_TO_PASS:", instance["PASS_TO_PASS"])
print("patch files:", instance["patch_files"])
print("new tests import GeoTIFF:", "ol/source/GeoTIFF.js" in instance["new_case_imports"])
print("binary test-patch files:", instance["test_patch_binary_files"])
print("provided image assets:", instance["image_asset_paths"])
missing = sorted(set(instance["test_patch_binary_files"]) - set(instance["image_asset_paths"]))
print("binary test files with no image-asset URL:", missing)
assert "test/rendering/data/raster/sentinel-b04.tif" in missing
assert "test/rendering/data/raster/sentinel-b08.tif" in missing

base = ": '>>>>> Start Test Output'\n"
end = "\n: '>>>>> End Test Output'\n>>>>> Test Exit Code: 1\n"
logs = {
    "control_icon_opacity_fails": (
        "case ./cases/icon-opacity/main.js': mismatch 0.10\n"
        "case ./cases/cog-math/main.js': mismatch 0.12\n"
        "case ./cases/cog-stats/main.js': mismatch 0.34\n"
    ),
    "new_tests_fail_icon_passes": (
        "case ./cases/icon-opacity/main.js': ok\n"
        "case ./cases/cog-math/main.js': mismatch 0.12\n"
        "case ./cases/cog-stats/main.js': mismatch 0.34\n"
    ),
}

with tempfile.TemporaryDirectory() as tmp:
    for name, body in logs.items():
        path = pathlib.Path(tmp, name + ".log")
        path.write_text(base + body + end, encoding="utf-8")
        status_map, found = get_logs_eval(spec, str(path))
        prediction = {
            "instance_id": instance["instance_id"],
            "model_name_or_path": "minimal-reproduction",
            "model_patch": "not-applied-by-this-check",
        }
        report = get_eval_report(spec, prediction, str(path), True)[instance["instance_id"]]
        print("\n" + name)
        print("status_map:", json.dumps(status_map, sort_keys=True))
        print("found:", found, "resolved:", report["resolved"])
        print("F2P status:", report.get("tests_status", {}).get("FAIL_TO_PASS"))
        if name.startswith("control"):
            assert found and report["resolved"] is False
        else:
            assert found and report["resolved"] is True

# Use the same criterion as the audit: at least one rendering F2P case is untouched
# by the test patch, and none of the rendering F2P cases is a newly added main.js.
affected = []
for row in summary:
    new_cases = set(row["new_cases"])
    untouched = row["f2p_cases_untouched"]
    f2p_paths = []
    for test_id in row["f2p"]:
        name = test_id[:-1] if test_id.endswith("'") else test_id
        if name.startswith("./cases/"):
            f2p_paths.append("test/rendering/cases/" + name[len("./cases/"):])
    if untouched and not any(p in new_cases for p in f2p_paths):
        affected.append(row)

print(f"\nOpenLayers instances: {len(summary)}")
print(f"instances whose rendering F2P cases are all untouched by test_patch: {len(affected)}")
assert len(summary) == 77 and len(affected) == 51
print(
    "\nPASS: new GeoTIFF tests fail in the minimal log, but the real fail-only grader "
    "marks the instance resolved because the only F2P case is icon-opacity."
)
