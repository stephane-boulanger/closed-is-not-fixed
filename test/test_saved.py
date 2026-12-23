"""The saved results agree with each other, with the page and with the README. No data needed."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from pandas import read_csv

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gap import MIN_ANSWERS
from page import PAGES, parts, whole
from residents import days

text = lambda name: (ROOT / name).read_text()
read = lambda name: json.loads(text(name))
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
exam, forecast, survey, given = (
    read("page/exam.json"),
    read("page/forecast.json"),
    read("page/residents.json"),
    read("residents/answers.json"),
)


def shown():
    """The figures inside the two built pages. Fails if a source of a page changed and it was not built again."""
    data = {}
    for name in PAGES:
        page, (before, after) = text(f"page/{name}"), parts(name).split("/*DATA*/null")
        assert page.startswith(before) and page.endswith(after), "run src/page.py"
        data |= json.loads(page[len(before) : -len(after)])
    return data


def test_the_page_is_built_from_the_saved_files():
    data = shown()
    learn = read("residents/odds-curve.json")
    assert [data["exam"], data["after"], data["learn"]] == [exam, read("page/after.json"), learn]
    assert [data["people"], data["scores"], data["held"]] == [
        survey["people"],
        {name: who["fixed"]["right"] for name, who in survey["who"].items()},
        {k: exam["forecasts"][k] for k in ("ranges that held", "scored")} | {"others": learn["people"], "side": whole(np.mean([(t["high"] - t["low"]) / 2 for t in forecast]))},
    ]


def test_every_link_between_the_two_pages_leads_somewhere():
    pages = {name: text(f"page/{name}") for name in PAGES}
    links = {
        (name, *to) for name, page in pages.items() for to in re.findall(r'href="([\w.]*)(?:#([\w-]+))?"', page)
    }
    links |= {("how.html", "", to) for to in re.findall(r'\["#([\w-]+)", ', pages["how.html"])}
    assert {("index.html", "how.html", ""), ("how.html", "index.html", ""), ("how.html", "", "limits")} <= links
    for name, to, part in links:
        assert not part or f'id="{part}"' in pages[to or name], (name, to, part)


def test_every_type_on_the_page_matches_its_forecast_and_its_100_squares():
    data, frozen = shown(), {t["name"]: t["forecast"] for t in forecast}
    assert sorted(k["name"] for k in data["kinds"]) == sorted(frozen)
    for k in [data["all"], *data["kinds"]]:
        t, not_fixed = k["tickets"], 100 - k["fixed"]
        assert abs(frozen.get(k["name"], not_fixed) - not_fixed) < 0.06, k["name"]
        assert (
            sum(t.values()) == 100
            and abs(t["11"] + t["10"] - k["onTime"]) < 0.51
            and abs(t["10"] + t["00"] - not_fixed) < 0.51
        ), k["name"]


def test_the_exam_used_the_saved_forecasts_and_the_marks_written_before():
    f, who = exam["forecasts"], exam["who to call"]
    assert [{k: t[k] for k in forecast[0]} for t in f["types"]] == forecast
    s = [t for t in f["types"] if t["got"] >= 30]
    held = sum(t["low"] <= t["real"] <= t["high"] for t in s)
    ours, city = (np.mean([abs(t["real"] - t[k]) for t in s]) for k in ("forecast", "average"))
    assert (len(s), held, round(ours, 1), round(city, 1)) == (
        f["scored"],
        f["ranges that held"],
        f["mean error"],
        f["mean error, city average"],
    )
    assert f["forecast passes"] == (ours <= city / 2 and held >= 0.8 * len(s))
    more = who["found"]["trees"]["10%"] / who["found"]["rule"]["10%"] - 1
    assert abs(more - who["trees find more by"]) < 1e-4 and who["model earns its place"] == (
        more >= 0.10 and who["range"][0] > 0
    )


def test_every_card_shows_the_answer_the_ai_gave():
    for name, rows in given.items():
        assert [r["id"] for r in rows] == list(range(1, 241)) and [c[name] for c in survey["cards"]] == rows
    # the first page shows the AI that saw only the request
    assert shown()["cards"] == [
        {k: v for k, v in c.items() if k not in ("briefed", "past")} for c in survey["cards"]
    ]


def test_each_agent_read_only_the_facts_shown_on_the_page():
    run = read("residents/run.json")
    agents, model = run["agents"], "{} {} {}.{}".format(*run["model"].title().split("-"))
    assert sha(text("residents/PROMPT.md")) == run["prompt sha256"]
    assert f"{model} answered the survey" in text(
        "README.md"
    ) and f"Each AI agent ({model}) answered for" in text("page/index.html")
    assert [a["agent"] for a in agents] == [f"{name}-{k}" for name in given for k in (1, 2, 3, 4)]
    for a in agents:
        name, k = a["agent"].split("-")
        mine, sheet = slice(60 * int(k) - 60, 60 * int(k)), text(f"residents/sheets/{a['agent']}/sheet.txt")
        for line, c in zip(sheet.splitlines(), survey["cards"][mine], strict=True):
            facts = f"{c[name]['id']}. {c['kind']}. Sent in {c['month']} from the {c['sent']}. Closed {days(c['days'])}; the city allowed {c['plan']}."
            past = rf" Past answers, same kind: {c['past']}% said resolved; \d+% very satisfied, \d+% satisfied, \d+% unsatisfied, \d+% very unsatisfied\."
            assert re.fullmatch(re.escape(facts) + (past if name == "briefed" else ""), line), line
        assert a["residents"] == f"{sheet.split('.')[0]} to {60 * int(k)}"
        assert (sha(sheet), sha(json.dumps(given[name][mine]))) == (a["sheet sha256"], a["answers sha256"])


def test_the_readme_counts_the_agents_and_their_residents():
    for people, name in ((survey["people"], "run"), (480, "odds-run")):
        agents = read(f"residents/{name}.json")["agents"]
        ranges = [[int(n) for n in a["residents"].split(" to ")] for a in agents]
        assert {last - first + 1 for first, last in ranges} == {60} and max(max(r) for r in ranges) == people
        assert re.search(rf"\*\*{people} (other )?people, {len(agents)} agents\.\*\*", text("README.md")), (
            name
        )
    # what the words rest on: four and four, then eight and eight
    kinds = [
        Counter(a["agent"].split("-")[0] for a in read(f"residents/{name}.json")["agents"])
        for name in ("run", "odds-run")
    ]
    assert kinds == [{"blind": 4, "briefed": 4}, {"A": 8, "B": 8}]
    for sentence in (
        "Each agent read one sheet of 60 residents and gave one answer per resident, all 60 in one reply.",
        "Four agents saw the requests only. The other four saw the same requests with past answers.",
        "Eight agents played the residents, as above. The other eight read the same sheets and gave the odds",
        # the facts of the sheets are checked in the test above
        "type of request, month, app or website, days to close, days allowed. Never the real answer, a request number or an address.",
        f"[4 agents on {len(read_csv(ROOT / 'residents/first-test.csv'))} other requests](residents/FIRST-TEST.md)",
    ):
        assert sentence in text("README.md"), sentence
    assert text("residents/FIRST-TEST.md").split("\n\n")[1].startswith("Four agents (Claude Sonnet 5.6)")


def test_the_readme_gives_the_saved_figures():
    data, readme, f, who, sealed = (
        shown(),
        text("README.md"),
        exam["forecasts"],
        exam["who to call"],
        exam["closed is not fixed"],
    )
    on_time, open_ = whole(data["all"]["onTime"]), whole(100 - data["all"]["fixed"])
    (litter, litter_fixed), (sign, sign_fixed) = (
        (whole(k["onTime"]), whole(k["fixed"]))
        for name in ("Litter on private property", "Missing street sign")
        for k in data["kinds"]
        if k["name"] == name
    )
    points, types = np.mean([abs(k["onTime"] - k["fixed"]) for k in data["kinds"]]), len(data["kinds"])
    n, right = survey["people"], {k: v["fixed"]["right"] for k, v in survey["who"].items()}
    in_range, more = (
        f"inside the forecast range for {f['ranges that held']} of {f['scored']} types of request",
        f"{100 * who['trees find more by']:.1f}%",
    )
    side = whole(np.mean([(t["high"] - t["low"]) / 2 for t in forecast]))
    trees, simple_list = (whole(who["found"][k]["10%"]) for k in ("trees", "rule"))
    past_years = [v for year, v in data["after"]["gain %"].items() if year.isdigit()]
    summer, rest, top = (
        data["after"]["extra, June to September"],
        data["after"]["extra, other months"],
        read("page/calls.json")["top40"],  # the first AI test: not on the page, only in the README
    )
    enough = data["learn"]["ahead from, types drawn again too"]
    low = {r["answers"]: r["lead, range over types"][0] for r in data["learn"]["curve"]}
    clear = min(n for n in low if n > enough)
    assert 0 < low[enough] < 0.005 and low[clear] > 0.015  # "only just", then "clearly"
    again = re.search(r"found the same figures: gain ([\d.]+) %", text("PROTOCOL.md"))[1]
    # what the words rest on: both met, just met, not met, safer choice, almost all, below the simple list
    assert (
        f["forecast passes"]
        and who["model earns its place"]
        and survey["who"]["briefed"]["minus simple"][0] <= 0
    )
    assert min(past_years) < 0 and summer > 8 * rest and top["AI residents"] < top["rule, type"]
    for sentence in (
        f'In {data["all"]["n"]:,} real survey answers from Cincinnati, {on_time}% of the requests were closed on time. But for {open_}% of all the requests, the resident said "not fixed".',
        "**The simple rule is hard to beat.**",
        # the text of the demo image, then its caption
        f"a visitor guesses that 60 of 100 requests were fixed, the residents say {litter_fixed}, and {60 - litter_fixed} squares flip.",
        f'{n} AI residents answer the survey: {right["blind"]} are right, against {right["always"]} for saying "fixed" every time',
        f"Inside one type of request, they are {whole(points)} points apart on average, over {types} types. Either one can be higher",
        f"Litter on private property: {litter}% on time, {litter_fixed}% fixed. Missing street signs: {sign}% on time, {sign_fixed}% fixed",
        f"**With {data['learn']['ahead from, types drawn again too']:,} real answers, a simple list beats an AI that saw none.** In a new test with {data['learn']['people']} other people",
        f"The rule we wrote first said {data['learn']['ahead from']} answers, but there the lead comes from one type of request, bulky item pickup",
        f"After a review, we asked for a stricter test: {enough:,} answers only just pass it, and {clear:,} pass it clearly",
        f'in place of {n} real people. Knowing only the request, it was right {right["blind"]} times; saying "fixed" every time is right {right["always"]} times',
        f"fell {in_range}. The ranges are wide: about {side} points on each side",
        f"Forecast off by **{f['mean error']} points** on average. One average for the whole city: {f['mean error, city average']} | At most half of {f['mean error, city average']}, and 80% of the ranges right: **both met**",
        f"Which {who['calls']} of {who['requests']:,} residents",
        f"found by machine learning: **{trees}**. By a simple list, worst types first: **{simple_list}** | 10% more: **just met**",
        f"({n} people, March to August 2021) | Right answers from AI: **{right['blind']}**. From AI that saw past answers: **{right['briefed']}**",
        f"the most common past answer: **{right['simple']}** | AI with past answers clearly beats the rule: **not met**",
        f"**The simple list is still the safer choice.** Machine learning found {more} more unhappy residents, but almost all of that gain came from June to September",
        f"from {-min(past_years)}% fewer to {max(past_years)}% more",
        f"The {on_time}% and the {open_}% stop in August 2021. In the sealed year, {whole(sealed['on time'])}% of the requests were closed on time, and {whole(sealed['not fixed'])}% were not fixed",
        "on 400 other requests](residents/FIRST-TEST.md), also scored below the simple list",
        f"machine learning found {again}% more unhappy residents, against {more} here",
    ):
        assert sentence in readme, sentence


def test_the_new_figures_of_the_page_are_the_ones_in_the_protocol():
    data, protocol, cards = shown(), text("PROTOCOL.md"), survey["cards"]
    called = [c for c in cards if c["blind"]["fixed"] == "No"]
    k, size, share = len(called), len(cards), np.mean([c["fixed"] == "No" for c in cards])
    luck = 1.96 * np.sqrt(k * share * (1 - share) * (size - k) / (size - 1))
    very = [
        100 * (o["Very Satisfied"] + o["Very Unsatisfied"])
        for o in (survey["who"]["blind"]["saysOverall"], survey["real"]["overall"])
    ]
    gaps = [(k["n"], abs(k["onTime"] - k["fixed"])) for k in data["kinds"]]
    wrong = survey["who"]["blind"]["wrong"]
    assert (
        wrong["said fixed"] + wrong["said not fixed"] == size - survey["who"]["blind"]["fixed"]["right"] == 86
        and abs(86 / size - 1 / 3) < 0.03
    )  # "one person in three"
    # what the page shows: the template prints these figures and computes none of them
    (fixed, mild), (really, strong) = (
        (
            whole(100 * np.mean([a["fixed"] == "Yes" for a in who])),
            whole(100 * np.mean(["Very" in a["overall"] for a in who])),
        )
        for who in ([c["blind"] for c in cards], cards)
    )
    assert data["points"] == whole(np.mean([g for _, g in gaps]))
    assert data["crowd"] == {
        "fixed": fixed,
        "very": mild,
        "really fixed": really,
        "really very": strong,
        "wrong": 86,
        "one way": wrong["said fixed"],
        "the other": wrong["said not fixed"],
        "called": k,
        "rightly": sum(c["fixed"] == "No" for c in called),
        "luck": round(k * share),
        "give or take": round(luck),
    }
    first, second = text("page/template.html"), text("page/how-template.html")
    assert "wrong for one person in three</h2>" in second and f"types with at least {MIN_ANSWERS} answers" in first
    for sentence in (  # what a visitor needs to read these figures
        "how often is the unhappy one ranked first? The AI played each resident, or gave the odds.",
        # the bad results, in view: how often "not fixed" was right, and the first rule that did not hold
        "When it said “not fixed”, it was right for ${C.rightly} of ${C.called} (chance: ${C.luck}, give or take ${C[\"give or take\"]}).",
        'We first said ${C["ahead from"]} answers were enough. That was wrong: the lead was all bulky items. In a stricter test, added later, ${many(from)} only just pass, ${many(next)} pass clearly.',
        "Each AI score: give or take 5 points.",
        "Good and bad results are both shown.",
    ):
        assert sentence in second, sentence
    for sentence in (  # the short page: the AI does worse than a simple rule, with or without past answers
        "of the ${many(D.all.n)} requests with an answer were closed on time",
        "But they are too mild: ${C.very}% are “very” satisfied or “very” unsatisfied",
        "The same AI, given past answers, did not beat the simple rule either.",
        '[D.scores.always, "by saying “fixed” every time"]',
        '${D.held["ranges that held"]} of ${D.held.scored} types fell in their range. Machine learning beat a simple list, but not every year.',
        # the visitor's file stays on the first page: the second one opens beside it
        'href="how.html" target="_blank" rel="opener"',
    ):
        assert sentence in first, sentence
    right = data["scores"]
    assert right["blind"] < right["always"] < right["briefed"] < right["simple"]
    ai_part = second.split('<section id="ai">')[1].split("</section>")[0]
    assert "<details" not in ai_part and "Exact mood" not in first + second
    fixed_more = sum(k["fixed"] > k["onTime"] for k in data["kinds"])
    drawn = sum(k["n"] for k in data["kinds"])
    for sentence in (
        f"The average distance is {np.mean([g for _, g in gaps]):.1f} points",
        f"If each answer counted the same, it would be {np.average([g for _, g in gaps], weights=[n for n, _ in gaps]):.1f}",
        f'said "not fixed" for {k}, and {sum(c["fixed"] == "No" for c in called)} of them really said so. {share * size:.0f} of the {size} did, so {k} people drawn at random hold {k * share:.0f} on average, give or take {luck:.0f} (95 %)',
        f"**{very[0]:.0f} % against {very[1]:.0f} %.**",
        f"{very[1] - very[0]:.0f} points too low",
        f"In {fixed_more} of the {len(gaps)} types, the share fixed is higher than the share closed on time",
        f"hold {drawn:,} of the {data['all']['n']:,} answers; the others have fewer than {MIN_ANSWERS} answers each",
    ):
        assert sentence in protocol, sentence


def test_the_forecast_that_failed_its_check_is_told_as_a_failure():
    protocol = text("PROTOCOL.md")
    held = re.findall(r"^\| (500|1,000) \| (50|100|300) \| \**([\d.]+) %", protocol, re.M)
    assert len(held) == 6 and [case for case in held if float(case[2]) < 85] == [("1,000", "300", "82.7")]
    assert "- **Failed.** Five cases of six pass. With 1,000 answers and 300 calls, the range holds in 82.7 %" in protocol
    assert "a forecast of their answers failed its check, so the page gives none" in text("README.md")


def test_the_ai_quote_in_the_readme_is_real():
    quote = re.search(r'One AI wrote: "(.+?)" The real resident said it was fixed\.', text("README.md"))[1]
    assert [c["fixed"] for c in survey["cards"] if c["blind"]["why"] == quote] == ["Yes"]


def test_the_description_of_the_page_gives_the_saved_figures():
    whole_city = shown()["all"]
    assert (
        f'<meta name="description" content="{whole_city["n"]:,} real survey answers from Cincinnati. '
        f"{whole(whole_city['onTime'])}% of the requests were closed on time, "
        f"but residents say {whole(100 - whole_city['fixed'])}% were not fixed."
    ) in text("page/index.html")


def test_the_readme_says_what_each_script_does():
    scripts = {f.name for f in (ROOT / "src").iterdir() if f.suffix in (".py", ".sh")}
    assert set(re.findall(r"^\| `(\S+)` \| \S", text("README.md"), re.M)) == scripts


def test_the_history_shows_the_forecast_before_the_exam_and_the_rules_before_the_answers():
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    holds = lambda commit, name: git("cat-file", "-e", f"{commit}:{name}").returncode == 0
    same = lambda commit, name: git("show", f"{commit}:{name}").stdout == text(name)
    links = re.findall(r"\[`(\w+)`\]\(\.\./\.\./commit/(\w+)\)", text("README.md"))
    saved, opened, play, odds, last_rule = commits = [commit for _, commit in links]
    assert all(label == commit for label, commit in links)
    if not shutil.which("git") or not (ROOT / ".git").exists():
        pytest.skip("no git history here, as in a ZIP")
    lost = [c for c in commits if not holds(c, "PROTOCOL.md")]
    assert not lost, f"the README links to commits that this history does not hold: {lost}"
    assert (
        same(saved, "page/forecast.json")
        and holds(saved, "src/exam.py")
        and not holds(saved, "page/exam.json")
    )
    assert same(opened, "page/exam.json") and git("rev-parse", f"{opened}~1").stdout.startswith(saved)
    first, second = (int(git("show", "-s", "--format=%ct", c).stdout) for c in (saved, opened))
    assert f"Only {second - first} seconds separate these two commits" in text("README.md")
    assert same(play, "residents/PROMPT.md") and not holds(play, "page/residents.json")
    for c in (odds, last_rule):
        assert same(c, "residents/PROMPT-ODDS.md") and not holds(c, "residents/odds-answers.json")


def test_the_site_is_the_two_pages_put_online_by_hand():
    flow = text(".github/workflows/pages.yml")
    assert re.search(r"^on:\n  workflow_dispatch:.*\n\n", flow, re.M)  # no other start
    assert re.findall(r"^ +- run: (.*)", flow, re.M) == ["mkdir site && cp page/index.html page/how.html site/"]
    assert re.findall(r"^ +path: (.*)", flow, re.M) == ["site"]
