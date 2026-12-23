"""One idea tried after the exam: can AI answers stretch a small number of real ones? Both ways missed their mark.

1. As extra answers. With many AI answers next to a few real ones, the gain is at most r2 / (1 - r2), where r is
   the correlation between the AI answer and the real one ("prediction-powered" estimate).
2. As a starting point for the simple list: a few real answers per type, pulled towards the AI's average for that type.
"""
import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from odds import auc
from prepare import first_ai_test
from residents import PAST_END, answers, past, people

rng = np.random.default_rng(0)
middle = lambda v, how: "{} to {}".format(*(how.format(x) for x in np.percentile(v, [2.5, 97.5])))


def gain(ai, real):
    r2 = np.corrcoef(ai, real)[0, 1] ** 2
    return 100 * r2 / (1 - r2)


def extra(name, ai, real):
    draws = [gain(ai[i], real[i]) for i in rng.integers(0, len(real), (4000, len(real)))]
    print(f"{name:42} {len(real)} people: {gain(ai, real):4.1f}% more answers ({middle(draws, '{:.1f}')})")


d = answers()
who, given = people(d), json.load(open("residents/answers.json"))
real = (who.fixed == "No").to_numpy(float)
for name, rows in given.items():
    extra(f"AI resident, {name}, 'not fixed'", np.array([r["fixed"] == "No" for r in rows], float), real)
extra("no AI, past share of the type", 1 - past(d)[0].yes[who.kind].to_numpy(), real)

d = pd.read_csv("data/work/learn.csv", dtype=str).assign(bad=lambda t: t.unhappy.astype(int))
old, now = d[d.date_closed < PAST_END], first_ai_test(d)
ai = pd.read_csv("residents/first-test.csv").set_index("id").chance.loc[range(1, 401)].to_numpy() / 100
sad = now.bad.to_numpy() == 1
names, kind = np.unique(now.sr_type_desc, return_inverse=True)
pools = [old.bad[old.sr_type_desc == n].to_numpy() for n in names]
extra("first AI test, chance of being unhappy", ai, sad.astype(float))
usual = np.array([p.mean() if len(p) else old.bad.mean() for p in pools])
extra("no AI, past share of the type", usual[kind], sad.astype(float))

says = np.array([ai[kind == i].mean() for i in range(len(names))])
for k in (1, 2, 3, 5):
    lead, by_luck = [], []
    for _ in range(300):
        n = np.array([min(k, len(p)) for p in pools])
        bad = np.array([rng.choice(p, m, replace=False).sum() if m else 0 for p, m in zip(pools, n)])
        alone, mixed = (((bad + 20 * start) / (n + 20))[kind] for start in (bad.sum() / n.sum(), says))
        i = rng.integers(0, len(sad), len(sad))
        lead.append(auc(mixed, sad) - auc(alone, sad))
        by_luck.append(auc(mixed[i], sad[i]) - auc(alone[i], sad[i]))
    likely = middle(by_luck, "{:+.3f}")
    print(f"real answers per type: {k}. The AI start adds {np.mean(lead):+.3f} to the AUC ({likely})")
