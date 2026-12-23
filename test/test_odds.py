"""The fair AI test: the rule on fictional answers, then the saved result against the saved answers and PROTOCOL.md. No data needed."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
from odds import auc, curve, decide, rounded, score
from residents import LEVELS

read = lambda name: json.loads((ROOT / "residents" / name).read_text())
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
span = lambda r: f"{r[0]:.3f} to {r[1]:.3f}"


def test_a_pair_with_equal_scores_counts_for_half():
    assert auc(np.array([0, 1, 1, 2]), np.array([False, True, False, True])) == 0.875


def test_a_win_needs_the_lead_and_both_intervals():
    clear, unclear = (0.01, 0.2), (-0.01, 0.2)
    assert decide(0.05, clear, clear) == "B" and decide(-0.05, (-0.2, -0.01), (-0.2, -0.01)) == "A"
    for case in [
        (0.0499, clear, clear),
        (0.1, unclear, clear),
        (0.1, clear, unclear),
        (-0.0499, (-0.2, -0.01), (-0.2, -0.01)),
        (-0.1, (-0.2, -0.01), (-0.2, 0.01)),
    ]:
        assert decide(*case) == "no clear difference", case


def fictional(sizes, knows_a=(), knows_b=()):
    """Types a, b, c... One resident in two is unhappy. A version is right inside the types it knows, and says the same for everybody elsewhere."""
    rows = [
        {
            "kind": k,
            "overall": ["Satisfied", "Very Unsatisfied"][i % 2],
            "fixed": ["Yes", "No"][i % 2],
            "past fixed": 0.9,
            "past unhappy": 0.1,
        }
        for k, n in zip("abcdefgh", sizes)
        for i in range(n)
    ]
    a = [
        {
            "overall": r["overall"] if r["kind"] in knows_a else "Satisfied",
            "fixed": r["fixed"] if r["kind"] in knows_a else "Yes",
        }
        for r in rows
    ]
    b = [
        {
            "chance": 90 if r["kind"] in knows_b and r["fixed"] == "No" else 20,
            "fixed": r["fixed"] if r["kind"] in knows_b else "Yes",
        }
        for r in rows
    ]
    return score(rows, {"A": a, "B": b})


def test_the_better_version_wins_whichever_it_is():
    b, a = fictional([20] * 8, knows_b="abcdefgh"), fictional([20] * 8, knows_a="abcdefgh")
    assert (b["winner"], b["B minus A"]["value"], b["resolved"]["right"]) == (
        "B",
        0.5,
        {"A": 80, "B": 160, "most common past answer": 80, "always Yes": 80},
    )
    assert (a["winner"], a["B minus A"]["value"], a["auc"]["simple list"]["value"]) == ("A", -0.5, 0.5)
    assert b["resolved"]["B minus A, range in points"][0] > 0 > a["resolved"]["B minus A, range in points"][1]


def test_one_big_type_is_not_enough_to_win():
    s = fictional([100] + [10] * 7, knows_b="a")
    assert s["B minus A"]["value"] > 0.2 and s["B minus A"]["range over residents"][0] > 0.05
    assert s["B minus A"]["range over types"][0] == 0 and s["winner"] == "no clear difference"


def test_the_rule_written_before_the_answers_was_not_edited():
    rule = (ROOT / "PROTOCOL.md").read_text().split("## One fair test")[1].split("\n### Result")[0]
    assert sha(rule.strip()) == "02393b61dff6800340b1822c622c6f5a622342d94e1940d86020624efb72278c"


def test_the_saved_result_follows_from_the_answers_and_is_the_one_in_the_protocol():
    s, given, run, protocol = (
        read("odds-score.json"),
        read("odds-answers.json"),
        read("odds-run.json"),
        (ROOT / "PROTOCOL.md").read_text(),
    )
    rows = s.pop("people")
    assert rounded(score(rows, given)) == s
    # the residents are the ones drawn before any answer, and each agent's line in the record matches what it read and wrote
    sheets = ["".join(r["line"] + "\n" for r in rows[i : i + 60]) for i in range(0, 480, 60)]
    assert f"have the SHA-256 `{sha(''.join(sheets))}`" in protocol and all(
        r["line"].split(". ")[1] == r["kind"] for r in rows
    )
    assert run["prompt sha256"] == {
        "A": sha((ROOT / "residents/PROMPT.md").read_text()),
        "B": sha((ROOT / "residents/PROMPT-ODDS.md").read_text()),
    }
    assert [a["agent"] for a in run["agents"]] == [f"{v}-{k}" for v in "AB" for k in range(1, 9)]
    for a in run["agents"]:
        k = int(a["agent"][2])
        mine = given[a["agent"][0]][60 * k - 60 : 60 * k]
        assert [r["id"] for r in mine] == list(range(60 * k - 59, 60 * k + 1)) and a[
            "residents"
        ] == f"{60 * k - 59} to {60 * k}"
        assert (sha(sheets[k - 1]), sha(json.dumps(mine))) == (a["sheet sha256"], a["answers sha256"])
    n, gap, right, (low, high) = (
        {k: v["value"] for k, v in s["auc"].items()},
        s["B minus A"],
        s["resolved"]["right"],
        s["resolved"]["B minus A, range in points"],
    )
    assert (
        s["winner"] == "no clear difference"
        and "**We found no clear difference between playing the resident and giving the odds.**" in protocol
    )
    # what the words rest on: less than 0.05, both intervals include zero, not clearly better than chance, list far ahead, below "Yes"
    assert gap["value"] < 0.05 and all(
        r[0] < 0 < r[1] for r in (gap["range over residents"], gap["range over types"])
    )
    assert (
        max(s["auc"][v]["range"][0] for v in "AB") < 0.5
        and max(s["auc"][v]["range"][1] for v in "AB") < s["auc"]["simple list"]["range"][0]
    )
    assert max(right["A"], right["B"]) < right["always Yes"]
    some = lambda *kinds: [i for i, r in enumerate(rows) if r["kind"] in kinds]
    odds, real = (
        lambda i: np.mean([given["B"][j]["chance"] for j in i]),
        lambda i: 100 * np.mean([rows[j]["overall"] in LEVELS[2:] for j in i]),
    )
    cars, grass = (
        some("Junk vehicle or police request"),
        some("Tall grass on private property", "Litter on private property"),
    )
    for sentence in (
        "less than the 0.05 asked, and both 95 % intervals of the difference include zero",
        "**Neither version is clearly better than chance, and the simple list is far ahead.**",
        'Both versions are below "Yes" every time.',
        "All ran on {} {} {}.{}.".format(*run["model"].title().split("-")),
        f"({len(cars)} residents), the average odds of B were {odds(cars):.1f} %, and {real(cars):.0f} % were unhappy",
        f"({len(grass)} residents), the average odds were {odds(grass):.0f} %, and {real(grass):.0f} % were unhappy",
        f"B is {gap['value']:.3f} ahead of A (AUC {n['B']:.3f} against {n['A']:.3f})",
        f"{span(gap['range over residents'])} over the residents, {span(gap['range over types'])} over the {s['types']} types",
        f"B {span(s['auc']['B']['range'])}, A {span(s['auc']['A']['range'])}. The simple list: {n['simple list']:.3f} ({span(s['auc']['simple list']['range'])}). {s['unhappy']} of the 480 residents are unhappy",
        f'A {right["A"]}, B {right["B"]}, the most common past answer of the type {right["most common past answer"]}, "Yes" every time {right["always Yes"]}. B minus A: 95 % interval {low:.1f} to {high:.1f} points',
    ):
        assert sentence in protocol, sentence
    assert (
        "Between playing the resident and giving the odds, we found no clear difference, and both scored below the simple list."
        in (ROOT / "README.md").read_text()
    )


def test_the_figures_added_after_the_review_follow_from_the_saved_answers():
    rows, given, protocol = (
        read("odds-score.json")["people"],
        read("odds-answers.json"),
        (ROOT / "PROTOCOL.md").read_text(),
    )
    cards = json.loads((ROOT / "page/residents.json").read_text())["cards"]
    yes = lambda n: [{"overall": "Satisfied", "fixed": "Yes", "chance": 0}] * n
    blind = score(
        [c | {"past fixed": 1, "past unhappy": 0} for c in cards],
        {"A": [c["blind"] for c in cards], "B": yes(240)},
    )["auc"]["A"]
    a, b = (
        score(rows, {"A": yes(480), "B": [r | {"chance": 0} for r in given[v]]})["resolved"][
            "B minus A, range in points"
        ]
        for v in "AB"
    )
    rest = lambda r: r[:120] + r[180:]
    s = score(rest(rows), {v: rest(r) for v, r in given.items()})
    gap = s["B minus A"]
    assert (
        blind["range"][0] < 0.5
        and a[1] < 0
        and b[0] < 0 < b[1]
        and s["winner"] == "no clear difference"
        and s["auc"]["B"]["range"][0] > 0.5
    )
    for sentence in (
        f"Its AUC is {blind['value']:.3f} ({span(blind['range'])}), also not clearly better than chance. The first AI test, with more facts, was {0.671 - blind['value']:.2f} ahead of it",
        f"A is clearly worse: {a[0]:.1f} to {a[1]:.1f} points. B is lower too, but not clearly: {b[0]:.1f} to {b[1]:.1f} points",
        f"Without sheet 3, B is {gap['value']:.3f} ahead ({span(gap['range over residents'])} over the residents, {span(gap['range over types'])} over the types): still no clear difference",
        f"just above chance: {s['auc']['B']['value']:.3f} ({span(s['auc']['B']['range'])})",
    ):
        assert sentence in protocol, sentence


def test_the_list_learns_from_answers_in_a_row_and_must_stay_ahead():
    """Fictional city: types a to d are always unhappy, e to h never. The answers come in turn: a, e, b, f..."""
    turn = np.array(list("aebfcgdh") * 40)
    rows = [
        {
            "kind": k,
            "overall": "Unsatisfied" if k < "e" else "Satisfied",
            "fixed": "Yes",
            "past fixed": 1,
            "past unhappy": 0,
        }
        for k in "abcdefgh" * 20
    ]
    given = {
        "A": [{"overall": "Satisfied", "fixed": "Yes"}] * 160,
        "B": [{"chance": 60 if r["kind"] in "abce" else 40, "fixed": "Yes"} for r in rows],
    }
    learn = lambda unhappy: curve(turn, unhappy.astype(float), rows, given, sizes=(2, 4, 8), starts=5)
    with np.errstate(invalid="ignore"):  # some resamples hold no unhappy type
        s, wrong = learn(turn < "e"), learn(turn > "d")
    # n answers in a row show n types: these are ranked right, and the others are equal to each other
    assert (
        [r["auc"] for r in s["curve"]] == [0.71875, 0.875, 1]
        and s["AI gives the odds"] == 0.75
        and s["ahead from"] == 4
    )
    assert wrong["curve"][2]["auc"] == 0 and wrong["ahead from"] is None


def test_a_lead_that_comes_from_one_big_type_does_not_hold_when_the_types_are_drawn_again():
    """Fictional city: bulky items are always unhappy. In types a to g, one resident in two is, so nobody can tell them apart."""
    names, big = ["Bulky item pickup", *"abcdefg"], lambda kind: kind == "Bulky item pickup"
    turn = [(k, 1.0 if big(k) else float(i % 2)) for i in range(40) for k in names]
    rows = [
        {
            "kind": k,
            "overall": "Unsatisfied" if big(k) or i % 2 else "Satisfied",
            "fixed": "Yes",
            "past fixed": 1,
            "past unhappy": 0,
        }
        for k in names
        for i in range(40 if big(k) else 10)
    ]
    given = {
        "A": [{"overall": "Very Satisfied" if big(r["kind"]) else "Satisfied", "fixed": "Yes"} for r in rows],
        "B": [{"chance": 50, "fixed": "Yes"}] * len(rows),
    }
    s = curve(
        np.array([k for k, _ in turn]), np.array([u for _, u in turn]), rows, given, sizes=(16,), starts=5
    )
    assert s["ahead from"] == 16 and s["ahead from, types drawn again too"] is None
    assert s["curve"][0]["lead, range over types"][0] == 0 and s["curve"][0]["without bulky item pickup"] == {
        "auc": 0.5,
        "lead over the better AI": [0, 0],
    }


def test_the_saved_curve_uses_the_fair_test_and_is_the_one_in_the_protocol():
    c, s, protocol = read("odds-curve.json"), read("odds-score.json"), (ROOT / "PROTOCOL.md").read_text()
    at, n = {r["answers"]: r for r in c["curve"]}, c["ahead from"]
    assert (c["AI plays the resident"], c["AI gives the odds"]) == tuple(s["auc"][v]["value"] for v in "AB")
    ahead = {
        k: r["band"][0] > c["AI gives the odds"] and r["lead over the better AI"][0] > 0
        for k, r in at.items()
    }
    assert (
        n == min(k for k in ahead if all(ahead[j] for j in ahead if j >= k))
        and at[20]["band"][0] < c["AI plays the resident"]
    )
    for sentence in (
        f"**The simple list is ahead of both AI versions from {n} answers.** There, its average AUC is {at[n]['auc']:.3f}, and the band goes from {span(at[n]['band'])}",
        f"The AI scores {c['AI plays the resident']:.3f} when it plays the resident and {c['AI gives the odds']:.3f} when it gives the odds. The lead over the better one: {span(at[n]['lead over the better AI'])}",
        f"With 10 answers, the average is {at[10]['auc']:.3f}, but the band goes from {span(at[10]['band'])}",
        f"still below both AI versions ({at[20]['band'][0]:.3f})",
        f"100 answers: {at[100]['auc']:.3f}. 1,000: {at[1000]['auc']:.3f}. 3,000: {at[3000]['auc']:.3f} ({span(at[3000]['band'])}). With all {c['past answers']:,} past answers, the list of the fair test scored {s['auc']['simple list']['value']:.3f}",
    ):
        assert sentence in protocol, sentence


def test_the_figures_added_after_the_review_of_the_curve_follow_from_the_saved_files():
    c, people, given, protocol = (
        read("odds-curve.json"),
        read("odds-score.json")["people"],
        read("odds-answers.json"),
        (ROOT / "PROTOCOL.md").read_text(),
    )
    at, n, odds = (
        {r["answers"]: r for r in c["curve"]},
        c["ahead from, types drawn again too"],
        c["AI gives the odds, without bulky item pickup"],
    )
    types, rest = (
        {k: r["lead, range over types"] for k, r in at.items()},
        {k: r["without bulky item pickup"] for k, r in at.items()},
    )
    assert c["people"] == len(people) and [k for k in types if types[k][0] > 0] == [n, 2000, 3000]
    # "level" with 50 answers, on the page and here
    assert abs(rest[50]["auc"] - odds) < 0.005 and [
        k for k in rest if rest[k]["lead over the better AI"][0] > 0
    ] == [500, n, 2000, 3000]
    sad = np.array([r["overall"] in LEVELS[2:] for r in people])
    first = lambda s: "{:.1f}{}{:.1f}".format(
        100 * (s[sad][:, None] > s[~sad]).mean(), "{}", 100 * (s[sad][:, None] == s[~sad]).mean()
    )
    cards = json.loads((ROOT / "page/residents.json").read_text())["cards"]
    briefed = score(
        [k | {"past fixed": 1, "past unhappy": 0} for k in cards],
        {"A": [k["briefed"] for k in cards], "B": [{"chance": 0, "fixed": "Yes"}] * 240},
    )["auc"]["A"]
    for sentence in (
        f"the lead over the better AI version is {span(types[50])} with 50 answers, {span(types[500])} with 500, and {span(types[n])} with {n:,}",
        f"**With the condition of the fair test, N is {n:,}, not {c['ahead from']}.**",
        f"Without the {sum(r['kind'] == 'Bulky item pickup' for r in people)} residents who asked for a bulky item pickup, the list scores {rest[50]['auc']:.3f} and the AI that gives the odds {odds:.3f}: level",
        "is {} with 50 answers, {} with 200, and {} with 500".format(
            *(span(rest[k]["lead over the better AI"]) for k in (50, 200, 500))
        ),
        first(np.array([LEVELS.index(r["overall"]) for r in given["A"]])).format(" and gives a tie in "),
        first(np.array([r["chance"] for r in given["B"]])).format(" and "),
        f"point 8 scores {briefed['value']:.3f} ({span(briefed['range'])}) on this measure",
    ):
        assert sentence in protocol, sentence
