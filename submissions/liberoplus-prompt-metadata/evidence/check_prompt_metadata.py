#!/usr/bin/env python3
"""Independent, dependency-free check of LIBERO-Plus prompt construction.

The helper below mirrors the relevant public branch in
libero/libero/benchmark/__init__.py at the pinned commit.  It deliberately
uses a base BDDL instruction that is present in the public repository and
checks both a normal control and the smallest metadata-bearing variant.
"""

import json


BASE = "put_the_bowl_on_the_stove.bddl"
TABLE_VARIANT = "put_the_bowl_on_the_stove_table_1.bddl"
LANGUAGE_VARIANT = "put_the_bowl_on_the_stove_language_1.bddl"
CAMERA_VARIANT = (
    "pick_up_the_black_bowl_between_the_plate_and_the_ramekin_and_place_it_on_the_plate"
    "_view_0_0_100_2_352_initstate_0.bddl"
)

# Both public BDDL files use this instruction in their :language form.  The
# capitalization is intentionally normalized for comparison only.
BDDL_LANGUAGE = "Put the bowl on the stove"


def filename_language(filename: str, bddl_language: str = BDDL_LANGUAGE) -> str:
    """Mirror the pinned helper's two relevant branches."""
    if "_language_" not in filename:
        language = " ".join(filename.split("_"))
        end = language.find(".bddl")
        return language[:end]
    # The pinned code reads the base BDDL for the language-perturbation branch.
    return bddl_language


def norm(text: str) -> str:
    return " ".join(text.lower().split())


def main() -> None:
    expected = norm(BDDL_LANGUAGE)
    normal = filename_language(BASE)
    table_prompt = filename_language(TABLE_VARIANT)
    language_prompt = filename_language(LANGUAGE_VARIANT)
    camera_prompt = filename_language(CAMERA_VARIANT)

    # Normal control: the unmodified filename agrees with the BDDL instruction.
    assert norm(normal) == expected
    # The smallest non-language perturbation suffix changes the policy prompt.
    assert norm(table_prompt) != expected
    # The language branch is the intended control because it reads the BDDL.
    assert norm(language_prompt) == expected
    # A camera suffix also survives as ordinary prompt text.
    assert "view 0 0 100 2 352 initstate 0" in camera_prompt

    # OpenPI's pinned example assigns task.language to task_description and
    # then passes that value as the model's prompt.
    prompt_sent_to_policy = str(table_prompt)
    assert prompt_sent_to_policy == table_prompt

    result = {
        "normal_control": {
            "filename": BASE,
            "bddl_language": BDDL_LANGUAGE,
            "task_language": normal,
            "matches_bddl": norm(normal) == expected,
        },
        "minimal_counterexample": {
            "filename": TABLE_VARIANT,
            "bddl_language": BDDL_LANGUAGE,
            "task_language": table_prompt,
            "prompt_sent_to_policy": prompt_sent_to_policy,
            "metadata_tokens": ["table", "1"],
            "matches_bddl": norm(table_prompt) == expected,
        },
        "language_variant_control": {
            "filename": LANGUAGE_VARIANT,
            "task_language": language_prompt,
            "matches_bddl": norm(language_prompt) == expected,
        },
        "camera_example": {
            "filename": CAMERA_VARIANT,
            "task_language": camera_prompt,
            "metadata_fragment": "view 0 0 100 2 352 initstate 0",
        },
        "conclusion": "non-language variant metadata is present in task.language and therefore in the downstream prompt",
        "mode": "static path replay with public source values; no model rollout",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
