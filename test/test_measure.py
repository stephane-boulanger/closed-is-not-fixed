import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from measure import auc_inside, called, interval
from prepare import FACTS, clean
from score import PULL, by_type, by_type_and_timing, facts


def raw(**change):
    row = dict.fromkeys(FACTS, "A") | {
        "sr_number": "1",
        "user_id": "MOBILE",
        "date_created": "2020-01-01",
        "date_closed": "2020-01-05",
        "time_received": "2:15 PM",
        "planned_end_date": "2020-01-10",
        "planned_hours_tostart_response": "24",
        "planned_completion_days": "9",
        "csr_svy_ovall_satisfied": "Unsatisfied",
    }
    return row | change


def test_calls_are_rounded_up_in_each_month():
    picked = called(np.arange(25), ["a"] * 11 + ["b"] * 14)
    assert picked[:11].sum() == 2 and picked[11:].sum() == 2
    assert picked[[9, 10, 23, 24]].all()


def test_equal_scores_do_not_follow_file_order():
    assert not called(np.zeros(100), ["a"] * 100)[:10].all()


def test_auc_inside_ignores_differences_between_types():
    y, kind = np.array([1, 1, 0, 0, 1, 0]), ["x", "x", "x", "y", "y", "y"]
    assert auc_inside(np.array([9.0, 9, 9, 1, 1, 1]), y, kind) == 0.5


def test_interval_of_a_contestant_against_itself_is_zero():
    s, y = np.arange(60.0), np.tile([0, 1, 1], 20)
    assert interval(s, s, y, ["a"] * 30 + ["b"] * 30, draws=50).tolist() == [0, 0]


def test_contradictory_and_missing_answers_are_dropped():
    rows = [
        raw(),
        raw(),
        raw(sr_number="2"),
        raw(sr_number="2", csr_svy_ovall_satisfied="Satisfied"),
        raw(sr_number="3", csr_svy_ovall_satisfied=None),
        raw(sr_number="4", csr_svy_ovall_satisfied="Very Satisfied "),
    ]
    d = clean(pd.DataFrame(rows))
    assert dict(zip(d.sr_number, d.unhappy)) == {"1": 1, "4": 0}


def test_a_rare_type_is_pulled_towards_the_average():
    d = pd.DataFrame([raw(sr_type_desc="rare")] + [raw(sr_type_desc="common")] * 99)
    x, y = facts(d), np.array([1] + [0] * 99)
    s = by_type(x, y, x)
    assert np.isclose(s[0], (1 + PULL * 0.01) / (1 + PULL)) and s[1] < 0.01
    assert np.isclose(by_type(x, y, facts(pd.DataFrame([raw(sr_type_desc="new")])))[0], 0.01)
    assert len(by_type_and_timing(x, y, x)) == 100


def test_no_survey_answer_or_later_date_reaches_the_model():
    assert not {
        c for c in facts(pd.DataFrame([raw()])).columns if "svy" in c or "status" in c or c == "sr_number"
    }


def test_the_wall_always_has_100_tickets_that_match_its_scores():
    from page import hundred, whole

    rng = np.random.default_rng(1)
    for _ in range(300):
        n = int(rng.integers(1, 60))
        d = pd.DataFrame(
            {"on_time": rng.random(n) < rng.random(), "fixed": rng.random(n) < rng.random()}
        ).astype(int)
        t = hundred(d)
        assert sum(t.values()) == 100 and min(t.values()) >= 0
        assert t["11"] + t["10"] == whole(100 * d.on_time.mean()) and t["10"] + t["00"] == whole(
            100 * (1 - d.fixed.mean())
        )


def test_files_carry_no_request_number_district_exact_date_or_private_path():
    # exact dates and paths: only in the page and the evidence, because PROTOCOL.md holds the dates of the test
    import re
    from pathlib import Path

    month = "(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\\.?"
    person = re.compile(
        r"SR\d{6}|\b(AVONDALE|BOND HILL|CALIFORNIA|CAMP WASHINGTON|CARTHAGE|CLIFTON|COLLEGE HILL|COLUMBIA TUSCULUM|CORRYVILLE|CUF|DOWNTOWN|EAST END|ENGLISH WOODS|"
        r"EVANSTON|HARTWELL|HYDE PARK|KENNEDY HEIGHTS|LINWOOD|PRICE HILL|MADISONVILLE|MILLVALE|(MT\.?|MOUNT) (ADAMS|AIRY|AUBURN|LOOKOUT|WASHINGTON)|PADDOCK HILLS|FAIRMOUNT|"
        r"NORTHSIDE|OAKLEY|OVER-THE-RHINE|PENDLETON|PLEASANT RIDGE|QUEENSGATE|RIVERSIDE|ROSELAWN|SAYLER PARK|SEDAMSVILLE|CUMMINSVILLE|SPRING GROVE VILLAGE|ROLL HILL|WALNUT HILLS|"
        r"WEST END|WESTWOOD|WINTON HILLS)\b",
        re.I,
    )
    exact = re.compile(
        rf"20\d\d-\d\d-\d\d|\b\d{{1,2}}/\d{{1,2}}/(20)?\d\d\b|\b\d{{1,2}} {month} 20\d\d|\b{month} \d{{1,2}}(st|nd|rd|th)?,? 20\d\d|/(Users|home|private)/",
        re.I,
    )
    kept = {".html", ".js", ".json", ".md", ".txt", ".csv", ".py", ".sh"}
    shown = [f for folder in ("page", "residents") for f in Path(folder).rglob("*") if f.suffix in kept]
    others = [
        f for folder in (".", "src", "explore", "replica") for f in Path(folder).glob("*") if f.suffix in kept
    ]
    assert len(shown) > 15 and {"README.md", "PROTOCOL.md"} < {str(f) for f in others}
    assert not [(str(f), m[0]) for f in shown + others if (m := person.search(f.read_text()))]
    assert not [(str(f), m[0]) for f in shown if (m := exact.search(f.read_text()))]


def test_survey_figures_match_the_cards():
    import json
    from pathlib import Path

    s = json.loads(Path("page/residents.json").read_text())
    assert len(s["cards"]) == s["people"] == 240
    for name in ("blind", "briefed"):
        assert sum(c[name]["fixed"] == c["fixed"] for c in s["cards"]) == s["who"][name]["fixed"]["right"]
        assert (
            sum(c[name]["overall"] == c["overall"] for c in s["cards"]) == s["who"][name]["overall"]["right"]
        )
    assert abs(sum(c["fixed"] == "Yes" for c in s["cards"]) / 240 - s["real"]["fixed"]) < 1e-9
