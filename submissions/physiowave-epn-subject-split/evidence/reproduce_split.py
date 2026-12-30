#!/usr/bin/env python3
"""Minimal split witness for PhysioWave EMG/epn_finetune.py (commit 3c8711f).

Original code offered under the repository's MITNC-1.0 (No Claude) license.
No third-party upstream file is bundled. By default this script replays the
exact gesture_map, label == 6 skip, and i < 10 train/test split from
ForeverBlue816/PhysioWave@3c8711fc422e55cdc8f6ec290f1dcb02aa3974de
(EMG/epn_finetune.py lines 12-20 and 122-159).

Pass --upstream /path/to/EMG/epn_finetune.py to verify its SHA-256 against the
pinned upstream file and execute the upstream process_testing_json directly.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import tempfile
import types
from pathlib import Path

sys.dont_write_bytecode = True

UPSTREAM_URL = (
    "https://github.com/ForeverBlue816/PhysioWave/blob/"
    "3c8711fc422e55cdc8f6ec290f1dcb02aa3974de/EMG/epn_finetune.py"
)
UPSTREAM_SHA256 = "48c08b6ea7d10ce5557bf0c072f9b86601e6f4f21b8388556d82c807857f7bb0"

GESTURE_MAP = {
    "noGesture": 0,
    "waveIn": 1,
    "waveOut": 2,
    "pinch": 3,
    "open": 4,
    "fist": 5,
    "notProvided": 6,  # Invalid gesture -> skipped by `if label == 6: continue`
}


def make_user_payload(gesture_name: str, count: int) -> dict:
    emg = {f"ch{c}": [1.0, 2.0, 3.0, 4.0] for c in range(8)}
    return {
        "trainingSamples": {
            f"idx_{idx}": {"gestureName": gesture_name, "emg": emg}
            for idx in range(count)
        }
    }


def replay_process_testing_json(user_data: dict) -> tuple[int, int]:
    """Exact stdlib replay of EMG/epn_finetune.py lines 141-159."""
    gesture_map_data = {gesture: [] for gesture in GESTURE_MAP}
    for sample in user_data.get("trainingSamples", {}).values():
        gesture_name = sample.get("gestureName", "notProvided")
        if gesture_name in gesture_map_data:
            gesture_map_data[gesture_name].append(sample)

    train_rows = 0
    test_rows = 0
    for samples in gesture_map_data.values():
        for i, sample in enumerate(samples):
            label = GESTURE_MAP.get(sample.get("gestureName", "notProvided"), 6)
            if label == 6:
                continue
            if i < 10:
                train_rows += 1
            else:
                test_rows += 1
    return train_rows, test_rows


def load_upstream_module(upstream_path: Path):
    digest = hashlib.sha256(upstream_path.read_bytes()).hexdigest()
    if digest != UPSTREAM_SHA256:
        raise SystemExit(
            f"upstream SHA-256 mismatch: got {digest}, expected {UPSTREAM_SHA256}"
        )
    h5py = types.ModuleType("h5py")
    h5py.File = lambda *args, **kwargs: None
    tqdm = types.ModuleType("tqdm")
    tqdm_auto = types.ModuleType("tqdm.auto")
    tqdm_auto.tqdm = lambda items, **kwargs: items
    tqdm.auto = tqdm_auto
    sys.modules.update({"h5py": h5py, "tqdm": tqdm, "tqdm.auto": tqdm_auto})

    spec = importlib.util.spec_from_file_location("epn_finetune_pinned", upstream_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def run_upstream_case(module, folder: Path, gesture_name: str, count: int) -> tuple[int, int]:
    user_dir = folder / "user001"
    user_dir.mkdir(parents=True, exist_ok=True)
    (user_dir / "user001.json").write_text(
        json.dumps(make_user_payload(gesture_name, count)), encoding="utf-8"
    )
    train_data, train_labels, test_data, test_labels = [], [], [], []
    module.process_testing_json(
        str(folder), 16, train_data, train_labels, test_data, test_labels
    )
    return len(train_data), len(test_data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--upstream",
        type=Path,
        default=None,
        help="Optional local path to pinned EMG/epn_finetune.py to execute directly.",
    )
    args = parser.parse_args()

    if args.upstream is not None:
        module = load_upstream_module(args.upstream)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            valid_15 = run_upstream_case(module, root / "valid15", "fist", 15)
            valid_9 = run_upstream_case(module, root / "valid9", "fist", 9)
            invalid_15 = run_upstream_case(module, root / "invalid15", "notProvided", 15)
        mode = "direct upstream execution with SHA-256 verification"
    else:
        valid_15 = replay_process_testing_json(make_user_payload("fist", 15))
        valid_9 = replay_process_testing_json(make_user_payload("fist", 9))
        invalid_15 = replay_process_testing_json(make_user_payload("notProvided", 15))
        mode = "stdlib path replay matching pinned upstream commit"

    result = {
        "upstream_url": UPSTREAM_URL,
        "upstream_sha256": UPSTREAM_SHA256,
        "mode": mode,
        "testing_user_15_valid_fist": {
            "gesture": "fist",
            "label": 5,
            "train_rows": valid_15[0],
            "test_rows": valid_15[1],
        },
        "normal_control_9_valid_fist": {
            "gesture": "fist",
            "label": 5,
            "train_rows": valid_9[0],
            "test_rows": valid_9[1],
        },
        "skipped_invalid_15_notProvided": {
            "gesture": "notProvided",
            "label": 6,
            "train_rows": invalid_15[0],
            "test_rows": invalid_15[1],
        },
        "interpretation": (
            "For valid gestures (label != 6), a testingJSON user with 15 samples "
            "contributes 10 rows to train and 5 rows to test; invalid label == 6 "
            "(notProvided) samples are skipped completely (0 train, 0 test)."
        ),
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    assert valid_15 == (10, 5)
    assert valid_9 == (9, 0)
    assert invalid_15 == (0, 0)


if __name__ == "__main__":
    main()
