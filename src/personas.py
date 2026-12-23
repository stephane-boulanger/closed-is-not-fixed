"""Score the AI residents on the same 400 requests as the rule and the model."""

import json

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from measure import auc_inside
from prepare import first_ai_test
from score import by_type, facts, trees

d = pd.read_csv("data/work/learn.csv", dtype=str)
past = d[d.date_closed < "2021-01-30"]
now = (
    first_ai_test(d)
    .assign(id=range(1, 401))
    .merge(pd.read_csv("residents/first-test.csv"), on="id", validate="1:1")
)
x, y, new, truth = (
    facts(past),
    past.unhappy.astype(int).to_numpy(),
    facts(now),
    now.unhappy.astype(int).to_numpy(),
)
who = {
    "rule, type": by_type(x, y, new),
    "model, trees": trees(x, y, new),
    "AI residents": now.chance.astype(float).to_numpy() / 100,
}
print(f"{len(now)} requests, {truth.mean():.1%} unhappy")
draw = [np.random.default_rng(i).integers(0, len(now), len(now)) for i in range(2000)]
for name, s in who.items():
    a = [roc_auc_score(truth[i], s[i]) for i in draw]
    print(
        f"{name:13} AUC {roc_auc_score(truth, s):.3f} [{np.percentile(a, 2.5):.3f}, {np.percentile(a, 97.5):.3f}]"
        f"  same type {auc_inside(s, truth, new.sr_type_desc):.3f}"
        f"  says {s.mean():.1%} unhappy  top 40: {truth[np.argsort(-s, kind='stable')[:40]].sum()}"
    )
diff = [
    roc_auc_score(truth[i], who["rule, type"][i]) - roc_auc_score(truth[i], who["AI residents"][i])
    for i in draw
]
top = {name: int(truth[np.argsort(-s, kind="stable")[:40]].sum()) for name, s in who.items()}
json.dump(
    {
        "top40": top,
        "chance": round(40 * truth.mean(), 1),
        "unhappy": truth.mean(),
        "ai_says": who["AI residents"].mean(),
    },
    open("page/calls.json", "w"),
)
print("rule minus AI residents, 95 %:", np.percentile(diff, [2.5, 97.5]).round(3))
