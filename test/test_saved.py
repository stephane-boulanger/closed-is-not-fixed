"""The saved results agree with each other, with the page and with the README. No data needed."""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
from page import whole
from residents import days

text = lambda name: (ROOT / name).read_text()
read = lambda name: json.loads(text(name))
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
exam, forecast, survey, given = read("page/exam.json"), read("page/forecast.json"), read("page/residents.json"), read("residents/answers.json")


def shown():
    """The figures inside the built page. Fails if the template or own.js changed and the page was not built again."""
    page = text("page/index.html")
    before, after = text("page/template.html").replace("/*OWN*/", text("page/own.js")).split("/*DATA*/null")
    assert page.startswith(before) and page.endswith(after), "run src/page.py"
    return json.loads(page[len(before):-len(after)])


def test_the_page_is_built_from_the_saved_files():
    data = shown()
    assert [data["exam"], data["survey"], data["after"], data["calls"]] == [exam, survey, read("page/after.json"), read("page/calls.json")]


def test_the_exam_used_the_saved_forecasts_and_the_marks_written_before():
    f, who = exam["forecasts"], exam["who to call"]
    assert [{k: t[k] for k in forecast[0]} for t in f["types"]] == forecast
    s = [t for t in f["types"] if t["got"] >= 30]
    held = sum(t["low"] <= t["real"] <= t["high"] for t in s)
    ours, city = (np.mean([abs(t["real"] - t[k]) for t in s]) for k in ("forecast", "average"))
    assert (len(s), held, round(ours, 1), round(city, 1)) == (f["scored"], f["ranges that held"], f["mean error"], f["mean error, city average"])
    assert f["forecast passes"] == (ours <= city / 2 and held >= .8 * len(s))
    more = who["found"]["trees"]["10%"] / who["found"]["rule"]["10%"] - 1
    assert abs(more - who["trees find more by"]) < 1e-4 and who["model earns its place"] == (more >= .10 and who["range"][0] > 0)


def test_every_card_shows_the_answer_the_ai_gave():
    for name, rows in given.items():
        assert [r["id"] for r in rows] == list(range(1, 241)) and [c[name] for c in survey["cards"]] == rows


def test_each_agent_read_only_the_facts_shown_on_the_page():
    agents = read("residents/run.json")["agents"]
    assert [a["agent"] for a in agents] == [f"{name}-{k}" for name in given for k in (1, 2, 3, 4)]
    for a in agents:
        name, k = a["agent"].split("-")
        mine, sheet = slice(60 * int(k) - 60, 60 * int(k)), text(f"residents/sheets/{a['agent']}/sheet.txt")
        for line, c in zip(sheet.splitlines(), survey["cards"][mine], strict=True):
            facts = f"{c[name]['id']}. {c['kind']}. Sent in {c['month']} from the {c['sent']}. Closed {days(c['days'])}; the city allowed {c['plan']}."
            past = rf" Past answers, same kind: {c['past']}% said resolved; \d+% very satisfied, \d+% satisfied, \d+% unsatisfied, \d+% very unsatisfied\."
            assert re.fullmatch(re.escape(facts) + (past if name == "briefed" else ""), line), line
        assert (sha(sheet), sha(json.dumps(given[name][mine]))) == (a["sheet sha256"], a["answers sha256"])


def test_the_readme_gives_the_saved_figures():
    data, readme, f, who, sealed = shown(), text("README.md"), exam["forecasts"], exam["who to call"], exam["closed is not fixed"]
    litter = next(k for k in data["kinds"] if k["name"] == "Litter on private property")
    (on_time, open_), (litter_on_time, litter_open) = ((whole(k["onTime"]), whole(100 - k["fixed"])) for k in (data["all"], litter))
    n, right = survey["people"], {k: v["fixed"]["right"] for k, v in survey["who"].items()}
    in_range, more = f"range for {f['ranges that held']} of {f['scored']} types of request", f"{100 * who['trees find more by']:.1f}%"
    side = whole(np.mean([(t["high"] - t["low"]) / 2 for t in forecast]))
    trees, simple_list = (whole(who["found"][k]["10%"]) for k in ("trees", "rule"))
    past_years = [v for year, v in data["after"]["gain %"].items() if year.isdigit()]
    assert f["forecast passes"] and who["model earns its place"] and survey["who"]["briefed"]["minus simple"][0] <= 0  # both met, just met, not met
    for sentence in (
        f"In {data['all']['n']:,} real survey answers from Cincinnati, {on_time}% of the requests were closed on time. But for {open_}% of all the requests",
        # the text of the demo image, then its caption
        f"litter on private property, {litter_on_time} were closed on time. When the residents answer, {litter_open} turn orange: not fixed. Then {n} AI residents",
        f"next to the real answers: {right['blind']} are right, against {right['always']} for saying",
        f"{in_range}](docs/demo.gif)",
        f"private property: {litter_on_time}% closed on time, {litter_open}% not fixed",
        f"in place of {n} real people. Knowing only the request, it was right {right['blind']} times; saying \"fixed\" every time is right {right['always']} times",
        f"{in_range}. The ranges are wide: about {side} points on each side",
        f"Forecast off by **{f['mean error']} points** on average. One average for the whole city: {f['mean error, city average']} | At most half of {f['mean error, city average']}, and 80% of the ranges right: **both met**",
        f"Which {who['calls']} of {who['requests']:,} residents",
        f"found by machine learning: **{trees}**. By a simple list, worst types first: **{simple_list}** | 10% more: **just met**",
        f"({n} people, March to August 2021) | Right answers from AI: **{right['blind']}**. From AI that saw past answers: **{right['briefed']}**",
        f"the most common past answer: **{right['simple']}** | AI with past answers clearly beats the rule: **not met**",
        f"Machine learning found {more} more unhappy residents",
        f"from {-min(past_years)}% fewer to {max(past_years)}% more",
        f"The {on_time}% and the {open_}% stop in August 2021. In the sealed year, {whole(sealed['on time'])}% of the requests were closed on time, and {whole(sealed['not fixed'])}% were not fixed",
        f"more unhappy residents, against {more} here",
    ):
        assert sentence in readme, sentence


def test_the_ai_quote_in_the_readme_is_real():
    quote = re.search(r'One AI wrote: "(.+?)" The real resident said it was fixed\.', text("README.md"))[1]
    assert [c["fixed"] for c in survey["cards"] if c["blind"]["why"] == quote] == ["Yes"]
