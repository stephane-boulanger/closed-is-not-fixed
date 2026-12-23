"""Looks made after the exam, to judge how steady the gain of the trees is.

They decide nothing. Writes page/after.json.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from exam import DRAWS, NOT_FROM_CLOSING_DATE, SEEDS
from measure import called
from score import NUMBERS, by_type, facts, trees


def months(job):
    """Unhappy people found per month by the rule and by the trees, 10 % of each month."""
    past, now, numbers = job
    x, y, new, truth = (
        facts(past),
        past.unhappy.astype(int).to_numpy(),
        facts(now),
        now.unhappy.astype(int).to_numpy(),
    )
    month = pd.to_datetime(now.date_closed).dt.strftime("%Y-%m").to_numpy()
    rule, model = (
        by_type(x, y, new),
        np.mean([trees(x, y, new, numbers=numbers, seed=i) for i in SEEDS], axis=0),
    )
    per = lambda s: np.mean(
        [np.bincount(pd.factorize(month, sort=True)[0], truth * called(s, month, 0.1, i)) for i in DRAWS],
        axis=0,
    )
    return pd.DataFrame({"rule": per(rule), "trees": per(model)}, index=np.unique(month))


if __name__ == "__main__":
    learn, last = (
        pd.read_csv("data/work/learn.csv", dtype=str),
        pd.read_csv("data/sealed/exam.csv", dtype=str),
    )
    jobs = {"exam": (learn, last, NUMBERS), "exam, no closing date": (learn, last, NOT_FROM_CLOSING_DATE)}
    for year in range(2017, 2021):
        now = learn[
            (learn.date_closed >= f"{year}-10-01") & (learn.date_closed < f"{year + 1}-10-01")
        ].reset_index(drop=True)
        jobs[str(year + 1)] = (learn[learn.date_closed < f"{year}-09-01"], now, NUMBERS)
    with ProcessPoolExecutor(3) as pool:
        got = dict(zip(jobs, pool.map(months, jobs.values())))
    gain = {k: round(100 * float(t.trees.sum() / t.rule.sum() - 1), 1) for k, t in got.items()}
    summer = got["exam"].index >= "2022-06"
    extra = got["exam"].trees - got["exam"].rule
    out = {
        "gain %": gain,
        "extra, June to September": round(float(extra[summer].sum()), 1),
        "extra, other months": round(float(extra[~summer].sum()), 1),
    }
    Path("page/after.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1), got["exam"].round(1).to_string(), sep="\n")
