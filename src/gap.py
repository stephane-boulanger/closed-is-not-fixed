"""Closed on time against fixed, by type of request. Learning years by default: later years are dropped on load."""

import json

import numpy as np
import pandas as pd

from prepare import LEARN_END

MIN_ANSWERS = 150


def load(start="2015-10-01", end=LEARN_END):
    raw = pd.read_csv("data/raw/survey.csv", dtype=str)
    raw = raw[(raw.date_closed >= start) & (raw.date_closed < end)]
    fixed = raw.csr_svy_rslvd.str.strip().str.lower().map({"yes": 1, "no": 0})
    closed, plan, made = (pd.to_datetime(raw[c]) for c in ["date_closed", "planned_end_date", "date_created"])
    d = (
        raw[["sr_number", "sr_type_desc", "user_id"]]
        .assign(
            fixed=fixed,
            closed=closed,
            on_time=(closed <= plan).astype(int),
            year=closed.dt.year,
            days=(closed - made).dt.days,
            plan_days=(plan - made).dt.days,
        )
        .dropna(subset=["fixed"])
    )
    d = d[d.groupby("sr_number").fixed.transform("nunique") == 1].drop_duplicates("sr_number")
    return d.astype({"fixed": int})


def same_type_gap(d, draws=2000):
    """Fixed share, on time minus late, compared inside each type, with a 95 % interval."""
    t = d.groupby(["sr_type_desc", "on_time"]).fixed.agg(["sum", "size"]).unstack(fill_value=0)
    k1, n1, k0, n0 = (t[c].to_numpy(float) for c in [("sum", 1), ("size", 1), ("sum", 0), ("size", 0)])
    both = (n1 > 0) & (n0 > 0)
    k1, n1, k0, n0 = (v[both] for v in (k1, n1, k0, n0))
    w = n1 * n0 / (n1 + n0)
    gap = lambda a, b: float((w * (a / n1 - b / n0)).sum() / w.sum())
    rng = np.random.default_rng(311)
    many = [
        gap(rng.binomial(n1.astype(int), k1 / n1), rng.binomial(n0.astype(int), k0 / n0))
        for _ in range(draws)
    ]
    return gap(k1, k0), np.percentile(many, [2.5, 97.5]).tolist()


if __name__ == "__main__":
    d = load()
    print(f"{len(d)} answers, on time {d.on_time.mean():.1%}, fixed {d.fixed.mean():.1%}")
    print(
        "not fixed, on time / late:",
        (1 - d.groupby("on_time").fixed.mean()).round(4).to_dict(),
        "| not fixed that were on time:",
        round(d[d.fixed == 0].on_time.mean(), 3),
    )
    print("inside the same type, fixed on time minus late:", same_type_gap(d))
    print(
        "inside the same type and year:",
        same_type_gap(d.assign(sr_type_desc=d.sr_type_desc + "|" + d.year.astype(str))),
    )
    t = d.groupby("sr_type_desc").agg(
        answers=("fixed", "size"),
        on_time=("on_time", "mean"),
        fixed=("fixed", "mean"),
        days=("days", "median"),
        plan=("plan_days", "median"),
    )
    t = (
        t[t.answers >= MIN_ANSWERS]
        .assign(gap=lambda t: t.on_time - t.fixed)
        .sort_values("gap", ascending=False)
    )
    print(t.round(3).to_string())
    print(d.groupby("year")[["on_time", "fixed"]].agg(["mean", "size"]).round(3).to_string())
    g = d[(d.sr_type_desc == "GRAFFITI, REMOVAL") & (d.year == 2021)]
    print("graffiti 2021", len(g), "fixed", g.fixed.sum(), "on time", round(g.on_time.mean(), 3))
