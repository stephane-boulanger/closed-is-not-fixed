"""Shared pieces for the ideas. Reads the learning years only; the exam file is never touched."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from measure import auc_inside, called  # noqa: E402
from score import PULL, by_type, facts, share, trees  # noqa: E402,F401
from sklearn.metrics import roc_auc_score  # noqa: E402

GAP = pd.Timedelta(days=30)
d = pd.read_csv(ROOT / "data/work/learn.csv", dtype=str)
closed = pd.to_datetime(d.date_closed)
assert closed.max() < pd.Timestamp("2021-09-01")
made = pd.to_datetime(d.date_created)
x, y = facts(d), d.unhappy.astype(int).to_numpy()
STARTS = list(pd.to_datetime(["2019-09-01", "2020-03-01", "2020-09-01", "2021-03-01"]))
test = (closed >= STARTS[0]).to_numpy()
month = closed.dt.strftime("%Y-%m").to_numpy()
window = np.searchsorted(np.array(STARTS, dtype="datetime64[ns]"), closed.to_numpy().astype("datetime64[ns]"), side="right") - 1
kind = x.sr_type_desc.to_numpy()


def periods(monthly):
    """(rows to learn from, rows to score) for each refresh."""
    if monthly:
        for m in pd.date_range(STARTS[0], "2021-08-01", freq="MS"):
            yield (closed < m - GAP).to_numpy(), month == f"{m:%Y-%m}"
    else:
        for k, s in enumerate(STARTS):
            yield (closed < s - GAP).to_numpy(), window == k


def walk(learn, monthly=False, table=None, **kw):
    """Score every test row with a learner that has the signature used in src/score.py."""
    table, out = x if table is None else table, np.full(len(y), np.nan)
    for past, now in periods(monthly):
        out[now] = learn(table[past], y[past], table[now], **kw)
    return out


def found(s, budget=0.10):
    """Unhappy people found in each window, drawn window by window like rehearse.py so that the totals match it."""
    return np.array([y[w][called(s[w], month[w], budget)].sum() for w in (window == k for k in range(4))])


def found_ties(s, draws=200):
    """Expected total when equal scores are ordered at random, instead of one fixed draw."""
    out = []
    for r in range(draws):
        t = np.random.default_rng(r).random(test.sum())
        o = pd.DataFrame({"s": -s[test], "t": t, "m": month[test], "y": y[test]}).sort_values(["m", "s", "t"])
        n = o.groupby("m").m.transform("size")
        out.append(o.y[o.groupby("m").cumcount() < np.ceil(0.1 * n - 1e-9)].sum())
    return np.mean(out), np.std(out), np.min(out), np.max(out)


def same_type(s):
    """AUC inside the type, mean of the four windows, as in rehearse.py."""
    return np.mean([auc_inside(s[window == k], y[window == k], kind[window == k]) for k in range(4)])


def line(name, s, rule):
    f, r = found(s), found(rule)
    auc = np.mean([roc_auc_score(y[window == k], s[window == k]) for k in range(4)])
    return {"idea": name, "found10": f.sum(), "rule": r.sum(), "vs_rule_%": round(100 * (f.sum() / r.sum() - 1), 1),
            "per_window": " ".join(f"{a}({a - b:+d})" for a, b in zip(f, r)), "wins": int((f > r).sum()),
            "auc": round(auc, 3), "auc_same_type": round(same_type(s), 3),
            "found5": found(s, .05).sum(), "found20": found(s, .2).sum()}


def asof(keys, back=None, days=30):
    """For each request: unhappy answers and answers for its key, among requests closed at least `days` before its closing day."""
    t = closed.to_numpy().astype("datetime64[D]").astype(int)
    s, n = np.zeros(len(y)), np.zeros(len(y))
    for i in pd.Series(range(len(y))).groupby(np.asarray(keys)).indices.values():
        i = i[np.argsort(t[i], kind="stable")]
        cum = np.r_[0, np.cumsum(y[i])]
        hi = np.searchsorted(t[i], t[i] - days, side="right")
        lo = np.searchsorted(t[i], t[i] - days - back, side="right") if back else np.zeros(len(i), int)
        s[i], n[i] = cum[hi] - cum[lo], hi - lo
    return s, n
