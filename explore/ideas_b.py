"""Ideas 10 to 15: learn inside the type, blends, forest, finer rule, words of the type name, everything together."""
import pickle
from ideas_a import *
from scipy.sparse import csr_matrix, hstack
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingRegressor
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SMALL = ["channel", "group_desc", "timing"]
INSIDE = NUMBERS + FLAGS + LOAD


def logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def type_without_self(xp, yp):
    """Type share for a training row, its own answer left out, so the row does not see itself."""
    g = pd.DataFrame({"k": xp.sr_type_desc.to_numpy(), "u": yp}).groupby("k").u
    return ((g.transform("sum") - yp + PULL * yp.mean()) / (g.transform("size") - 1 + PULL)).to_numpy()


def residual_trees(xp, yp, new):
    """Trees learn only what the type share leaves unexplained, then add it to the type share."""
    prep = make_column_transformer((OrdinalEncoder(min_frequency=20, handle_unknown="use_encoded_value", unknown_value=-1), SMALL), ("passthrough", INSIDE)).fit(xp)
    a, b, out = prep.transform(xp), prep.transform(new), 0
    for seed in SEEDS:
        m = HistGradientBoostingRegressor(learning_rate=0.03, max_iter=200, max_leaf_nodes=8, min_samples_leaf=150, l2_regularization=5.0,
                                          early_stopping=True, categorical_features=[0, 1, 2], random_state=seed)
        out = out + m.fit(a, yp - type_without_self(xp, yp)).predict(b)
    return by_type(xp, yp, new) + out / len(SEEDS)


def pairs_inside(xp, yp, new, each=12):
    """Logistic regression on differences between an unhappy and a happy request of the same type, added to the type share."""
    prep = make_column_transformer((OneHotEncoder(min_frequency=50, handle_unknown="infrequent_if_exist", sparse_output=False), ["channel"]), (StandardScaler(), INSIDE)).fit(xp)
    a, rng, diff = prep.transform(xp), np.random.default_rng(311), []
    for i in pd.Series(range(len(yp))).groupby(xp.sr_type_desc.to_numpy()).indices.values():
        bad, good = i[yp[i] == 1], i[yp[i] == 0]
        if len(bad) and len(good):
            diff.append(a[np.repeat(bad, each)] - a[rng.choice(good, len(bad) * each)])
    diff = np.vstack(diff)
    sign = rng.choice([-1, 1], len(diff))
    w = LogisticRegression(alpha=100, fit_intercept=False, max_iter=2000).fit(diff * sign[:, None], (sign > 0) * 1).coef_[0]
    return logit(by_type(xp, yp, new)) + (prep.transform(new) - a.mean(0)) @ w


def forest(xp, yp, new):
    """Extra trees with the type given as its past share, large leaves."""
    cols = NUMBERS + ["share"]
    a, b = xp.assign(share=type_without_self(xp, yp)), new.assign(share=by_type(xp, yp, new))
    for c in ("web", "app"):
        a[c], b[c] = (a.channel == c) * 1, (b.channel == c) * 1
    cols += ["web", "app"]
    m = ExtraTreesClassifier(800, min_samples_leaf=15, max_features=0.5, n_jobs=-1, random_state=311).fit(a[cols], yp)
    return m.predict_proba(b[cols])[:, 1]


def finer_rule(xp, yp, new):
    """Spreadsheet rule in three steps: type, then type and channel, then type, channel and timing, each pulled towards the step before."""
    pa, pb = by_type(xp, yp, xp), by_type(xp, yp, new)
    ka, kb = xp.sr_type_desc, new.sr_type_desc
    for c in ("channel", "timing"):
        ka, kb = ka + "|" + xp[c], kb + "|" + new[c]
        s = share(ka, yp, pa)
        pa, pb = ka.map(s).to_numpy(), kb.map(s).fillna(pd.Series(pb, new.index)).to_numpy()
    return pb


def type_words(xp, yp, new):
    """Logistic regression on the words of the type name, the type, the team and the numbers, so that rare types share what they have in common."""
    v = CountVectorizer(min_df=10, binary=True, token_pattern=r"[A-Za-z]{2,}").fit(xp.sr_type_desc)
    o = OneHotEncoder(min_frequency=20, handle_unknown="infrequent_if_exist").fit(xp[["sr_type_desc", "group_desc", "channel", "timing"]])
    sc = StandardScaler().fit(xp[NUMBERS])

    def m(t):
        return hstack([v.transform(t.sr_type_desc), o.transform(t[["sr_type_desc", "group_desc", "channel", "timing"]]), csr_matrix(0.3 * sc.transform(t[NUMBERS]))]).tocsr()
    return LogisticRegression(alpha=1 / 0.3, max_iter=3000).fit(m(xp), yp).predict_proba(m(new))[:, 1]


if __name__ == "__main__":
    runs = pickle.load(open(ROOT / "explore/scores/a.pkl", "rb"))
    rule = {False: walk(by_type), True: walk(by_type, True)}
    new = {}
    for m in (False, True):
        t = runs["0 trees unchanged", m]
        new["10a type share + trees on the residual", m] = walk(residual_trees, m, z)
        new["10b type share + pairs inside the type", m] = walk(pairs_inside, m, z)
        new["11 blend, half rule half trees (logit)", m] = (logit(rule[m]) + logit(t)) / 2
        new["12 extra trees, type as its share", m] = walk(forest, m, z)
        new["13 finer rule: type, channel, timing", m] = walk(finer_rule, m, z)
        new["14 linear with words of the type name", m] = walk(type_words, m, z)
        new["15a average of trees, forest, words, residual", m] = np.mean([logit(s) for s in (t, new["12 extra trees, type as its share", m], new["14 linear with words of the type name", m], new["10a type share + trees on the residual", m])], 0)
    new["15b [N] one model with every new feature", True] = walk(gbt(extra=FLAGS + LOAD + NEAR + PAST + ["place_share"]), True, z)
    pickle.dump(runs | new, open(ROOT / "explore/scores/b.pkl", "wb"))
    t = pd.DataFrame([{"refresh": "monthly" if m else "static"} | line(n, s, rule[m]) for (n, m), s in new.items()])
    print(t.sort_values(["refresh", "idea"]).to_string(index=False))
