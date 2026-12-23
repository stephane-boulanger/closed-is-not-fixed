"""Choose the rule and the model on four rolling windows inside the learning years. The exam file is not read."""

import pandas as pd
from measure import report
from score import MODELS, RULES, facts

d = pd.read_csv("data/work/learn.csv", dtype=str)
x, y, closed = facts(d), d.unhappy.astype(int).to_numpy(), pd.to_datetime(d.date_closed)
rows = []
for start in pd.to_datetime(["2019-09-01", "2020-03-01", "2020-09-01", "2021-03-01"]):
    past = (closed < start - pd.Timedelta(days=30)).to_numpy()
    now = ((closed >= start) & (closed < start + pd.DateOffset(months=6))).to_numpy()
    month = closed[now].dt.strftime("%Y-%m").to_numpy()
    for name, learn in (RULES | MODELS).items():
        s = learn(x[past], y[past], x[now])
        rows.append(
            {"window": f"{start:%Y-%m}", "who": name, "n": now.sum(), "unhappy": y[now].sum()}
            | report(s, y[now], month, x.sr_type_desc[now])
        )
t = pd.DataFrame(rows)
print(t.to_string(index=False))
print(
    t.groupby("who")
    .agg(
        {c: "sum" if "found" in c or c in ("n", "unhappy", "calls at 10%") else "mean" for c in t.columns[2:]}
    )
    .round(3)
    .to_string()
)
