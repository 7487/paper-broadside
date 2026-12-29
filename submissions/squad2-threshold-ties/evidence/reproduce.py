"""Run the pinned official SQuAD v2 evaluator with synthetic tied probabilities.

Use a local folder containing squad.json, squad_sample.json and squad.py.
Requires NumPy. Only the verified local evaluator is executed.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

DIGESTS = {
    "squad.json": "80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8",
    "squad_sample.json": "98966e99251429a90a7e7790e5a28cbd1c52fc327327822ad94338e0d22eb31e",
    "squad.py": "710840ce2c2c61716334c056777032f24660b83eb9869a451036e6a24d8103c4",
}


def main(root):
    for name, digest in DIGESTS.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected SHA-256 for {name}")
    data = json.loads((root / "squad.json").read_bytes())["data"]
    predictions = json.loads((root / "squad_sample.json").read_bytes())
    has = {q["id"]: bool(q["answers"]) for a in data for p in a["paragraphs"] for q in p["qas"]}
    if has.keys() != predictions.keys():
        raise ValueError("Sample and dev IDs differ")
    answered = sum(has.values())
    ids = sorted(predictions)
    print("Rows / answerable / unanswerable:", len(ids), answered, len(ids) - answered)
    print("Answerable in first block of ascending IDs:", sum(has[k] for k in ids[:answered]))
    print('Nonempty predictions on unanswerable items:', sum(bool(predictions[k]) for k in ids if not has[k]))
    with tempfile.TemporaryDirectory() as directory:
        probs = Path(directory) / "probs.json"
        for order, keys in (("sample", predictions), ("ascending", ids), ("descending", ids[::-1])):
            probs.write_text(json.dumps(dict.fromkeys(keys, 0.5)), encoding="utf-8")
            for threshold in (0.0, 0.5):
                command = [sys.executable, "-I", str(root / "squad.py"),
                           str(root / "squad.json"), str(root / "squad_sample.json"),
                           "-n", str(probs), "-t", str(threshold)]
                out = json.loads(subprocess.check_output(command))
                print(order, threshold, {key: round(out[key], 6) for key in (
                    "exact", "f1", "best_exact", "best_exact_thresh", "best_f1", "best_f1_thresh")})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
