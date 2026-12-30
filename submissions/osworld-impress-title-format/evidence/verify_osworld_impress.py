#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent re-check of OSWorld task b8adbc24 (LibreOffice Impress).

Original work for this submission, released under MITNC-1.0 (No Claude).
No third-party source code is copied into this file or the submission
attachments: the evaluator, its helper and the task configuration are read at
run time from a git clone of xlang-ai/OSWorld with ``git show`` at a pinned
commit, never from the possibly modified working tree.

What it shows
-------------
The task instruction requires the slide-2 title to have the same color,
position and font size as the previous title.  The task's own evaluator
options set examine_shape=False and examine_font_size=False (among others), so
the real ``compare_pptx_files`` ignores those properties.  This script builds
synthetic, deterministic PPTX files in a temporary directory and calls the
real evaluator from the pinned commit:

  * gold  : slide-2 title "Online Shopping", 44 pt Arial, red, top = 1.0 in,
            geometry identical to the slide-1 title;
  * wrong : same text and color, but 18 pt Calibri, top = 5.5 in.

Expected result: wrong vs gold scores 1 under the task's own options and 0
under default options.  Two control variants (wrong text / wrong color) still
score 0 under the task options.

Requires Python 3.9+ with python-pptx, lxml and Pillow, and a git clone that
contains the pinned commit.

Usage
-----
    python verify_osworld_impress.py --repo /path/to/OSWorld \
        --output verify_output.txt

The default --repo is auto-detected from this file's location in the draft
workspace.  --commit defaults to the pinned commit used by the submission.
Temporary PPTX files are created under the current directory (override with
--tmp-dir) so the script also works where the system temp directory is not
writable.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import logging
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType

PINNED_COMMIT = "d8fa07996d58e6d0b88932502716d91b6feb3f6a"
TASK_PATH = (
    "evaluation_examples/examples/libreoffice_impress/"
    "b8adbc24-cef2-4b15-99d5-ecbe7ff445eb.json"
)
SLIDES_PATH = "desktop_env/evaluators/metrics/slides.py"
COLOR_UTILS_PATH = "desktop_env/evaluators/color_utils.py"

# SHA-256 of the exact blobs at PINNED_COMMIT (computed with git show).
PINNED_SHA256 = {
    TASK_PATH: "a93c3b7cdea2f5aec211d0ed3b983e9437d8b9b28c806a2339883aed4a3702f3",
    SLIDES_PATH: "b7f4f1cb358b83f2092451749ebaec1a3af894d61e3f66c6120dbcd833c2c296",
    COLOR_UTILS_PATH: "568f5b7ce35b6175a11d90b18a09bbcda23841bba962d38716f2222e52b54fcf",
}


def run_git(repo: Path, *args: str) -> bytes:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "git %s failed (%d): %s"
            % (" ".join(args), proc.returncode, proc.stderr.decode("utf-8", "replace").strip())
        )
    return proc.stdout


def git_show(repo: Path, commit: str, path: str) -> bytes:
    return run_git(repo, "show", "%s:%s" % (commit, path))


def find_line(text: str, needle: str) -> int:
    for number, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return number
    raise AssertionError("text not found in committed source: %r" % needle)


def load_slides_from_git(repo: Path, commit: str, slides_src: bytes, color_src: bytes) -> ModuleType:
    """Execute the committed slides.py without reading the working tree.

    slides.py imports one sibling helper.  Lightweight package/module stubs are
    created in memory so the repository's package __init__ files (which pull
    optional dependencies) are never imported or read from disk.
    """
    import importlib.util

    package = ModuleType("desktop_env")
    package.__path__ = []  # type: ignore[attr-defined]
    evaluators = ModuleType("desktop_env.evaluators")
    evaluators.__path__ = []  # type: ignore[attr-defined]
    color_utils = ModuleType("desktop_env.evaluators.color_utils")
    color_utils.__file__ = "<git blob %s:%s>" % (commit, COLOR_UTILS_PATH)
    exec(compile(color_src, color_utils.__file__, "exec"), color_utils.__dict__)
    sys.modules.setdefault("desktop_env", package)
    sys.modules["desktop_env.evaluators"] = evaluators
    sys.modules["desktop_env.evaluators.color_utils"] = color_utils

    name = "osworld_slides_under_test"
    module = ModuleType(name)
    module.__file__ = "<git blob %s:%s>" % (commit, SLIDES_PATH)
    spec = importlib.util.spec_from_loader(name, loader=None)
    module.__spec__ = spec
    sys.modules[name] = module
    exec(compile(slides_src, module.__file__, "exec"), module.__dict__)
    return module


def add_title_slide(prs, text, *, top_in, size_pt, font_name, color):
    from pptx.dml.color import RGBColor  # noqa: F401  (type/format clarity)
    from pptx.util import Inches, Pt

    slide = prs.slides.add_slide(prs.slide_layouts[5])  # Title Only
    title = slide.shapes.title
    # Both slides get exactly the same geometry here.  Only build_deck()'s
    # slide-2 overrides below can move or resize the second title.
    title.left = Inches(1.0)
    title.top = Inches(top_in)
    title.width = Inches(8.0)
    title.height = Inches(1.2)
    title.text = text
    run = title.text_frame.paragraphs[0].runs[0]
    run.font.size = Pt(size_pt)
    run.font.name = font_name
    run.font.bold = False
    run.font.italic = False
    run.font.underline = False
    run.font.color.rgb = color
    return slide


def build_deck(
    path: Path,
    *,
    title2_text="Online Shopping",
    title2_top=1.0,
    title2_size=44,
    title2_font="Arial",
    title2_color=(0xC0, 0x00, 0x00),
):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches

    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)
    red = RGBColor(0xC0, 0x00, 0x00)
    add_title_slide(prs, "Previous Title", top_in=1.0, size_pt=44, font_name="Arial", color=red)
    add_title_slide(
        prs,
        title2_text,
        top_in=title2_top,
        size_pt=title2_size,
        font_name=title2_font,
        color=RGBColor(*title2_color),
    )
    prs.save(str(path))


def title_metrics(path: Path, slide_index: int) -> dict:
    from pptx import Presentation

    prs = Presentation(str(path))
    title = prs.slides[slide_index].shapes.title
    run = title.text_frame.paragraphs[0].runs[0]
    return {
        "text": title.text,
        "left": int(title.left),
        "top": int(title.top),
        "width": int(title.width),
        "height": int(title.height),
        "size_emu": int(run.font.size),
        "size_pt": float(run.font.size.pt),
        "font": run.font.name,
        "color": str(run.font.color.rgb),
        "bold": run.font.bold,
        "italic": run.font.italic,
        "underline": run.font.underline,
    }


def describe(label: str, m: dict) -> str:
    return (
        "%-22s text=%r left=%.2fin top=%.2fin w=%.2fin h=%.2fin "
        "size=%.1fpt font=%s color=#%s bold=%s italic=%s underline=%s"
        % (
            label,
            m["text"],
            m["left"] / 914400,
            m["top"] / 914400,
            m["width"] / 914400,
            m["height"] / 914400,
            m["size_pt"],
            m["font"],
            m["color"],
            m["bold"],
            m["italic"],
            m["underline"],
        )
    )


@contextlib.contextmanager
def workspace_tempdir(parent: Path):
    """Create a plain temporary directory under a writable parent.

    tempfile.mkdtemp() files a 0o700 mode that some restricted Windows
    sandboxes deny on the next file write; a plain mkdir avoids that.
    """
    path = parent / (".osworld-b8adbc24-%d" % os.getpid())
    path.mkdir(parents=False, exist_ok=False)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", help="path to a git clone of xlang-ai/OSWorld")
    parser.add_argument("--commit", default=PINNED_COMMIT, help="commit to read blobs from")
    parser.add_argument("--output", help="also write the printed output to this UTF-8 file")
    parser.add_argument(
        "--tmp-dir",
        help="directory in which to create the temporary PPTX files (default: current directory)",
    )
    args = parser.parse_args()

    lines: list[str] = []

    def say(message: str = "") -> None:
        print(message)
        lines.append(message)

    here = Path(__file__).resolve()
    candidates = []
    if args.repo:
        candidates.append(Path(args.repo))
    else:
        # .../_drafts/osworld-impress-title-format/evidence/this.py
        if len(here.parents) >= 4:
            candidates.append(here.parents[3] / "_paper_broadside" / "_research" / "osworld")
        candidates.append(Path.cwd() / "osworld")
    repo = next((p for p in candidates if (p / ".git").exists()), None)
    if repo is None:
        raise SystemExit(
            "OSWorld git clone not found. Pass --repo /path/to/OSWorld. Tried: "
            + ", ".join(str(p) for p in candidates)
        )

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    logging.disable(logging.CRITICAL)  # compare_pptx_files emits verbose debug logs

    import lxml
    import PIL
    import pptx
    from pptx.dml.color import RGBColor

    say("OSWorld Impress evaluator check (task b8adbc24-cef2-4b15-99d5-ecbe7ff445eb)")
    now = datetime.now().astimezone()
    say("Run time (local): %s" % now.isoformat(timespec="seconds"))
    say("Run time (UTC):   %s" % now.astimezone(timezone.utc).isoformat(timespec="seconds"))
    say("Platform: %s" % platform.platform())
    say("Python:   %s" % sys.version.replace("\n", " "))
    say("Versions: python-pptx %s; lxml %s; Pillow %s" % (pptx.__version__, lxml.__version__, PIL.__version__))
    say("Source mode: git show <commit>:<path>; working-tree files are not read")
    say("")

    resolved = run_git(repo, "rev-parse", "--verify", args.commit + "^{commit}").decode().strip()
    say("Requested commit: %s" % args.commit)
    say("Resolved commit:  %s" % resolved)
    if args.commit == PINNED_COMMIT and resolved != PINNED_COMMIT:
        raise SystemExit("commit resolution mismatch")
    try:
        head = run_git(repo, "rev-parse", "HEAD").decode().strip()
        say("Clone HEAD:       %s" % head)
    except RuntimeError:
        pass

    blobs = {}
    for path in (TASK_PATH, SLIDES_PATH, COLOR_UTILS_PATH):
        data = git_show(repo, resolved, path)
        blobs[path] = data
        digest = hashlib.sha256(data).hexdigest()
        say("")
        say("Blob %s" % path)
        say("  bytes:  %d" % len(data))
        say("  sha256: %s" % digest)
        if args.commit == PINNED_COMMIT:
            if digest != PINNED_SHA256[path]:
                raise SystemExit("unexpected blob hash for " + path)
            say("  matches PINNED_SHA256: yes")

    task_text = blobs[TASK_PATH].decode("utf-8")
    slides_text = blobs[SLIDES_PATH].decode("utf-8")
    task = json.loads(task_text)
    say("")
    say("Task id:        %s" % task["id"])
    say("Instruction (L%d): %s" % (find_line(task_text, '"instruction":'), task["instruction"]))
    say(
        "Evaluator func (L%d): %s"
        % (
            find_line(task_text, '"func": "compare_pptx_files"'),
            task["evaluator"]["func"],
        )
    )
    assert task["id"] == "b8adbc24-cef2-4b15-99d5-ecbe7ff445eb"
    assert task["evaluator"]["func"] == "compare_pptx_files"
    options = task["evaluator"]["options"]
    say("Task options (task JSON L%d-L%d): %s" % (
        find_line(task_text, '"options": {'),
        find_line(task_text, '"examine_run_count": false') + 1,
        json.dumps(options, sort_keys=True),
    ))
    say("")
    say("Option reads in committed slides.py:")
    for key in ("examine_shape", "examine_font_name", "examine_font_size", "examine_alignment", "examine_run_count"):
        needle = '%s = options.get("%s"' % (key, key)
        say("  L%d: %s" % (find_line(slides_text, needle), needle))
    say("Relevant gates in committed slides.py:")
    for snippet in (
        "not is_approximately_equal(shape1.left, shape2.left)",
        "shape1.height, shape2.height)) and examine_shape:",
        "if run1.font.name != run2.font.name and examine_font_name:",
        "if run1.font.size != run2.font.size and examine_font_size:",
    ):
        say("  L%d: %s" % (find_line(slides_text, snippet), snippet))

    slides = load_slides_from_git(repo, resolved, blobs[SLIDES_PATH], blobs[COLOR_UTILS_PATH])
    say("Loaded real compare_pptx_files from %s" % slides.__file__)
    say("")

    red = RGBColor(0xC0, 0x00, 0x00)
    temp_parent = Path(args.tmp_dir).resolve() if args.tmp_dir else Path.cwd().resolve()
    with workspace_tempdir(temp_parent) as tmp:
        tmpdir = Path(tmp)
        gold = tmpdir / "synthetic_gold.pptx"
        wrong = tmpdir / "synthetic_wrong_result.pptx"
        wrong_text = tmpdir / "control_wrong_text.pptx"
        wrong_color = tmpdir / "control_wrong_color.pptx"

        build_deck(gold)
        build_deck(wrong, title2_top=5.5, title2_size=18, title2_font="Calibri")
        build_deck(wrong_text, title2_text="Online Shop")
        build_deck(wrong_color, title2_color=(0x00, 0x00, 0xC0))

        say("Synthetic decks (two-slide Title Only presentations, built in a temporary directory):")
        say("  " + describe("gold slide 1", title_metrics(gold, 0)))
        say("  " + describe("gold slide 2", title_metrics(gold, 1)))
        say("  " + describe("wrong slide 2", title_metrics(wrong, 1)))
        say("  " + describe("wrong-text slide 2", title_metrics(wrong_text, 1)))
        say("  " + describe("wrong-color slide 2", title_metrics(wrong_color, 1)))

        g1, g2 = title_metrics(gold, 0), title_metrics(gold, 1)
        w2 = title_metrics(wrong, 1)
        # The gold slide-2 title really matches the slide-1 title's position,
        # size, font and colour; the wrong deck violates top, size and font.
        for key in ("left", "top", "width", "height", "size_emu", "font", "color", "bold", "italic", "underline"):
            assert g1[key] == g2[key], "gold slide-2 does not match slide-1 formatting: " + key
        assert w2["text"] == g2["text"] and w2["color"] == g2["color"]
        assert w2["top"] != g2["top"] and w2["size_emu"] != g2["size_emu"] and w2["font"] != g2["font"]
        say(
            "  gold slide-2 matches slide-1 in geometry/size/font/colour: yes; "
            "wrong slide-2 violates top (%.1fin vs %.1fin), size (%.1fpt vs %.1fpt), font (%s vs %s)"
            % (w2["top"] / 914400, g2["top"] / 914400, w2["size_pt"], g2["size_pt"], w2["font"], g2["font"])
        )
        say("")

        score_task = slides.compare_pptx_files(str(wrong), str(gold), **options)
        score_default = slides.compare_pptx_files(str(wrong), str(gold))
        say("RESULTS (compare_pptx_files(result, gold, ...)):")
        say("  wrong vs gold, task options:    %r" % (score_task,))
        say("  wrong vs gold, default options: %r" % (score_default,))

        sanity_task = slides.compare_pptx_files(str(gold), str(gold), **options)
        sanity_default = slides.compare_pptx_files(str(gold), str(gold))
        text_task = slides.compare_pptx_files(str(wrong_text), str(gold), **options)
        color_task = slides.compare_pptx_files(str(wrong_color), str(gold), **options)
        text_default = slides.compare_pptx_files(str(wrong_text), str(gold))
        color_default = slides.compare_pptx_files(str(wrong_color), str(gold))
        say("")
        say("CONTROLS:")
        say("  gold vs gold, task options:     %r" % (sanity_task,))
        say("  gold vs gold, default options:  %r" % (sanity_default,))
        say("  wrong-text vs gold, task opts:  %r" % (text_task,))
        say("  wrong-text vs gold, default:    %r" % (text_default,))
        say("  wrong-colour vs gold, task:     %r" % (color_task,))
        say("  wrong-colour vs gold, default:  %r" % (color_default,))
        say("")

        assert score_task == 1, "expected the task-configured evaluator to accept the wrongly formatted title"
        assert score_default == 0, "expected default checks to reject it"
        assert sanity_task == 1 and sanity_default == 1
        assert text_task == 0 and text_default == 0
        assert color_task == 0 and color_default == 0

        say("PASS: with the real task options, a slide-2 title that differs from gold in")
        say("      position (1.0in -> 5.5in top), font size (44pt -> 18pt) and font")
        say("      (Arial -> Calibri) but keeps the required text and color scores 1;")
        say("      the same pair under default options scores 0.  Wrong text or colour")
        say("      still scores 0 under the task options, so the gap is specifically the")
        say("      disabled position/size (and font-name) checks.")

    if args.output:
        Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\nWrote output to %s" % args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
