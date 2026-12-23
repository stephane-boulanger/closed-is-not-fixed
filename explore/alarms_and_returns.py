"""Two ideas tried after the exam, on answers from before September 2021. Both missed the marks written before the run.

1. An alarm for a type of request: each month, its last 30 answers against all the earlier ones, for worse or for better.
2. [N] The problem comes back: another request of the same type, in the same neighborhood, within 60 days of the closing.
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from gap import load
from page import NAMES

LAST, PAST, MONTHS = 30, 150, pd.date_range("2017-10-01", "2021-08-01", freq="MS")
YEARS = len(MONTHS) / 12
rng = np.random.default_rng(1)


def alarms(day, bad, bar):
    """Months where the last 30 answers are far from the usual share. After an alarm, the type is silent for 12 months."""
    out, silent_until = [], 0
    for m, i in enumerate(np.searchsorted(day, MONTHS)):
        if i < PAST + LAST or m < silent_until:
            continue
        usual, last, p = bad[: i - LAST].mean(), bad[i - LAST : i].mean(), np.clip(bad[:i].mean(), 0.02, 0.98)
        z = (last - usual) / np.sqrt(p * (1 - p) * (1 / LAST + 1 / (i - LAST)))
        if abs(z) > bar:
            after = bad[i : i + LAST]
            held = (after.mean() - usual) * np.sign(z) >= 0.10 if len(after) == LAST else None
            out.append((MONTHS[m], usual, last, after.mean() if len(after) else np.nan, held))
            silent_until = m + 12
    return out


d = load().sort_values(["closed", "sr_number"])
types = {k: (g.closed.to_numpy(), 1.0 - g.fixed.to_numpy()) for k, g in d.groupby("sr_type_desc") if len(g) >= PAST + 2 * LAST}
shuffled = [[(day, rng.permutation(bad)) for day, bad in types.values()] for _ in range(60)]
for bar in np.arange(2, 5, 0.1):  # the lowest bar that gives at most one false alarm a year on shuffled answers
    by_luck = np.mean([sum(len(alarms(*t, bar)) for t in s) for s in shuffled]) / YEARS
    if by_luck <= 1:
        break
rang = [(k, *a) for k, t in types.items() for a in alarms(*t, bar)]
checked = [a[-1] for a in rang if a[-1] is not None]
print(f"{len(types)} types, {YEARS:.1f} years, z above {bar:.1f}: {len(rang)} alarms, {len(rang) / YEARS / by_luck:.1f} times the shuffled answers")
for k, month, usual, last, after, held in rang:
    print(f"  {NAMES.get(k, k):32} {month:%Y-%m}  usual {usual:.0%}  last 30 {last:.0%}  next 30 {after:.0%}  {held}")
print(f"confirmed by the next 30 answers, at least 10 points away on the same side: {sum(checked)} of {len(checked)}")

raw = pd.read_csv("data/raw/survey.csv", dtype=str).drop_duplicates("sr_number").set_index("sr_number")
d["place"] = d.sr_type_desc + "|" + raw.neighborhood.reindex(d.sr_number).to_numpy()
d["made"] = pd.to_datetime(raw.date_created.reindex(d.sr_number)).to_numpy()
d = d.dropna(subset=["place"])
days = lambda s: (s - pd.Timestamp("2015-01-01")).dt.days.to_numpy()
made, closed = days(d.made), days(d.closed)
SPAN = 60
after, before = np.zeros(len(d), bool), np.zeros(len(d), bool)
for i in d.groupby("place").indices.values():
    m = np.sort(made[i])
    upto = lambda t: np.searchsorted(m, t, "right")  # requests filed until the end of day t
    after[i] = upto(closed[i] + SPAN) > upto(closed[i])
    before[i] = upto(made[i] - 1) > upto(made[i] - SPAN - 1)
whole = (d.closed < pd.Timestamp("2021-09-01") - pd.Timedelta(days=SPAN)) & (d.made >= pd.Timestamp("2015-10-01") + pd.Timedelta(days=SPAN))
d = d.assign(after=after, before=before)[whole]


def ratio(column):
    """Not fixed against fixed, inside each type and neighborhood (Mantel-Haenszel), then with the places drawn again."""
    t = d.groupby(["place", "fixed"])[column].agg(["sum", "size"]).unstack(fill_value=0)
    a, n1, b, n0 = (t[c].to_numpy(float) for c in [("sum", 0), ("size", 0), ("sum", 1), ("size", 1)])
    one = lambda w: (w * a * n0 / (n1 + n0)).sum() / (w * b * n1 / (n1 + n0)).sum()
    draw = np.random.default_rng(2)
    return one(1), np.array([one(np.bincount(draw.integers(0, len(a), len(a)), minlength=len(a))) for _ in range(2000)])


span = lambda v: "{:.2f} to {:.2f}".format(*np.percentile(v, [2.5, 97.5]))
(back, many), (placebo, many0) = ratio("after"), ratio("before")
print(f"{len(d)} requests. Another one within {SPAN} days: {d[d.fixed == 0].after.mean():.0%} after 'not fixed', {d[d.fixed == 1].after.mean():.0%} after 'fixed'")
print(f"same type and neighborhood: ratio {back:.2f} ({span(many)}); in the {SPAN} days before the request: {placebo:.2f} ({span(many0)}); one over the other: {back / placebo:.2f} ({span(many / many0)})")
