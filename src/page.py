"""Build the two pages: index.html, the story and the tool, and how.html, the tests.

What leaves the data folder: totals per type and per year, and 240 single requests,
shown without request number, district, address or exact date.
"""

import json
from pathlib import Path

from gap import MIN_ANSWERS, load

NAMES = {
    "BUILDING, RESIDENTIAL": "Residential building problem",
    "LITTER, PRIVATE PROPERTY": "Litter on private property",
    "DEFAULT, CITY": "Other city request",
    "TALL GRASS/WEEDS, PRIVATE PROP": "Tall grass on private property",
    "DUMPING, PRV PROP <2500 SQ FT": "Dumping on private property",
    "PARKING, GRASS FRONT YD RES": "Parking on a front lawn",
    "SIGN, GRND MNTED NEW/CHANG/REM": "New or changed street sign",
    "SERVICE COMPLAINT, TRASH": "Trash service complaint",
    "POTHOLE, REPAIR": "Pothole",
    "TREE, LIMBS, DOWN  ROW": "Fallen tree limbs",
    "TRASH CART, REGISTRATION": "Trash cart registration",
    "TALL GRASS/WEEDS, PS PROPERTY": "Tall grass on public property",
    "TRASH, REQUEST FOR COLLECTION": "Missed trash collection",
    "CORNER CAN, OVERFLOWING": "Overflowing corner can",
    "YARD WASTE,RTC": "Yard waste collection",
    "TIRES, SPECIAL COLLECTION": "Tire pickup",
    "TRASH, IMPROPER SET OUT": "Trash set out wrongly",
    "STREET CLEANING": "Street cleaning",
    "GRAFFITI, REMOVAL": "Graffiti",
    "RECYCLING, NEW 96 GALLON CART": "New recycling cart",
    "RECYCLING, REQUEST TO COLLECT": "Missed recycling",
    "SIGNAL, TRAF/PED/SCHOOL REPAIR": "Broken traffic signal",
    "METAL FURNITURE, SPEC COLLECTN": "Bulky item pickup",
    "INLETS, CLOGGED": "Clogged storm drain",
    "SLIPPERY STREETS, REQUEST": "Slippery street",
    "DEAD ANIMAL": "Dead animal",
    "LIGHT, REPAIR": "Street light",
    "SIGN, DOWN/MISSING": "Missing street sign",
    "DEFAULT, POLICE (AND JUNK VEH)": "Junk vehicle or police request",
}

# Each page: its template, and the figures it needs
PAGES = {
    "index.html": ("template.html", ["all", "kinds", "crowd", "scores", "cards", "held"]),
    "how.html": (
        "how-template.html",
        ["all", "kinds", "years", "crowd", "scores", "people", "points", "exam", "after", "learn"],
    ),
}


def parts(name):
    """A page, with everything but its figures."""
    page = Path("page", PAGES[name][0]).read_text()
    for mark, file in (("/*STYLE*/", "style.css"), ("/*SHARED*/", "shared.js"), ("/*OWN*/", "own.js")):
        page = page.replace(mark, Path("page", file).read_text())
    return page


def whole(v):
    """Round halves up, like the page does."""
    return int(v + 0.5)


def hundred(d):
    """The four outcomes as 100 tickets, in step with the two rounded scores shown above them."""
    on_time, open_ = whole(100 * d.on_time.mean()), whole(100 * (1 - d.fixed.mean()))
    both = min(
        on_time, open_, max(on_time + open_ - 100, whole(100 * ((d.on_time == 1) & (d.fixed == 0)).mean()))
    )
    return {"11": on_time - both, "10": both, "01": 100 - on_time - open_ + both, "00": open_ - both}


def line(name, city, d):
    return {
        "name": name,
        "city": city,
        "n": len(d),
        "onTime": round(100 * d.on_time.mean(), 2),
        "fixed": round(100 * d.fixed.mean(), 2),
        "days": whole(d.days.median()),
        "plan": whole(d.plan_days.median()),
        "tickets": hundred(d),
    }


def crowd(survey):
    """The AI that saw only the request: close to the real residents as a group, wrong about many of them one by one."""
    cards, real, ai = survey["cards"], survey["real"], survey["who"]["blind"]
    very = lambda o: whole(100 * (o["Very Satisfied"] + o["Very Unsatisfied"]))
    called, n, share = (
        [c["fixed"] for c in cards if c["blind"]["fixed"] == "No"],
        len(cards),
        1 - real["fixed"],
    )
    k = len(called)
    return {
        "fixed": whole(100 * ai["saysFixed"]),
        "really fixed": whole(100 * real["fixed"]),
        "very": very(ai["saysOverall"]),
        "really very": very(real["overall"]),
        "wrong": n - ai["fixed"]["right"],
        "one way": ai["wrong"]["said fixed"],
        "the other": ai["wrong"]["said not fixed"],
        "called": k,
        "rightly": called.count("No"),
        "luck": whole(k * share),
        "give or take": whole(1.96 * (k * share * (1 - share) * (n - k) / (n - 1)) ** 0.5),
    }


if __name__ == "__main__":
    d = load()
    survey, exam, after, learn = (
        json.loads(Path(f).read_text())
        for f in ("page/residents.json", "page/exam.json", "page/after.json", "residents/odds-curve.json")
    )
    ranges = exam["forecasts"]["types"]
    kinds = [line(NAMES[k], k, g) for k, g in d.groupby("sr_type_desc") if len(g) >= MIN_ANSWERS]
    data = {
        "all": line("All requests", "", d),
        "kinds": sorted(kinds, key=lambda k: k["fixed"] - k["onTime"]),
        "years": [
            {"year": int(y)} | {k: v for k, v in line("", "", g).items() if k in ("n", "onTime", "fixed")}
            for y, g in d[d.sr_type_desc == "METAL FURNITURE, SPEC COLLECTN"].groupby("year")
            if y > 2015
        ],
        "points": whole(sum(abs(k["onTime"] - k["fixed"]) for k in kinds) / len(kinds)),
        "crowd": crowd(survey),
        "people": survey["people"],
        "scores": {name: who["fixed"]["right"] for name, who in survey["who"].items()},
        "cards": [{k: v for k, v in c.items() if k not in ("briefed", "past")} for c in survey["cards"]],
        "exam": exam,
        "held": {k: exam["forecasts"][k] for k in ("ranges that held", "scored")}
        | {"others": learn["people"], "side": whole(sum(t["high"] - t["low"] for t in ranges) / 2 / len(ranges))},
        "after": after,
        "learn": learn,
    }
    for name, (_, keys) in PAGES.items():
        page = parts(name).replace("/*DATA*/null", json.dumps({k: data[k] for k in keys}))
        Path("page", name).write_text(page)
        print(name, len(page) // 1000, "KB")
