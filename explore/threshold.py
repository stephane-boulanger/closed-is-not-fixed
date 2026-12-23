"""Is "1,000 answers" steady? The lead of the simple list over the better AI, types drawn again, with many more draws.

The saved result uses 2,000 draws. Here: the same bound for 200 other seeds, then once with 400,000 draws.
"""
import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from odds import in_a_row
from residents import LEVELS, answers
from score import share

p = pd.DataFrame(json.load(open("residents/odds-score.json"))["people"])
odds = pd.DataFrame(json.load(open("residents/odds-answers.json"))["B"]).chance.to_numpy()
sad, (names, kind) = p.overall.isin(LEVELS[2:]).to_numpy(), np.unique(p.kind, return_inverse=True)
one = np.eye(len(names))[kind]  # a line per resident, a column per type
by_type = lambda table: one[sad].T @ table @ one[~sad]  # pairs added up per type, so that drawing types is quick
pairs = lambda s: by_type((s[sad][:, None] > s[~sad]) + 0.5 * (s[sad][:, None] == s[~sad]))
size = np.outer(one[sad].sum(axis=0), one[~sad].sum(axis=0))
kinds, unhappy = in_a_row(answers())


def low(lead, draws, seed):
    w = np.random.default_rng(seed).multinomial(len(names), np.full(len(names), 1 / len(names)), size=draws).astype(float)
    return np.percentile(((w @ lead) * w).sum(axis=1) / ((w @ size) * w).sum(axis=1), 2.5)


for n in (500, 1000, 2000, 3000):
    lists = []
    for k in np.linspace(0, len(kinds) - n, 200).astype(int):
        u = unhappy[k : k + n]
        lists.append(pairs(p.kind.map(share(kinds[k : k + n], u, u.mean())).fillna(u.mean()).to_numpy()))
    lead = np.mean(lists, axis=0) - pairs(odds)
    above = np.mean([low(lead, 2000, 10_000 + i) > 0 for i in range(200)])
    print(f"{n:5} answers: lead {lead.sum() / size.sum():.3f}, lower bound above zero for {above:.0%} of 200 seeds, with 400,000 draws {low(lead, 400_000, 5):.4f}")
