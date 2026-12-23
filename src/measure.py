"""How many unhappy people each contestant finds, for the same number of calls each month."""

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


def called(score, month, budget=0.10, draw=311):
    """Top share of each month, rounded up. Equal scores are ordered by a fixed draw, not by file order."""
    tie = np.random.default_rng(draw).random(len(score))
    order = pd.DataFrame({"s": -np.asarray(score, float), "t": tie, "m": np.asarray(month)}).sort_values(
        ["m", "s", "t"]
    )
    size = order.groupby("m").m.transform("size")
    picked = np.zeros(len(score), bool)
    picked[order.index[order.groupby("m").cumcount() < np.ceil(budget * size - 1e-9)]] = True
    return picked


def auc_inside(score, y, group):
    """AUC over pairs that share the same request type, weighted by the number of pairs."""
    total = pairs = 0.0
    for _, i in pd.DataFrame({"g": np.asarray(group)}).groupby("g").indices.items():
        n = int(y[i].sum()) * int((1 - y[i]).sum())
        if n:
            total, pairs = total + n * roc_auc_score(y[i], score[i]), pairs + n
    return total / pairs


def report(score, y, month, kind):
    row = {f"found at {b:.0%}": int(y[called(score, month, b)].sum()) for b in (0.05, 0.10, 0.20)}
    return row | {
        "calls at 10%": int(called(score, month).sum()),
        "AUC": round(roc_auc_score(y, score), 3),
        "AUC, same type": round(auc_inside(score, y, kind), 3),
    }


def interval(a, b, y, month, draws=2000):
    """95 % interval of the extra share found by a over b, resampling requests within each month."""
    rng, month, out = np.random.default_rng(311), np.asarray(month), []
    groups = [np.flatnonzero(month == m) for m in np.unique(month)]
    for _ in range(draws):
        i = np.concatenate([rng.choice(g, len(g)) for g in groups])
        fa, fb = (y[i][called(s[i], month[i])].sum() for s in (a, b))
        out.append(fa / fb - 1)
    return np.percentile(out, [2.5, 97.5])
