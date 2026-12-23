"""One fair test of two questions: play the resident (A), or give the odds (B). Usage: odds.py sheets <folder> | odds.py score | odds.py curve"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from prepare import first_ai_test
from residents import LEVELS, PAST_END, answers, draw_people, line, past, people
from score import share

PEOPLE, SEED, PROMPTS = 480, 313, {"A": "residents/PROMPT.md", "B": "residents/PROMPT-ODDS.md"}


def new_people(d):
    """480 more requests from the same six months, none of them used in the two earlier AI tests."""
    first = first_ai_test(pd.read_csv("data/work/learn.csv", dtype=str))
    return draw_people(d, pd.concat([first.sr_number, people(d).sr_number]), PEOPLE, SEED)


def auc(score, unhappy):
    """In a pair of one unhappy resident and one who is not, how often does the unhappy one get the higher score? Equal scores count for half."""
    rank, n = rankdata(score), unhappy.sum()
    return (rank[unhappy].sum() - n * (n + 1) / 2) / (n * (len(unhappy) - n))


def decide(gap, *ranges):
    """The rule of PROTOCOL.md: at least 0.05 ahead, and both intervals on the same side of zero."""
    return (
        "B"
        if gap >= 0.05 and all(low > 0 for low, _ in ranges)
        else "A"
        if gap <= -0.05 and all(high < 0 for _, high in ranges)
        else "no clear difference"
    )


def score(rows, given):
    """Everything the protocol asks for, from the 480 real answers and the 960 answers of the AI."""
    p, ai = pd.DataFrame(rows), {v: pd.DataFrame(r) for v, r in given.items()}
    unhappy, n = p.overall.isin(LEVELS[2:]).to_numpy(), len(p)
    points = {
        "A": ai["A"].overall.map(LEVELS.index).to_numpy(),
        "B": ai["B"].chance.to_numpy(),
        "simple list": p["past unhappy"].to_numpy(),
    }
    fixed = {
        "A": ai["A"].fixed,
        "B": ai["B"].fixed,
        "most common past answer": np.where(p["past fixed"] >= 0.5, "Yes", "No"),
        "always Yes": np.full(n, "Yes"),
    }
    right = {who: (g == p.fixed).to_numpy() for who, g in fixed.items()}
    # Two kinds of resamples: the residents, then the types of request, each type with all its residents
    types = [np.flatnonzero(p.kind == k) for k in sorted(p.kind.unique())]
    redraw = lambda size: [np.random.default_rng(i).integers(0, size, size) for i in range(2000)]
    by_resident, by_type = redraw(n), [np.concatenate([types[j] for j in i]) for i in redraw(len(types))]
    ranges = lambda f, draws: np.percentile([f(i) for i in draws], [2.5, 97.5]).tolist()
    ahead = lambda i: auc(points["B"][i], unhappy[i]) - auc(points["A"][i], unhappy[i])
    gap, two = ahead(np.arange(n)), [ranges(ahead, by_resident), ranges(ahead, by_type)]
    return {
        "unhappy": int(unhappy.sum()),
        "types": len(types),
        "auc": {
            who: {"value": auc(s, unhappy), "range": ranges(lambda i: auc(s[i], unhappy[i]), by_resident)}
            for who, s in points.items()
        },
        "B minus A": {"value": gap, "range over residents": two[0], "range over types": two[1]},
        "winner": decide(gap, *two),
        "resolved": {
            "right": {who: int(r.sum()) for who, r in right.items()},
            "B minus A, range in points": ranges(
                lambda i: 100 * (right["B"][i].mean() - right["A"][i].mean()), by_resident
            ),
        },
    }


def in_a_row(d):
    """What the simple list may learn from: past answers only, in the order the requests were closed."""
    p = d[d.date_closed < PAST_END].sort_values(["date_closed", "sr_number"])
    return p.kind.to_numpy(), p.overall.isin(LEVELS[2:]).to_numpy(float)


def curve(
    kinds,
    unhappy,
    rows,
    given,
    sizes=(10, 20, 50, 100, 200, 500, 1000, 2000, 3000),
    starts=200,
    big="Bulky item pickup",
):
    """The simple list after n answers in a row, from many starting points, against the two saved AI versions. Then the same without the biggest type."""
    p, ai = pd.DataFrame(rows), {v: s["value"] for v, s in score(rows, given)["auc"].items() if v in "AB"}
    sad, best = p.overall.isin(LEVELS[2:]).to_numpy(), pd.DataFrame(given["B"]).chance.to_numpy()
    assert ai["B"] > ai["A"]  # the lead is measured against the better AI version
    pairs = lambda s: (
        (s[sad][:, None] > s[~sad]) + 0.5 * (s[sad][:, None] == s[~sad])
    )  # a line per unhappy resident, a column per other one
    # Two kinds of resamples, as in score(): how many times each resident is drawn, alone or with all the others of the same type
    names, kind = np.unique(p.kind, return_inverse=True)
    times = lambda size: [
        np.bincount(np.random.default_rng(i).integers(0, size, size), minlength=size) for i in range(2000)
    ]
    by_resident, by_type, rest = (
        times(len(p)),
        [w[kind] for w in times(len(names))],
        (p.kind != big).to_numpy(int),
    )
    mean = lambda table, w: w[sad] @ table @ w[~sad] / (w[sad].sum() * w[~sad].sum())
    span = lambda table, draws: np.percentile([mean(table, w) for w in draws], [2.5, 97.5]).tolist()
    out = []
    for n in sizes:
        lists = []
        for k in np.linspace(0, len(kinds) - n, starts).astype(int):
            u = unhappy[k : k + n]
            lists.append(pairs(p.kind.map(share(kinds[k : k + n], u, u.mean())).fillna(u.mean()).to_numpy()))
        lead = np.mean(lists, axis=0) - pairs(best)
        out.append(
            {
                "answers": n,
                "auc": np.mean(lists),
                "band": np.percentile([t.mean() for t in lists], [10, 90]).tolist(),
                "lead over the better AI": span(lead, by_resident),
                "lead, range over types": span(lead, by_type),
                f"without {big.lower()}": {
                    "auc": mean(np.mean(lists, axis=0), rest),
                    "lead over the better AI": span(lead, [w * rest for w in by_resident]),
                },
            }
        )
    ahead = [r["band"][0] > ai["B"] and r["lead over the better AI"][0] > 0 for r in out]
    wide = [a and r["lead, range over types"][0] > 0 for a, r in zip(ahead, out)]
    first = lambda ok: next((r["answers"] for i, r in enumerate(out) if all(ok[i:])), None)
    return {
        "people": len(p),
        "AI plays the resident": ai["A"],
        "AI gives the odds": ai["B"],
        f"AI gives the odds, without {big.lower()}": mean(pairs(best), rest),
        "past answers": len(kinds),
        "ahead from": first(ahead),
        "ahead from, types drawn again too": first(wide),
        "curve": out,
    }


def rounded(out):
    """Six decimals, once the rule has been applied."""
    return json.loads(json.dumps(out), parse_float=lambda v: round(float(v), 6))


if __name__ == "__main__":
    d = answers()
    if sys.argv[1] == "curve":
        saved = [json.loads(Path(f"residents/odds-{name}.json").read_text()) for name in ("score", "answers")]
        out = rounded(curve(*in_a_row(d), saved[0]["people"], saved[1]))
        Path("residents/odds-curve.json").write_text(json.dumps(out, indent=1) + "\n")
        sys.exit(print(json.dumps(out)))
    who = new_people(d)
    if sys.argv[1] == "sheets":
        lines = [line(r) for r in who.itertuples()]
        for version, prompt in PROMPTS.items():
            for k in range(8):
                folder = Path(sys.argv[2]) / f"{version}-{k + 1}"
                folder.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(prompt, folder / "INSTRUCTIONS.md")
                (folder / "sheet.txt").write_text("\n".join(lines[k * 60 : k * 60 + 60]) + "\n")
    else:
        yes, mood = past(d)
        # Coarse facts only, as in the sheets: no request number, no district, no date
        rows = [
            {
                "line": line(r),
                "kind": r.kind,
                "fixed": r.fixed,
                "overall": r.overall,
                "past fixed": round(float(yes.yes[r.kind]), 6),
                "past unhappy": round(float(mood.loc[r.kind, LEVELS[2:]].sum()), 6),
            }
            for r in who.itertuples()
        ]
        out = rounded(score(rows, json.loads(Path("residents/odds-answers.json").read_text())))
        Path("residents/odds-score.json").write_text(
            json.dumps(out, indent=1)[:-2]
            + ',\n "people": [\n'
            + ",\n".join("  " + json.dumps(r) for r in rows)
            + "\n ]\n}\n"
        )
        print(json.dumps(out, indent=1))
