"""Intervals, placebo columns, and AUC inside type and month for the runs that matter. Needs the scores saved by ideas_b.py."""
import pickle
from ideas_b import *

runs = pickle.load(open(ROOT / "explore/scores/b.pkl", "rb"))
rule = {m: walk(by_type, m) for m in (False, True)}
print("fix check, idea 10b and 14 static:", found(walk(pairs_inside, False, z)).sum(), found(walk(type_words, False, z)).sum())
daily = np.where(test, p_type, np.nan)
print("rule 2 refreshed every day:", found(daily), found(daily).sum())
print("rule, mean over tie orders: static", np.round(found_ties(rule[False])[0], 1), "monthly", np.round(found_ties(rule[True])[0], 1))


def paired(a, b, draws=2000):
    """Resample requests within each month, equal scores in random order; share gained by a over b."""
    rng, out = np.random.default_rng(311), []
    rows = np.flatnonzero(test)
    groups = [rows[month[rows] == m] for m in np.unique(month[rows])]
    for _ in range(draws):
        fa = fb = 0
        for g in groups:
            i = rng.choice(g, len(g))
            k = int(np.ceil(0.1 * len(i) - 1e-9))
            tie = rng.random(len(i))
            fa += y[i[np.lexsort((tie, -a[i]))[:k]]].sum()
            fb += y[i[np.lexsort((tie, -b[i]))[:k]]].sum()
        out.append(fa / fb - 1)
    out = 100 * np.array(out)
    lo, hi = np.percentile(out, [2.5, 97.5])
    return f"mean {out.mean():+.1f} %  95 % [{lo:+.1f}, {hi:+.1f}]  draws at +10 % or more: {(out >= 10).mean():.1%}"


T, BEST = "0 trees unchanged", "3 trees + recent shares per type, team, city"
print("trees static  vs rule static :", paired(runs[T, False], rule[False]))
print("trees monthly vs rule monthly:", paired(runs[T, True], rule[True]))
print("idea 3        vs rule monthly:", paired(runs[BEST, True], rule[True]))
print("idea 3        vs trees monthly:", paired(runs[BEST, True], runs[T, True]))
print("trees monthly vs trees static :", paired(runs[T, True], runs[T, False]))

cell = np.char.add(np.char.add(kind.astype(str), "|"), month.astype(str))
for (n, m), s in runs.items():
    if m:
        print(f"AUC inside type and month  {np.mean([auc_inside(s[window == k], y[window == k], cell[window == k]) for k in range(4)]):.3f}  {n}")

fake = []
for r in range(12):
    v = z.assign(**{f"r{j}": np.random.default_rng(100 * r + j).normal(size=len(z)) for j in range(5)})
    fake.append(found(walk(gbt(extra=[f"r{j}" for j in range(5)]), False, v)).sum())
print("placebo: static trees + 5 random columns, 12 draws:", sorted(map(int, fake)), "against", found(runs[T, False]).sum())
