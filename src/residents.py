"""AI residents answer the real survey, one by one. Usage: residents.py sheets <folder> | residents.py score"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from gap import MIN_ANSWERS
from page import NAMES
from prepare import LEARN_END, first_ai_test

LEVELS = ["Very Satisfied", "Satisfied", "Unsatisfied", "Very Unsatisfied"]
PAST_END, WINDOW, PEOPLE, SEED = "2021-01-30", ("2021-03-01", LEARN_END), 240, 312


def answers():
    """Learning years only, one row per request, both questions answered."""
    d = pd.read_csv("data/raw/survey.csv", dtype=str)
    d = d[(d.date_closed >= "2015-10-01") & (d.date_closed < LEARN_END)]
    d["fixed"], d["overall"] = d.csr_svy_rslvd.str.strip(), d.csr_svy_ovall_satisfied.str.strip()
    d = d[d.fixed.isin(["Yes", "No"]) & d.overall.isin(LEVELS)]
    same = d.groupby("sr_number")[["fixed", "overall"]].transform("nunique").eq(1).all(axis=1)
    d = d[same].drop_duplicates("sr_number")
    d = d[d.groupby("sr_type_desc").sr_number.transform("size") >= MIN_ANSWERS]
    made, closed, plan = (pd.to_datetime(d[c]) for c in ["date_created", "date_closed", "planned_end_date"])
    return d.assign(
        kind=d.sr_type_desc.map(NAMES),
        days=(closed - made).dt.days,
        plan=(plan - made).dt.days,
        month=made.dt.strftime("%B"),
        sent=np.where(d.user_id == "MOBILE", "city app", "city website"),
    ).dropna(subset=["kind"])


def draw_people(d, used, size, seed):
    """Requests closed from March to August 2021, none of them used before."""
    pool = d[
        (d.date_closed >= WINDOW[0]) & (d.date_closed < WINDOW[1]) & ~d.sr_number.isin(used)
    ].sort_values("sr_number")
    return pool.sample(size, random_state=seed).reset_index(drop=True).assign(id=range(1, size + 1))


def people(d):
    """240 requests, none of them used in the first AI test."""
    return draw_people(
        d, first_ai_test(pd.read_csv("data/work/learn.csv", dtype=str)).sr_number, PEOPLE, SEED
    )


def past(d):
    """What residents with the same kind of request answered before the window."""
    p = d[d.date_closed < PAST_END]
    return p.groupby("kind").fixed.agg(yes=lambda s: (s == "Yes").mean(), n="size"), p.groupby(
        "kind"
    ).overall.value_counts(normalize=True).unstack(fill_value=0)[LEVELS]


def days(n):
    return "the same day" if n <= 0 else "after 1 day" if n == 1 else f"after {n} days"


def line(r):
    """All that an AI resident knows about one request."""
    return f"{r.id}. {r.kind}. Sent in {r.month} from the {r.sent}. Closed {days(r.days)}; the city allowed {r.plan}."


if __name__ == "__main__":
    d = answers()
    who, (yes, mood) = people(d), past(d)
    if sys.argv[1] == "sheets":
        for name in ("blind", "briefed"):
            for k in range(4):
                lines = []
                for r in who.iloc[k * 60 : k * 60 + 60].itertuples():
                    s = line(r)
                    if name == "briefed":
                        s += (
                            f" Past answers, same kind: {100 * yes.yes[r.kind]:.0f}% said resolved; "
                            + ", ".join(f"{100 * mood.loc[r.kind, v]:.0f}% {v.lower()}" for v in LEVELS)
                            + "."
                        )
                    lines.append(s)
                f = Path(sys.argv[2]) / f"{name}-{k + 1}" / "sheet.txt"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("\n".join(lines) + "\n")
        print(
            len(who),
            "residents;",
            who.kind.nunique(),
            "kinds; fewest past answers for a kind:",
            yes.n[who.kind].min(),
        )
        sys.exit()

    given, out = (
        json.loads(Path("residents/answers.json").read_text()),
        {"people": len(who), "real": {}, "who": {}},
    )
    share = lambda s: {v: round(float((s == v).mean()), 4) for v in LEVELS}
    truth = {"fixed": who.fixed.to_numpy(), "overall": who.overall.to_numpy()}
    guess = {
        name: {q: np.array([rows[i][q] for i in range(PEOPLE)]) for q in truth}
        for name, rows in given.items()
    }
    guess["simple"] = {
        "fixed": np.where(yes.yes[who.kind].to_numpy() >= 0.5, "Yes", "No"),
        "overall": mood.loc[who.kind].idxmax(axis=1).to_numpy(),
    }
    guess["always"] = {"fixed": np.full(PEOPLE, "Yes"), "overall": np.full(PEOPLE, LEVELS[0])}
    out["real"] = {"fixed": float((truth["fixed"] == "Yes").mean()), "overall": share(truth["overall"])}
    out["past"] = {
        "fixed": float(yes.yes[who.kind].mean()),
        "overall": mood.loc[who.kind].mean().round(4).to_dict(),
    }
    draw = [np.random.default_rng(i).integers(0, PEOPLE, PEOPLE) for i in range(2000)]
    gap = lambda o: 50 * sum(abs(o[v] - out["real"]["overall"][v]) for v in LEVELS)
    for name, g in guess.items():
        hit = {q: g[q] == truth[q] for q in truth}
        out["who"][name] = {
            q: {
                "right": int(h.sum()),
                "range": [
                    round(100 * float(np.percentile([h[i].mean() for i in draw], p)), 1) for p in (2.5, 97.5)
                ],
            }
            for q, h in hit.items()
        }
        out["who"][name] |= {
            "saysFixed": float((g["fixed"] == "Yes").mean()),
            "saysOverall": share(g["overall"]),
            "crowdGap": round(gap(share(g["overall"])), 1),
        }
        for other in ("simple", "always"):
            both = [
                hit["fixed"][i].mean() - (guess[other]["fixed"] == truth["fixed"])[i].mean() for i in draw
            ]
            out["who"][name]["minus " + other] = [
                round(100 * float(v), 1) for v in np.percentile(both, [2.5, 97.5])
            ]
        wrong = ~hit["fixed"]
        out["who"][name]["wrong"] = {
            "said fixed": int((wrong & (g["fixed"] == "Yes")).sum()),
            "said not fixed": int((wrong & (g["fixed"] == "No")).sum()),
        }
    out["past"]["crowdGap"] = round(gap(out["past"]["overall"]), 1)
    # Coarse facts only: no request number, no district, no date
    out["cards"] = [
        {
            "kind": r.kind,
            "month": r.month,
            "sent": r.sent,
            "days": r.days,
            "plan": r.plan,
            "fixed": r.fixed,
            "overall": r.overall,
            "past": round(100 * float(yes.yes[r.kind])),
        }
        | {name: rows[r.id - 1] for name, rows in given.items()}
        for r in who.itertuples()
    ]
    Path("page/residents.json").write_text(json.dumps(out))
    print(json.dumps({k: v for k, v in out.items() if k != "cards"}, indent=1))
