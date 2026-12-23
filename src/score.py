"""Rules and models. Each one learns from past requests and returns a score: higher means call first."""

import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

WORDS = ["sr_type_desc", "group_desc", "dept_name", "channel"]
NUMBERS = [
    "days_open",
    "days_past_plan",
    "planned_days",
    "planned_hours",
    "hour",
    "weekday_in",
    "weekday_out",
    "month_in",
]
PULL = 20  # pseudo-answers that pull a rare type towards the average


def facts(d):
    made, closed, plan = (pd.to_datetime(d[c]) for c in ["date_created", "date_closed", "planned_end_date"])
    x = d[["sr_type_desc", "group_desc", "dept_name", "neighborhood"]].fillna("unknown").copy()
    x["channel"] = d.user_id.map(
        {"CCSRWEB": "web", "CSRWEB": "web", "MOBILE": "app", "CAGISMOB": "app"}
    ).fillna("unknown")
    x["days_open"] = np.log1p((closed - made).dt.days.clip(lower=0))
    x["days_past_plan"] = (closed - plan).dt.days
    x["planned_days"] = pd.to_numeric(d.planned_completion_days)
    x["planned_hours"] = pd.to_numeric(d.planned_hours_tostart_response)
    x["hour"] = pd.to_datetime(d.time_received, format="%I:%M %p", errors="coerce").dt.hour.fillna(12)
    x["weekday_in"], x["weekday_out"], x["month_in"] = (
        made.dt.day_of_week,
        closed.dt.day_of_week,
        made.dt.month,
    )
    x["timing"] = pd.cut(
        x.days_past_plan, [-1e9, -15, -1, 1e9], labels=["very early", "early", "on time or late"]
    ).astype(str)
    return x


def share(keys, unhappy, prior):
    """Share of unhappy answers per key, pulled towards a prior."""
    g = pd.DataFrame({"k": keys, "u": unhappy, "p": prior}).groupby("k")
    return (g.u.sum() + PULL * g.p.first()) / (g.u.size() + PULL)


def lateness(x, y, new):
    return new.days_past_plan.to_numpy(float)


def by_type(x, y, new):
    return new.sr_type_desc.map(share(x.sr_type_desc, y, y.mean())).fillna(y.mean()).to_numpy()


def by_type_and_timing(x, y, new):
    fine = share(x.sr_type_desc + "|" + x.timing, y, by_type(x, y, x))
    return (
        (new.sr_type_desc + "|" + new.timing)
        .map(fine)
        .fillna(pd.Series(by_type(x, y, new), new.index))
        .to_numpy()
    )


def linear(x, y, new, words=WORDS):
    prep = make_column_transformer(
        (OneHotEncoder(min_frequency=20, handle_unknown="infrequent_if_exist"), words),
        (StandardScaler(), NUMBERS),
    )
    return (
        make_pipeline(prep, LogisticRegression(alpha=1 / 0.3, max_iter=3000))
        .fit(x, y)
        .predict_proba(new)[:, 1]
    )


def trees(x, y, new, words=WORDS, numbers=NUMBERS, seed=311):
    prep = make_column_transformer(
        (OrdinalEncoder(min_frequency=20, handle_unknown="use_encoded_value", unknown_value=-1), words),
        ("passthrough", numbers),
    )
    model = HistGradientBoostingClassifier(
        learning_rate=0.05,
        max_iter=250,
        max_leaf_nodes=15,
        min_samples_leaf=40,
        l2_regularization=1.0,
        categorical_features=list(range(len(words))),
        random_state=seed,
    )
    return make_pipeline(prep, model).fit(x, y).predict_proba(new)[:, 1]


RULES = {"rule 1, lateness": lateness, "rule 2, type": by_type, "rule 3, type and timing": by_type_and_timing}
MODELS = {"model 1, linear": linear, "model 2, trees": trees}
