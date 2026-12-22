"""Ideas 1 to 9: refresh, recency, past shares, workload, closure flags, neighborhood, recent years, weights."""
import pickle
from harness import *
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import OrdinalEncoder
from score import NUMBERS, WORDS

SEEDS = range(5)


def gbt(words=WORDS, extra=(), years=None, half_life=None, seeds=SEEDS):
    """Same trees as src/score.py, scores averaged over five seeds so that a lucky seed is not taken for an idea."""
    def learn(xp, yp, new):
        cols, keep, weight = NUMBERS + list(extra), np.ones(len(xp), bool), None
        age = (closed[xp.index].max() - closed[xp.index]).dt.days.to_numpy()
        if years:
            keep = age < 365 * years
        if half_life:
            weight = 0.5 ** (age / half_life)
        xp, yp = xp[keep], yp[keep]
        prep = make_column_transformer((OrdinalEncoder(min_frequency=20, handle_unknown="use_encoded_value", unknown_value=-1), words), ("passthrough", cols)).fit(xp)
        a, b, out = prep.transform(xp), prep.transform(new), 0
        for seed in seeds:
            m = HistGradientBoostingClassifier(learning_rate=0.05, max_iter=250, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0,
                                               categorical_features=list(range(len(words))), random_state=seed)
            out = out + m.fit(a, yp, sample_weight=weight).predict_proba(b)[:, 1]
        return out / len(seeds)
    return learn


def recent_type(half_life):
    """Rule 2 where an old answer weighs less."""
    def learn(xp, yp, new):
        w = 0.5 ** ((closed[xp.index].max() - closed[xp.index]).dt.days.to_numpy() / half_life)
        g = pd.DataFrame({"k": xp.sr_type_desc.to_numpy(), "w": w, "wu": w * yp}).groupby("k").sum()
        p = yp.mean()
        return new.sr_type_desc.map((g.wu + PULL * p) / (g.w + PULL)).fillna(p).to_numpy()
    return learn


z = x.copy()
prior_s, prior_n = asof(np.zeros(len(y)))
p0 = np.where(prior_n > 0, prior_s / np.maximum(prior_n, 1), 0.33)
base_s, base_n = asof(z.sr_type_desc)
p_type = (base_s + PULL * p0) / (base_n + PULL)
PAST = []
for name, key in {"type": z.sr_type_desc, "team": z.group_desc, "all": np.zeros(len(y))}.items():
    for back in (60, 180, 365):
        s, n = asof(key, back)
        prior = {"type": p_type, "team": p0, "all": p0}[name]
        z[f"{name}_{back}"] = (s + PULL * prior) / (n + PULL)
        PAST.append(f"{name}_{back}")
z["type_ever"] = p_type
PAST.append("type_ever")
day = closed.dt.strftime("%Y-%m-%d")
LOAD = ["same_day_team", "same_day_all", "week_team", "backlog_ratio"]
z["same_day_team"] = z.groupby([z.group_desc, day]).hour.transform("size")
z["same_day_all"] = z.groupby(day).hour.transform("size")


def trailing(keys, back):
    """Requests of the same key closed in the `back` days up to and including the closing day."""
    t, out = closed.to_numpy().astype("datetime64[D]").astype(int), np.zeros(len(y))
    for i in pd.Series(range(len(y))).groupby(np.asarray(keys)).indices.values():
        i = i[np.argsort(t[i], kind="stable")]
        out[i] = np.searchsorted(t[i], t[i], side="right") - np.searchsorted(t[i], t[i] - back, side="right")
    return out


z["week_team"] = trailing(z.group_desc, 7)
z["backlog_ratio"] = z.week_team / (trailing(z.group_desc, 90) / 90 * 7)
FLAGS = ["same_day", "last_day", "day_after_plan", "used_share", "far_early"]
open_days = (closed - made).dt.days
z["same_day"], z["last_day"], z["day_after_plan"] = (open_days <= 0) * 1, (z.days_past_plan == 0) * 1, (z.days_past_plan == 1) * 1
z["used_share"] = open_days / z.planned_days.clip(lower=1)
z["far_early"] = ((z.used_share < 0.1) & (z.planned_days >= 7)) * 1
place = z.neighborhood + "|" + z.sr_type_desc
NEAR = ["days_since_similar", "similar_90"]
z["days_since_similar"] = closed.groupby(place).diff().dt.days.fillna(9999)
z["similar_90"] = trailing(place, 90)
s, n = asof(place)
z["place_share"] = (s + PULL * p_type) / (n + PULL)

if __name__ == "__main__":
    rule = {False: walk(by_type), True: walk(by_type, True)}
    runs = {}

    def go(name, learn, monthly):
        runs[name, monthly] = walk(learn, monthly, z)

    for m in (False, True):
        go("0 trees unchanged", gbt(), m)
    go("1 rule 2 refreshed monthly (vs static)", by_type, True)
    for h in (180, 365, 730):
        for m in (False, True):
            go(f"2 rule, recent answers weigh more, half-life {h} d", recent_type(h), m)
    go("3 trees + recent shares per type, team, city", gbt(extra=PAST), True)
    go("4 [N] rule, type by neighborhood", lambda a, b, c: c.place_share.to_numpy(), True)
    go("4 [N] trees + type by neighborhood share", gbt(extra=["place_share"]), True)
    for m in (False, True):
        go("5 trees + workload", gbt(extra=LOAD), m)
        go("6 trees + closure flags", gbt(extra=FLAGS), m)
        go("7 [N] trees + time since similar nearby", gbt(extra=NEAR), m)
        for k in (2, 3):
            go(f"8 trees, last {k} years only", gbt(years=k), m)
        go("9 trees, half-life 2 years", gbt(half_life=730), m)
    pickle.dump(runs, open(ROOT / "explore/scores/a.pkl", "wb"))
    t = pd.DataFrame([{"refresh": "monthly" if m else "static"} | line(n, s, rule[m and not n.startswith("1 ")]) for (n, m), s in runs.items()])
    print(t.sort_values(["refresh", "idea"]).to_string(index=False))
