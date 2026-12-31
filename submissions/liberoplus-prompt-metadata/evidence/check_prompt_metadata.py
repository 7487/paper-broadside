#!/usr/bin/env python3
"""Independent, dependency-free check of LIBERO-Plus prompt construction.

Mirrors the two branches of grab_language_from_filename in
libero/libero/benchmark/__init__.py (lines 46-72) and get_problem_info in
libero/libero/envs/bddl_utils.py (lines 63-84) at pinned commit
4976dc30028e805ff8094b55501d532c48fec182.

Each BDDL case passes its actual upstream (:language ...) string and records
both whether task.language matches the file's own BDDL instruction and whether
it matches the base task sentence.
"""

import json


BASE = "put_the_bowl_on_the_stove.bddl"
TABLE_VARIANT = "put_the_bowl_on_the_stove_table_1.bddl"
LANGUAGE_VARIANT = "put_the_bowl_on_the_stove_language_1.bddl"
CAMERA_VARIANT = (
    "pick_up_the_black_bowl_between_the_plate_and_the_ramekin_and_place_it_on_the_plate"
    "_view_0_0_100_2_352_initstate_0.bddl"
)

# Actual (:language ...) strings at pinned commit 4976dc30028e805ff8094b55501d532c48fec182:
BASE_BDDL_LANGUAGE = "Put the bowl on the stove"
TABLE_BDDL_LANGUAGE = "Put the bowl on the stove"
LANGUAGE_VARIANT_BDDL_LANGUAGE = (
    "place the round deep dish used for serving food onto the appliance used for cooking"
)


def filename_language(filename: str, own_bddl_language: str | None = None) -> str:
    """Mirror grab_language_from_filename for files without '_view_'."""
    if "_language_" not in filename:
        language = " ".join(filename.split("_"))
        end = language.find(".bddl")
        return language[:end]
    # For non-_view_ '_language_' files, the pinned helper reads that file's own BDDL (:language ...).
    if own_bddl_language is None:
        raise ValueError("own_bddl_language is required for _language_ files")
    return own_bddl_language


def norm(text: str) -> str:
    return " ".join(text.lower().split())


def main() -> None:
    base_expected = norm(BASE_BDDL_LANGUAGE)
    table_expected = norm(TABLE_BDDL_LANGUAGE)
    lang_expected = norm(LANGUAGE_VARIANT_BDDL_LANGUAGE)

    normal = filename_language(BASE, BASE_BDDL_LANGUAGE)
    table_prompt = filename_language(TABLE_VARIANT, TABLE_BDDL_LANGUAGE)
    language_prompt = filename_language(LANGUAGE_VARIANT, LANGUAGE_VARIANT_BDDL_LANGUAGE)
    camera_prompt = filename_language(CAMERA_VARIANT)

    # Normal control: base filename matches both its own BDDL and the base sentence.
    assert norm(normal) == base_expected
    # Minimal counterexample: _table_1 appends metadata tokens, diverging from its own BDDL and base sentence.
    assert norm(table_prompt) != table_expected
    assert norm(table_prompt) != base_expected
    # Language variant: reads its own paraphrased BDDL (:language ...), so it matches its own BDDL
    # while intentionally differing from the base sentence (and containing no filename metadata).
    assert norm(language_prompt) == lang_expected
    assert norm(language_prompt) != base_expected
    # Camera suffix survives as ordinary prompt text.
    assert "view 0 0 100 2 352 initstate 0" in camera_prompt

    prompt_sent_to_policy = str(table_prompt)
    assert prompt_sent_to_policy == table_prompt

    result = {
        "normal_control": {
            "filename": BASE,
            "own_bddl_language": BASE_BDDL_LANGUAGE,
            "task_language": normal,
            "matches_own_bddl": norm(normal) == base_expected,
            "matches_base_sentence": norm(normal) == base_expected,
        },
        "minimal_counterexample": {
            "filename": TABLE_VARIANT,
            "own_bddl_language": TABLE_BDDL_LANGUAGE,
            "task_language": table_prompt,
            "prompt_sent_to_policy": prompt_sent_to_policy,
            "metadata_tokens": ["table", "1"],
            "matches_own_bddl": norm(table_prompt) == table_expected,
            "matches_base_sentence": norm(table_prompt) == base_expected,
        },
        "language_variant_control": {
            "filename": LANGUAGE_VARIANT,
            "own_bddl_language": LANGUAGE_VARIANT_BDDL_LANGUAGE,
            "task_language": language_prompt,
            "matches_own_bddl": norm(language_prompt) == lang_expected,
            "matches_base_sentence": norm(language_prompt) == base_expected,
        },
        "camera_example": {
            "filename": CAMERA_VARIANT,
            "task_language": camera_prompt,
            "metadata_fragment": "view 0 0 100 2 352 initstate 0",
        },
        "conclusion": "non-language variant metadata is present in task.language and therefore in the downstream prompt",
        "mode": "static path replay with pinned upstream BDDL values; no model rollout",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
