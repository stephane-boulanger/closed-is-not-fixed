"""One fair test of two questions: play the resident (A), or give the odds (B). Usage: odds.py sheets <folder>"""
import shutil
import sys
from pathlib import Path

import pandas as pd

from prepare import first_ai_test
from residents import answers, draw_people, line, people

PEOPLE, SEED, PROMPTS = 480, 313, {"A": "residents/PROMPT.md", "B": "residents/PROMPT-ODDS.md"}


def new_people(d):
    """480 more requests from the same six months, none of them used in the two earlier AI tests."""
    first = first_ai_test(pd.read_csv("data/work/learn.csv", dtype=str))
    return draw_people(d, pd.concat([first.sr_number, people(d).sr_number]), PEOPLE, SEED)


if __name__ == "__main__":
    lines = [line(r) for r in new_people(answers()).itertuples()]
    for version, prompt in PROMPTS.items():
        for k in range(8):
            folder = Path(sys.argv[2]) / f"{version}-{k + 1}"
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(prompt, folder / "INSTRUCTIONS.md")
            (folder / "sheet.txt").write_text("\n".join(lines[k * 60:k * 60 + 60]) + "\n")
