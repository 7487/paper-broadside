"""Replay one MMMU validation item using four public workbooks held in memory."""
import argparse
import json
import sys
from contextlib import closing
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from openpyxl import load_workbook

ITEM = "validation_Computer_Science_9"
REV = "c29391cf912cae8dd2a7579e02ba1f7cd7ed9e8a"
BASE = f"https://huggingface.co/datasets/VLMEval/OpenVLMRecords/resolve/{REV}/mmeval"
RECORDS = ("Claude3V_Haiku", "GeminiFlash1-5-002", "GeminiPro1-5", "GeminiFlash2-0")


def read_record(name, gold):
    url = f"{BASE}/{name}/{name}_MMMU_DEV_VAL.xlsx"
    with urlopen(url, timeout=60) as response:
        data = BytesIO(response.read())
    with closing(load_workbook(data, read_only=True)) as book:
        sheet = book["Sheet1"]
        row = {key.value: cell.value for key, cell in zip(sheet[1], sheet[330])}
    if row["id"] != ITEM or row["answer"] != gold:
        raise ValueError(f"{name}: unexpected item or reference at row 330")
    return row["prediction"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local MMMU 'mmmu' or legacy 'eval' directory")
    source = parser.parse_args().source.resolve()
    sys.path.insert(0, str(source / "utils"))
    from eval_utils import evaluate, parse_open_response

    item = json.loads((source / "answer_dict_val.json").read_text(encoding="utf-8"))[ITEM]
    gold = item["ground_truth"]
    print(ITEM, item["question_type"], "reference", gold)
    for name in RECORDS:
        text = read_record(name, gold)
        variants = {"full": text, "last": text.rstrip().splitlines()[-1]}
        if name == "GeminiPro1-5":
            variants["cue"] = text.replace("**Answer:** 60", "The answer is 60")
        else:
            variants["words"] = text.replace("60 Mbps", "sixty Mbps")
        print(name)
        for label, response in variants.items():
            parsed = parse_open_response(response)
            judgments, _ = evaluate([{
                "id": ITEM, "question_type": item["question_type"],
                "answer": gold, "parsed_pred": parsed,
            }])
            numbers = sorted(x for x in parsed if isinstance(x, float))
            print(f"  {label:5} {judgments[ITEM]:7} {numbers}")


if __name__ == "__main__":
    main()
