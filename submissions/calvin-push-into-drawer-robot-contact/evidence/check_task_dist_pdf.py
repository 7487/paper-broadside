#!/usr/bin/env python3
"""Read exact bar percentages from CALVIN arXiv:2112.03227v4 eval_task_distribution.pdf.

Accepts the arXiv e-print tarball (--tarball) or extracted PDF (--pdf).
Pure Python stdlib only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import tarfile
import zlib

PDF_MEMBER = "figures/eval_task_distribution.pdf"
# Bar order top-to-bottom as shown in figures/eval_task_distribution.pdf
LABELS = [
    "Place in slider",
    "Open drawer",
    "Move slider right",
    "Move slider left",
    "Close drawer",
    "Stack block",
    "Place in drawer",
    "Lift blue block table",
    "Turn on lightbulb",
    "Lift red block table",
    "Turn on led",
    "Lift pink block table",
    "Turn off led",
    "Turn off lightbulb",
    "Lift red block slider",
    "Lift pink block slider",
    "Lift blue block slider",
    "Push into drawer",
    "Unstack block",
    "Push red block left",
    "Rotate blue block right",
    "Push pink block left",
    "Rotate red block right",
    "Push blue block right",
    "Rotate pink block right",
    "Push red block right",
    "Push blue block left",
    "Push pink block right",
    "Rotate blue block left",
    "Rotate red block left",
    "Rotate pink block left",
    "Lift blue block drawer",
    "Lift red block drawer",
    "Lift pink block drawer",
]


def load_pdf_bytes(tarball: str | None, pdf: str | None) -> tuple[bytes, str]:
    if pdf:
        with open(pdf, "rb") as f:
            return f.read(), pdf
    if tarball:
        with tarfile.open(tarball, "r:*") as tf:
            f = tf.extractfile(PDF_MEMBER)
            if f is None:
                raise FileNotFoundError(f"{PDF_MEMBER} not found in {tarball}")
            return f.read(), f"{tarball}:{PDF_MEMBER}"
    raise ValueError("Specify --tarball or --pdf")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tarball", default=None)
    parser.add_argument("--pdf", default=None)
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    data, source = load_pdf_bytes(args.tarball, args.pdf)
    pdf_sha256 = hashlib.sha256(data).hexdigest()

    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            dec = zlib.decompress(m.group(1)).decode("latin1", errors="replace")
        except zlib.error:
            continue
        if "1101.048077" not in dec:
            continue
        ticks = sorted(
            {
                float(a)
                for a, b, c, d in re.findall(
                    r"([\d.]+)\s+([\d.]+)\s+m\s+([\d.]+)\s+([\d.]+)\s+l", dec
                )
                if abs(float(a) - float(c)) < 0.01 and 1.0 < abs(float(d) - float(b)) < 6.0
            }
        )
        if len(ticks) != 9:
            raise RuntimeError(f"Expected 9 x-axis ticks (0..8), got {ticks}")
        x0 = ticks[0]
        step = (ticks[-1] - ticks[0]) / 8.0

        bars = re.findall(
            r"219\.325\s+([\d.]+)\s+m\s+([\d.]+)\s+\1\s+l\s+\2\s+([\d.]+)\s+l\s+219\.325\s+\3\s+l",
            dec,
        )
        bars = [
            (float(y0), float(x1))
            for y0, x1, y1 in bars
            if float(y0) > float(y1) and (float(y0) - float(y1)) < 20.0
        ]
        bars.sort(key=lambda b: -b[0])
        if len(bars) != len(LABELS):
            raise RuntimeError(f"Expected {len(LABELS)} bars, got {len(bars)}")

        entries = []
        rounded_sum = 0
        for label, (_, x1) in zip(LABELS, bars):
            pct = (x1 - x0) / step
            implied = pct * 50.0
            r_cnt = round(implied)
            rounded_sum += r_cnt
            entries.append(
                {
                    "task": label,
                    "percent": round(pct, 4),
                    "implied_count_out_of_5000": round(implied, 4),
                    "rounded_count": r_cnt,
                }
            )

        push_entry = next(e for e in entries if e["task"] == "Push into drawer")
        report = {
            "source_pdf_sha256": pdf_sha256,
            "x_ticks": ticks,
            "x_zero": x0,
            "points_per_percent": round(step, 6),
            "num_bars": len(entries),
            "sum_of_rounded_counts": rounded_sum,
            "push_into_drawer": push_entry,
        }
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if args.json_out:
            with open(args.json_out, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
                f.write("\n")
        return 0

    raise RuntimeError("Could not locate expected vector plot stream in PDF")


if __name__ == "__main__":
    raise SystemExit(main())
