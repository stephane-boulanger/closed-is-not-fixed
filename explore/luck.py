"""Fair AI test: how often would luck alone win? Simulated answers only: of the 480 new residents, only the types of request are used."""
import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from odds import new_people
from prepare import first_ai_test
from residents import LEVELS, answers, past, people

RUNS, N, DRAWS = 1500, 480, range(2000)
d = answers()
kind, names = pd.factorize(new_people(d).kind, sort=True)
unhappy = past(d)[1][LEVELS[2:]].sum(axis=1)[names].to_numpy()[kind]
truth = (unhappy - unhappy.mean()) / unhappy.std()

# Do two sets of instructions see the types alike? The two earlier AI tests: chances (400 residents) and four levels (240)
first = first_ai_test(pd.read_csv("data/work/learn.csv", dtype=str)).assign(id=range(1, 401)).merge(pd.read_csv("residents/first-test.csv"), on="id").merge(d[["sr_number", "kind"]], on="sr_number")
second = people(d).assign(level=[LEVELS.index(r["overall"]) for r in json.load(open("residents/answers.json"))["blind"]])
both = pd.concat([first.groupby("kind").chance.agg(["mean", "size"]), second.groupby("kind")["level"].agg(["mean", "size"])], axis=1).dropna().to_numpy()
c = np.cov(both[:, 0], both[:, 2], aweights=np.sqrt(both[:, 1] * both[:, 3]))
print(f"earlier tests: correlation of the averages of {len(both)} types {c[0, 1] / np.sqrt(c[0, 0] * c[1, 1]):.2f}")

times = lambda size: np.stack([np.bincount(np.random.default_rng(i).integers(0, size, size), minlength=size) for i in DRAWS]).astype(np.float32)
BY_RESIDENT, BY_TYPE = times(N), times(len(names))[:, kind]


def ahead(y, a, b):
    """B minus A (AUC), and the two 95 % intervals."""
    wins = lambda s: (s[y][:, None] > s[~y]) + .5 * (s[y][:, None] == s[~y])
    gap = (wins(b) - wins(a)).astype(np.float32)
    ranges = lambda w: np.percentile(((w[:, y] @ gap) * w[:, ~y]).sum(1) / (w[:, y].sum(1) * w[:, ~y].sum(1)), [2.5, 97.5])
    return (gap.mean(), *(ranges(w) for w in (BY_RESIDENT, BY_TYPE))) if abs(gap.mean()) >= .05 else (gap.mean(),)


def score(rng, skill, alike, shared, noise, cuts):
    """An opinion on each type, partly right, partly shared by A and B; noise per resident; a small mood per agent; then the scale of the answer."""
    part = (alike - skill ** 2) / (1 - skill ** 2)
    own = np.sqrt(part) * shared + np.sqrt(1 - part) * rng.normal(size=len(names))
    s = skill * truth + np.sqrt(1 - skill ** 2) * own[kind] + np.sqrt(.5) * (noise + rng.normal(size=N)) + .05 * rng.normal(size=8).repeat(60)
    return np.digitize(s, np.quantile(s, cuts))


for case, (skill, alike, gain) in enumerate([(.4, 1, 0), (.4, .94, 0), (.4, .82, 0), (.7, .94, 0), (.7, .82, 0), (.4, .94, .3), (.4, .94, .5), (.4, .82, .5)]):
    rng, won, lead = np.random.default_rng(case), np.zeros(4), 0
    for _ in range(RUNS):
        y, shared, noise = rng.random(N) < unhappy, rng.normal(size=len(names)), rng.normal(size=N)
        got = ahead(y, score(rng, skill, alike, shared, noise, [.31, .62, .86]), score(rng, skill + gain, alike, shared, noise, np.linspace(.04, .96, 24)))
        lead += got[0] / RUNS
        if len(got) == 3:
            up, one, two = got[0] > 0, *((r[0] > 0) if got[0] > 0 else (r[1] < 0) for r in got[1:])
            won += [up and one, up and one and two, not up and one, not up and one and two]
    print(f"skill {skill}, alike {alike}, extra skill of B {gain}: B leads by {lead:.3f} on average, B wins {won[0] / RUNS:.1%}, with the interval over types {won[1] / RUNS:.1%}; A wins {won[2] / RUNS:.1%}, {won[3] / RUNS:.1%}", flush=True)
