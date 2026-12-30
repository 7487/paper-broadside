#!/usr/bin/env python3
"""Run a minimal train/test split witness against the pinned PhysioWave file.

The copied upstream_epn_finetune.py is from
ForeverBlue816/PhysioWave commit 3c8711fc422e55cdc8f6ec290f1dcb02aa3974de
and remains under its upstream MIT license.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
sys.dont_write_bytecode = True
import tempfile
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "upstream_epn_finetune.py"
EXPECTED_SHA256 = "b6716c124fff6fbbc41af271e0e721b7501ca523b7deefa0e058dd83b14114a4"


def load_upstream():
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"source SHA-256 mismatch: {digest}")
    # Keep the witness runnable without installing h5py/tqdm. The exercised
    # function only needs numpy and the standard library.
    h5py = types.ModuleType("h5py")
    h5py.File = lambda *args, **kwargs: None
    tqdm = types.ModuleType("tqdm")
    tqdm_auto = types.ModuleType("tqdm.auto")
    tqdm_auto.tqdm = lambda items, **kwargs: items
    tqdm.auto = tqdm_auto
    sys.modules.update({"h5py": h5py, "tqdm": tqdm, "tqdm.auto": tqdm_auto})
    spec = importlib.util.spec_from_file_location("physiowave_epn", SOURCE)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def sample(index: int) -> dict:
    # A deterministic, valid eight-channel EMG sample. The split only depends
    # on gestureName and insertion order, so the numeric values are immaterial.
    signal = {f"ch{channel}": [float(index + channel)] * 32 for channel in range(1, 9)}
    return {"gestureName": "fist", "emg": signal}


def run_case(module, root: Path, count: int) -> tuple[int, int]:
    user_dir = root / "user001"
    user_dir.mkdir(parents=True)
    payload = {"trainingSamples": {f"sample-{i:02d}": sample(i) for i in range(count)},
               "testingSamples": {}}
    (user_dir / "user001.json").write_text(json.dumps(payload), encoding="utf-8")
    train_data: list = []
    train_labels: list = []
    test_data: list = []
    test_labels: list = []
    module.process_testing_json(str(root), 32, train_data, train_labels, test_data, test_labels)
    return len(train_data), len(test_data)


def main() -> None:
    module = load_upstream()
    with tempfile.TemporaryDirectory(prefix="physiowave-split-") as tmp:
        root = Path(tmp)
        leaked_train, leaked_test = run_case(module, root / "testingJSON", 15)
        # Normal control: the same function's documented input shape with only
        # nine samples produces all samples in train and none in test.
        control_train, control_test = run_case(module, root / "controlJSON", 9)
    result = {
        "source_sha256": EXPECTED_SHA256,
        "testing_user_15_samples": {"train_rows": leaked_train, "test_rows": leaked_test},
        "normal_control_9_samples": {"train_rows": control_train, "test_rows": control_test},
        "interpretation": "a testingJSON user contributes 10 samples to train and 5 to test",
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    assert (leaked_train, leaked_test) == (10, 5)
    assert (control_train, control_test) == (9, 0)


if __name__ == "__main__":
    main()
