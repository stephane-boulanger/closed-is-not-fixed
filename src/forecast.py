"""Forecast the share of "not fixed" for each type of request, one year ahead. Learning years only.

forecast.py          try three methods on past years, print their errors
forecast.py freeze   write page/forecast.json with the chosen method, before the sealed year is opened
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from gap import MIN_ANSWERS, load
from page import NAMES

YEARS = [
    ("2017-10-01", "2018-10-01"),
    ("2018-10-01", "2019-10-01"),
    ("2019-10-01", "2020-10-01"),
    ("2020-09-01", "2021-09-01"),
]
CHOSEN, SCORED = "all past years", 30  # the simplest of the three, and the smallest error


def shares(d, start):
    """Forecasts for the year that begins at start, one month left out in between, as for the sealed year."""
    past = d[d.closed < pd.Timestamp(start) - pd.DateOffset(months=1)]
    last = past[past.closed >= pd.Timestamp(start) - pd.DateOffset(months=13)]
    every, year = (
        past.groupby("sr_type_desc").open.agg(["mean", "size"]),
        last.groupby("sr_type_desc")
        .open.agg(["sum", "size"])
        .reindex(past.sr_type_desc.unique(), fill_value=0),
    )
    f = every.rename(columns={"mean": "all past years", "size": "n"}).join(
        year.rename(columns={"sum": "k", "size": "m"})
    )
    f["last 12 months"] = (f.k / f.m).fillna(f["all past years"])
    f["blend"] = (f.k + 50 * f["all past years"]) / (f.m + 50)
    f["city average"] = past.open.mean()
    return f[f.n >= MIN_ANSWERS]


def rehearse(d, years=YEARS):
    rows = []
    for start, end in years:
        real = (
            d[(d.closed >= start) & (d.closed < end)]
            .groupby("sr_type_desc")
            .open.agg(["mean", "size"])
            .rename(columns={"mean": "real", "size": "got"})
        )
        rows.append(shares(d, start).join(real, how="inner").query("got >= @SCORED").assign(year=start[:4]))
    return pd.concat(rows)


def drift(r, method):
    """Year-to-year movement left once the chance of small samples is taken out."""
    p = r[method].clip(0.02, 0.98)
    return float(np.sqrt(max(0, ((r.real - r[method]) ** 2 - p * (1 - p) / r.got).mean())))


def width(p, n, move):
    p = np.clip(p, 0.02, 0.98)
    return 1.645 * np.sqrt(p * (1 - p) / n + move**2)


def envelope(d, start, r):
    """One forecast and one 90 % range per type, sized for as many answers as in the last 12 months."""
    f, move = shares(d, start), drift(r, CHOSEN)
    f = f[f.index.isin(NAMES)]
    w = width(f[CHOSEN], f.m.clip(lower=SCORED), move)
    return [
        {
            "name": NAMES[k],
            "city": k,
            "low": round(100 * max(0, f[CHOSEN][k] - w[k]), 1),
            "forecast": round(100 * f[CHOSEN][k], 1),
            "high": round(100 * min(1, f[CHOSEN][k] + w[k]), 1),
            "average": round(100 * f["city average"][k], 1),
        }
        for k in f.index
    ], move


def table():
    d = load()
    return d.assign(open=1 - d.fixed)


if __name__ == "__main__":
    d = table()
    assert d.closed.max() < pd.Timestamp("2021-09-01")
    r = rehearse(d)
    print(len(r), "forecasts,", r.index.nunique(), "types,", r.year.nunique(), "years")
    for m in ["city average", "all past years", "last 12 months", "blend"]:
        e = (r.real - r[m]).abs() * 100
        # each year judged with the drift measured on the other years
        inside = sum(
            int((abs(g.real - g[m]) <= width(g[m], g.m.clip(lower=SCORED), drift(r[r.year != y], m))).sum())
            for y, g in r.groupby("year")
        )
        print(
            f"{m:15} mean error {e.mean():.1f}  median {e.median():.1f}  worst {e.max():.0f}",
            f" by year {e.groupby(r.year).mean().round(1).to_dict()}  90 % range holds {inside} of {len(r)}",
        )
    if sys.argv[1:] == ["freeze"]:
        out, move = envelope(d, "2021-10-01", r)
        Path("page/forecast.json").write_text(json.dumps(out, indent=1) + "\n")
        print(len(out), "forecasts written, drift", round(100 * move, 1), "points")
