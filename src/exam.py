"""The exam.

exam.py rehearse: same steps on an old year.
exam.py open: the sealed year, once.
exam.py check: compute it again and compare.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from forecast import SCORED, envelope, rehearse, table
from gap import load, same_type_gap
from measure import auc_inside, called, interval
from score import NUMBERS, by_type, facts, trees
from sklearn.metrics import roc_auc_score

DRAWS, SEEDS = range(200), range(10)
NOT_FROM_CLOSING_DATE = [n for n in NUMBERS if n not in ("days_open", "days_past_plan", "weekday_out")]


def who_to_call(past, now):
    """Rule 2 against the trees, 10 % of each month.

    Equal scores: average over 200 random orders. Trees: ten seeds averaged.
    """
    x, y, new, truth = (
        facts(past),
        past.unhappy.astype(int).to_numpy(),
        facts(now),
        now.unhappy.astype(int).to_numpy(),
    )
    month = pd.to_datetime(now.date_closed).dt.strftime("%Y-%m").to_numpy()
    s = {
        "rule": by_type(x, y, new),
        "trees": np.mean([trees(x, y, new, seed=i) for i in SEEDS], axis=0),
        "trees, no closing date": np.mean(
            [trees(x, y, new, numbers=NOT_FROM_CLOSING_DATE, seed=i) for i in SEEDS], axis=0
        ),
    }
    found = {
        k: {
            f"{b:.0%}": round(float(np.mean([truth[called(v, month, b, i)].sum() for i in DRAWS])), 1)
            for b in (0.05, 0.1, 0.2)
        }
        for k, v in s.items()
    }
    low, high = interval(s["trees"], s["rule"], truth, month)
    more = found["trees"]["10%"] / found["rule"]["10%"] - 1
    return {
        "requests": len(now),
        "unhappy": int(truth.sum()),
        "calls": int(called(s["rule"], month).sum()),
        "chance": round(float(truth.mean() * called(s["rule"], month).sum()), 1),
        "found": found,
        "AUC": {k: round(roc_auc_score(truth, v), 3) for k, v in s.items()},
        "AUC, same type": {k: round(auc_inside(v, truth, new.sr_type_desc), 3) for k, v in s.items()},
        "trees find more by": round(more, 4),
        "range": [round(float(low), 4), round(float(high), 4)],
        "model earns its place": bool(more >= 0.10 and low > 0),
    }


def forecasts(sealed, d):
    """Forecast shares of "not fixed" against what residents said."""
    real = (
        d.assign(open=1 - d.fixed)
        .groupby("sr_type_desc")
        .agg(real=("open", "mean"), got=("open", "size"), on_time=("on_time", "mean"))
    )
    f = pd.DataFrame(sealed).set_index("city").join(real).fillna({"got": 0})
    f["real"], f["on_time"], f["scored"] = (
        (100 * f.real).round(1),
        (100 * f.on_time).round(1),
        f.got >= SCORED,
    )
    s = f[f.scored]
    ours, city, held = (
        (s.real - s.forecast).abs().mean(),
        (s.real - s.average).abs().mean(),
        int(((s.real >= s.low) & (s.real <= s.high)).sum()),
    )
    return {
        "scored": len(s),
        "mean error": round(ours, 1),
        "mean error, city average": round(city, 1),
        "ranges that held": held,
        "forecast passes": bool(ours <= city / 2 and held >= 0.8 * len(s)),
        "types": json.loads(f.reset_index().to_json(orient="records")),
    }


def exam(past, now, sealed, year):
    gap, (low, high) = same_type_gap(year)
    return {
        "who to call": who_to_call(past, now),
        "closed is not fixed": {
            "answers": len(year),
            "on time": round(100 * year.on_time.mean(), 1),
            "not fixed": round(100 * (1 - year.fixed.mean()), 1),
            "on time and not fixed": round(100 * float(((year.on_time == 1) & (year.fixed == 0)).mean()), 1),
        },
        "forecasts": forecasts(sealed, year),
        "same type, on time minus late": {
            "points": round(100 * gap, 1),
            "range": [round(100 * low, 1), round(100 * high, 1)],
            "claim holds": bool(low <= 0),
        },
    }


if __name__ == "__main__":
    learn = pd.read_csv("data/work/learn.csv", dtype=str)
    if sys.argv[1] == "rehearse":
        start, end = "2020-09-01", "2021-09-01"
        d = table()
        r = rehearse(
            d, [("2017-10-01", "2018-10-01"), ("2018-10-01", "2019-10-01"), ("2019-08-01", "2020-08-01")]
        )
        out = exam(
            learn[learn.date_closed < "2020-08-01"],
            learn[learn.date_closed >= start].reset_index(drop=True),
            envelope(d, start, r)[0],
            load(start, end),
        )
    else:
        result = Path("page/exam.json")
        if sys.argv[1] != "check":
            assert sys.argv[1] == "open" and not result.exists(), "the exam is opened once"
            assert not subprocess.run(
                ["git", "status", "--porcelain"], capture_output=True, text=True
            ).stdout.strip(), "commit everything first"
        out = exam(
            learn,
            pd.read_csv("data/sealed/exam.csv", dtype=str),
            json.loads(Path("page/forecast.json").read_text()),
            load("2021-10-01", "2022-10-01"),
        )
        if sys.argv[1] == "check":
            assert json.loads(json.dumps(out)) == json.loads(result.read_text()), (
                "different from page/exam.json"
            )
            print("same as page/exam.json")
        else:
            result.write_text(json.dumps(out, indent=1) + "\n")
    print(
        json.dumps(out | {"forecasts": {k: v for k, v in out["forecasts"].items() if k != "types"}}, indent=1)
    )
    for t in sorted(out["forecasts"]["types"], key=lambda t: -t["forecast"]):
        real = "-" if t["real"] is None else t["real"]
        print(
            f"{t['name']:32} {t['low']:5.1f} {t['forecast']:5.1f} {t['high']:5.1f}  real {real:>5}  n {t['got']:4.0f}",
            "" if not t["scored"] else "held" if t["low"] <= t["real"] <= t["high"] else "MISSED",
        )
