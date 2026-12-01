#!/usr/bin/env python3
"""ParsiPy live-test runner (PREPARED, NOT YET RUN).

Blocked 2026-12-02 by a runtime execution-risk check on the cloned code.
Run only after an explicit go-ahead from the parent agent / user.

What it does:
  1. Creates venv at ~/workspace/venvs/parsipy (python3 -m venv).
  2. Installs parsipy==0.1 from PyPI (timeout 600) + records `pip freeze`.
  3. Runs the README pipeline on the 3 sentences in test_inputs.txt
     (tasks: TOKENIZER, LEMMA, POS, P2T) and dumps verbatim JSON to
     observed_outputs/<n>_<task>.json.
  4. Prints a diff vs expected_outputs_from_readme.md for Sentence 1
     (notably: POS of "uzid", P2T of "kun" / "bar", lemma output key).
  5. Deliberately tests one OOV word containing a character outside the
     P2T mapping (e.g. "vaxt" — 'v' is not in
     TRANSLITERATION_TO_TRANSCRIPTION_RULES) to check for the KeyError
     predicted by static code reading. Wrap in try/except and record.

Usage (after go-ahead):
  python3 run_parsipy_tests.py
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.expanduser("~/workspace/venvs/parsipy")
OUT = os.path.join(HERE, "observed_outputs")

SENTENCES = [
    ("s1_andarz", "ān uzīd frāmōš kun ud ān nē mad ēstēd rāy tēmār bēš ma bar"),
    ("s2_fig2", "frazaft pad drōd šādīh"),
    ("s3_ayadgar_opening", "pad nām ī dādār ohrmazd"),
]

EXPECTED_S1_POS_UZID_README = "N"   # paper says V — the run settles it
EXPECTED_S1_P2T = {"ān": "ZK", "kun": "OḆYDWNt͟y", "bar": "YḆLWN"}  # README renderings


def sh(cmd, timeout=600):
    print("+", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, timeout=timeout, capture_output=True, text=True)
    print(r.stdout)
    if r.stderr:
        print(r.stderr, file=sys.stderr)
    return r


def main():
    os.makedirs(OUT, exist_ok=True)
    if not os.path.isdir(VENV):
        sh([sys.executable, "-m", "venv", VENV])
    pip = os.path.join(VENV, "bin", "pip")
    py = os.path.join(VENV, "bin", "python")
    sh([pip, "install", "--timeout", "60", "parsipy==0.1"], timeout=600)
    sh([pip, "freeze"])
    print("python:", sh([py, "--version"]).stdout)

    code = (
        "import json, sys\n"
        "from parsipy import pipeline, Task\n"
        "from parsipy import __version__\n"
        "print('parsipy version:', __version__)\n"
        "sentences = " + repr(SENTENCES) + "\n"
        "for name, s in sentences:\n"
        "    res = pipeline(sentence=s, tasks=[Task.TOKENIZER, Task.LEMMA, Task.POS, Task.P2T])\n"
        "    print('=== ' + name + ' ===')\n"
        "    print(json.dumps(res, ensure_ascii=False, indent=1))\n"
        "    with open(sys.argv[1] + '/' + name + '.json', 'w', encoding='utf-8') as f:\n"
        "        json.dump(res, f, ensure_ascii=False, indent=1)\n"
        "# OOV KeyError probe (predicted by static reading of p2t.oov_transliterate)\n"
        "try:\n"
        "    r = pipeline(sentence='vaxt', tasks=[Task.P2T])\n"
        "    print('OOV vaxt P2T:', json.dumps(r, ensure_ascii=False))\n"
        "except Exception as e:\n"
        "    print('OOV vaxt P2T RAISED:', type(e).__name__, e)\n"
    )
    sh([py, "-c", code, OUT], timeout=600)

    # Comparison vs README-documented outputs for Sentence 1
    with open(os.path.join(OUT, "s1_andarz.json"), encoding="utf-8") as f:
        s1 = json.load(f)
    pos = {d["text"]: d["POS"] for d in s1["POS"]}
    p2t = {d["text"]: d["transliteration"] for d in s1["P2T"]}
    lemma_keys = set(s1["lemma"][0].keys())
    print("--- comparison vs README ---")
    print("POS uzīd: observed=%s README=%s paper=V" % (pos.get("uzīd"), EXPECTED_S1_POS_UZID_README))
    for w, exp in EXPECTED_S1_P2T.items():
        print("P2T %s: observed=%s README=%s" % (w, p2t.get(w), exp))
    print("lemma output keys:", lemma_keys, "(README/code say {'text','stem'}; paper prints 'lemma')")
    print("P2T output keys:", set(s1["P2T"][0].keys()))


if __name__ == "__main__":
    main()
