"""How much the headline moves for reasons that are not skill: order of equal scores, seed of the trees."""
from harness import *
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import OrdinalEncoder
from score import NUMBERS, WORDS

for monthly in (False, True):
    r = walk(by_type, monthly)
    print("rule 2", "monthly" if monthly else "static", found(r), found(r).sum(), "ties mean/sd/min/max", np.round(found_ties(r), 1))
for monthly in (False, True):
    t = walk(trees, monthly)
    print("trees", "monthly" if monthly else "static", found(t), found(t).sum(), "ties", np.round(found_ties(t, 50), 1))


def seeded(xp, yp, new, seed):
    prep = make_column_transformer((OrdinalEncoder(min_frequency=20, handle_unknown="use_encoded_value", unknown_value=-1), WORDS), ("passthrough", NUMBERS)).fit(xp)
    m = HistGradientBoostingClassifier(learning_rate=0.05, max_iter=250, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0,
                                       categorical_features=list(range(4)), random_state=seed)
    return m.fit(prep.transform(xp), yp).predict_proba(prep.transform(new))[:, 1]


f = [found(walk(seeded, seed=s)) for s in range(12)]
print("trees static, 12 seeds:", sorted(int(a.sum()) for a in f), "mean", np.mean(f, 0).round(1), np.sum(f, 1).mean().round(1))
