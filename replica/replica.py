"""Independent replica of the rolling-window rehearsal, written from PROTOCOL.md only.

Run from anywhere: python replica/replica.py  -> writes replica/numbers.csv
Add --variants to print how the rules move under other readings of the protocol.

Choices the protocol leaves open:
- contradictory = two different overall answers (4 levels) for one request number, blanks ignored
- trained on "at least 30 days earlier" = closed on or before window start minus 30 days
- request type = the code sr_type; Rule 3 has four timing classes and 20 pseudo-answers as well
- equal scores: found10 is the exact average over all orders of the tied requests, so no order
  is favoured; 50 random orders give the spread, and file order is shown beside it
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "data" / "raw" / "survey.csv"
WINDOWS = ["2019-09-01", "2020-03-01", "2020-09-01", "2021-03-01"]
UNHAPPY = {"Unsatisfied", "Very Unsatisfied"}
PSEUDO = 20
ORDERS = 50
CATS = ["sr_type", "group_desc", "dept_name", "user_id"]


def load():
    d = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    d["closed"] = pd.to_datetime(d["date_closed"])
    d = d[d["closed"] < "2021-10-01"].copy()  # exam year leaves memory here
    log = {"closed before 2021-10-01": len(d)}
    d = d[d["closed"] >= "2015-10-01"]
    d = d[d["csr_svy_ovall_satisfied"] != ""]
    log["with an overall answer"] = len(d)
    levels = d.groupby("sr_number")["csr_svy_ovall_satisfied"].transform("nunique")
    log["requests dropped as contradictory"] = d.loc[levels > 1, "sr_number"].nunique()
    d = d[levels == 1].drop_duplicates("sr_number", keep="first").reset_index(drop=True)
    log["one row per request"] = len(d)

    d["y"] = d["csr_svy_ovall_satisfied"].isin(UNHAPPY).astype(int)
    created = pd.to_datetime(d["date_created"])
    planned_end = pd.to_datetime(d["planned_end_date"])
    d["late"] = (d["closed"] - planned_end).dt.days
    d["duration"] = (d["closed"] - created).dt.days
    d["planned_days"] = pd.to_numeric(d["planned_completion_days"])
    d["start_hours"] = pd.to_numeric(d["planned_hours_tostart_response"])
    d["hour"] = pd.to_datetime(d["time_received"], format="%I:%M %p").dt.hour
    d["dow_created"] = created.dt.dayofweek
    d["dow_closed"] = d["closed"].dt.dayofweek
    d["month_closed"] = d["closed"].dt.month
    d["t"] = (d["closed"] - pd.Timestamp("2015-10-01")).dt.days / 365.25
    return d, log


def timing(late, classes=4):
    if classes == 4:  # more than 14 days early / early / on time / late
        return np.select([late < -14, late < 0, late == 0], [0, 1, 2], 3)
    return np.select([late < -14, late < 0], [0, 1], 2)


def shrink(train_keys, y, test_keys, prior_train, prior_test):
    """(unhappy + 20 * prior) / (answers + 20), prior given per row."""
    g = y.groupby(train_keys).agg(["sum", "count"])
    k = test_keys.map(g["sum"]).fillna(0).to_numpy(float)
    n = test_keys.map(g["count"]).fillna(0).to_numpy(float)
    return (k + PSEUDO * prior_test) / (n + PSEUDO)


def rule_scores(tr, te, key="sr_type", classes=4):
    mean = tr["y"].mean()
    r2 = shrink(tr[key], tr["y"], te[key], None, np.full(len(te), mean))
    ktr = tr[key] + "|" + pd.Series(timing(tr["late"], classes), tr.index).astype(str)
    kte = te[key] + "|" + pd.Series(timing(te["late"], classes), te.index).astype(str)
    r3 = shrink(ktr, tr["y"], kte, None, r2)
    return {"rule 1 lateness": te["late"].to_numpy(float), "rule 2 type": r2, "rule 3 type+timing": r3}


def features(d):
    x = d[CATS].copy()
    slog = lambda s: np.sign(s) * np.log1p(np.abs(s))
    x["late_log"], x["duration_log"] = slog(d["late"]), slog(d["duration"])
    x["planned_log"], x["start_log"] = np.log1p(d["planned_days"]), np.log1p(d["start_hours"])
    x["share_of_plan"] = np.clip(d["duration"] / d["planned_days"].clip(lower=1), 0, 5)
    x["is_late"], x["same_day"] = (d["late"] > 0).astype(int), (d["duration"] <= 0).astype(int)
    for c in ["hour", "dow_created", "dow_closed", "month_closed", "t"]:
        x[c] = d[c]
    x["type_timing"] = d["sr_type"] + "|" + pd.Series(timing(d["late"]), d.index).astype(str)
    return x


def model_scores(tr, te):
    """Settings fixed beforehand, not tuned on the windows."""
    xtr, xte = features(tr), features(te)
    cats = CATS + ["type_timing"]
    nums = [c for c in xtr if c not in cats]
    logit = make_pipeline(
        ColumnTransformer([("c", OneHotEncoder(min_frequency=20, handle_unknown="infrequent_if_exist"), cats),
                           ("n", StandardScaler(), nums)]),
        LogisticRegression(C=0.3, max_iter=3000))
    trees = make_pipeline(
        ColumnTransformer([("c", OrdinalEncoder(min_frequency=20, handle_unknown="use_encoded_value", unknown_value=-1), CATS),
                           ("n", "passthrough", nums)]),
        HistGradientBoostingClassifier(learning_rate=0.05, max_iter=250, max_leaf_nodes=15, min_samples_leaf=40,
                                       l2_regularization=1.0, early_stopping=False, random_state=0,
                                       categorical_features=list(range(len(CATS)))))
    return {n: m.fit(xtr, tr["y"]).predict_proba(xte)[:, 1]
            for n, m in [("model 1 logistic", logit), ("model 2 trees", trees)]}


def calls_for(n):
    return (n + 9) // 10  # 10 % rounded up, in whole numbers


def exact_found(score, y, month):
    """Average number found over every order of the tied requests."""
    s = pd.Series(np.round(score, 12))
    total = 0.0
    for _, i in s.groupby(month).groups.items():
        left = calls_for(len(i))
        g = pd.DataFrame({"s": s[i], "y": y[i]}).groupby("s")["y"].agg(["sum", "count"]).sort_index(ascending=False)
        for k, n in g.itertuples(index=False):
            take = min(left, n)
            total += k * take / n
            left -= take
            if left == 0:
                break
    return total


def ordered_found(score, y, month, tie):
    s = np.round(score, 12)
    total = 0
    for m in np.unique(month):
        i = np.flatnonzero(month == m)
        o = i[np.lexsort((tie[i], -s[i]))]
        total += y[o[:calls_for(len(i))]].sum()
    return int(total)


def windows(d, inclusive=True):
    for w in WINDOWS:
        a = pd.Timestamp(w)
        cut = a - pd.Timedelta(days=30)
        tr = d[d["closed"] <= cut] if inclusive else d[d["closed"] < cut]
        te = d[(d["closed"] >= a) & (d["closed"] < a + pd.DateOffset(months=6))].reset_index(drop=True)
        yield w, tr, te


def run(d):
    rows, spread = [], {}
    for w, tr, te in windows(d):
        y, month = te["y"].to_numpy(), te["closed"].dt.strftime("%Y-%m").to_numpy()
        sizes = te.groupby(month)["y"].agg(["count", "mean"])
        calls = int(sum(calls_for(n) for n in sizes["count"]))
        base = {"window": w, "train": len(tr), "n": len(te), "unhappy": int(y.sum()), "calls": calls}
        chance = sum(calls_for(n) * m for n, m in sizes.itertuples(index=False))
        rows.append({**base, "who": "chance", "found10": chance, "auc": 0.5})
        ties = [np.random.default_rng(seed).permutation(len(te)) for seed in range(ORDERS)]
        for who, s in {**rule_scores(tr, te), **model_scores(tr, te)}.items():
            f = np.array([ordered_found(s, y, month, t) for t in ties])
            spread.setdefault(who, []).append(f)
            rows.append({**base, "who": who, "found10": exact_found(s, y, month), "auc": roc_auc_score(y, np.round(s, 12)),
                         "orders_min": f.min(), "orders_mean": f.mean(), "orders_max": f.max(),
                         "file_order": ordered_found(s, y, month, np.arange(len(te)))})
    r = pd.DataFrame(rows)
    tot = r.groupby("who", sort=False)[["n", "unhappy", "calls", "found10", "file_order"]].sum().reset_index()
    for who, f in spread.items():
        t = np.sum(f, axis=0)
        tot.loc[tot["who"] == who, ["orders_min", "orders_mean", "orders_max"]] = [t.min(), t.mean(), t.max()]
    tot["window"] = "all four"
    out = pd.concat([r, tot], ignore_index=True)
    cols = ["window", "who", "train", "n", "unhappy", "calls", "found10", "auc", "orders_min", "orders_mean", "orders_max", "file_order"]
    out.loc[out["who"] == "chance", ["file_order"]] = np.nan
    return out[cols]


def variants(d):
    print("\nRules, total of four windows (exact average over ties), other readings:")
    for name, kw in {"as chosen": {}, "type = description": {"key": "sr_type_desc"}, "three timing classes": {"classes": 3},
                     "gap strictly over 30 days": {"inclusive": False}}.items():
        kw = dict(kw)
        inc = kw.pop("inclusive", True)
        t = {}
        for _, tr, te in windows(d, inc):
            y, month = te["y"].to_numpy(), te["closed"].dt.strftime("%Y-%m").to_numpy()
            for who, s in rule_scores(tr, te, **kw).items():
                t[who] = t.get(who, 0) + exact_found(s, y, month)
        print(f"  {name:28s}", {k: round(v, 1) for k, v in t.items()})


if __name__ == "__main__":
    data, log = load()
    print(log, "| unhappy share", round(data["y"].mean(), 4))
    res = run(data)
    res.round(4).to_csv(HERE / "numbers.csv", index=False)
    print(res.round(3).to_string(index=False))
    if "--variants" in sys.argv:
        variants(data)
